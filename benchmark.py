"""Compare text-to-SQL and compiled metric requests against reference results."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path

from app.model import DEFAULT_MODELS, local_model_digest, model_runner
from app.query import open_demo, query_rows
from app.schema import get_schema
from app.semantic_layer import compile_query, get_semantic_definitions
from benchmark_cases import CASES

CLARIFY = "CLARIFY"
GROUPS = ("Raw SQL", "Semantic SQL", "Compiled metrics")


def result_key(cursor):
    rows = Counter()
    for row in cursor.fetchall():
        normalized = tuple(
            round(Decimal(str(value)), 8)
            if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)
            else value
            for value in row
        )
        rows[normalized] += 1
    return len(cursor.description), rows


def rows_for_report(result):
    return None if result is None else list(result[1].elements())


def context_for(group):
    schema = get_schema()
    catalog = get_semantic_definitions()
    if group == "Raw SQL":
        return f"{schema}\nReturn one DuckDB SELECT query, with no markdown."
    if group == "Semantic SQL":
        return f"{schema}\nUse these metric definitions: {catalog}\nReturn one DuckDB SELECT query."
    choices = {metric["name"]: metric["description"] for metric in catalog["metrics"]}
    return (
        f"Choose a metric from {choices}. Grouping dimensions and filters can use "
        "country, segment, category, brand, or order_date. For date filters use YYYY-MM-DD "
        "and eq, gte (inclusive), or lt (exclusive). Other filters only support eq. "
        "Return a JSON object with keys metric, dimensions (a list of names), and filters "
        "(a list of objects with dimension, op, and string value). Use empty lists as needed."
    )


def prompt_for(question, group):
    return (
        f"Question: {question}\n{context_for(group)}\n"
        "If a required metric or time range is unspecified and you cannot answer "
        f"without assuming it, return exactly {CLARIFY}."
    )


def unwrap_output(response_text):
    output = (response_text or "").strip()
    if output.startswith("```") and output.endswith("```"):
        return output.partition("\n")[2][:-3].strip()
    return output


def sql_for(output, group):
    if group == "Compiled metrics":
        return compile_query(json.loads(output))
    return output, []


def evaluate(connection, generate, case, group, expected):
    outcome = {"status": "", "sql": None, "parameters": [], "actual": None}
    try:
        response_text, model_version = generate(prompt_for(case.question, group))
    except Exception as exc:
        return {**outcome, "status": "API error", "reason": type(exc).__name__}

    raw = (response_text or "").strip()
    output = unwrap_output(raw)
    outcome["model_version"] = model_version
    outcome["output"] = raw
    if output == CLARIFY:
        status = "Correct" if expected is None else "Incorrect"
        return {**outcome, "status": status, "reason": "Model requested clarification."}

    try:
        outcome["sql"], outcome["parameters"] = sql_for(output, group)
        actual = result_key(query_rows(connection, outcome["sql"], outcome["parameters"]))
    except Exception as exc:
        return {**outcome, "status": "Query error", "reason": str(exc)}

    outcome["actual"] = rows_for_report(actual)
    if actual == expected:
        return {**outcome, "status": "Correct"}
    reason = (
        "Question required clarification." if expected is None
        else "Result columns, values, or row counts differed from the reference."
    )
    return {**outcome, "status": "Incorrect", "reason": reason}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=DEFAULT_MODELS, default="ollama")
    parser.add_argument("--model")
    parser.add_argument("--references-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    model = args.model or DEFAULT_MODELS[args.provider]
    digest = None
    if not args.references_only:
        try:
            if args.provider == "ollama":
                digest = local_model_digest(model)
            generate = model_runner(args.provider, model)
        except (ValueError, OSError) as error:
            parser.error(str(error))

    totals = {group: Counter() for group in GROUPS}
    cases = []
    with open_demo() as connection:
        for case in CASES:
            expected = (
                result_key(query_rows(connection, case.reference)) if case.reference else None
            )
            record = {
                "question": case.question, "reference_sql": case.reference,
                "expected": rows_for_report(expected), "outcomes": {},
            }
            cases.append(record)
            print(case.question)
            if args.references_only:
                print(f"  Reference: {record['expected'] if expected is not None else CLARIFY}")
                continue
            for group in GROUPS:
                outcome = evaluate(connection, generate, case, group, expected)
                record["outcomes"][group] = outcome
                totals[group][outcome["status"]] += 1
                print(f"  {group}: {outcome['status']}")

    summary = {}
    if not args.references_only:
        for group, statuses in totals.items():
            correct = statuses["Correct"]
            summary[group] = {
                "correct": correct, "total": len(CASES),
                "percent_correct": 100 * correct / len(CASES), "outcomes": dict(statuses),
            }
            print(f"{group}: {correct}/{len(CASES)} correct ({100 * correct / len(CASES):.0f}%)")
            print(f"  Incorrect: {statuses['Incorrect']}, API errors: {statuses['API error']}, "
                  f"query errors: {statuses['Query error']}")
            failure = next((case for case in cases
                            if case["outcomes"][group]["status"] in {"Incorrect", "Query error"}), None)
            if failure:
                outcome = failure["outcomes"][group]
                print(f"  Example: {failure['question']}")
                print(f"    SQL: {outcome['sql']}, parameters: {outcome['parameters']}")
                print(f"    Expected: {failure['expected']}. {outcome['reason']}")

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        report = {
            "run_at_utc": datetime.now(timezone.utc).isoformat(),
            "model": None if args.references_only else model,
            "provider": None if args.references_only else args.provider, "model_digest": digest,
            "references_only": args.references_only, "summary": summary, "cases": cases,
        }
        args.output.write_text(json.dumps(report, default=str, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
