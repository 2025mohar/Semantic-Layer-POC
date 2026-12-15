"""Compare text-to-SQL and compiled metric requests against reference results."""

import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
import json
import os
from pathlib import Path

from dotenv import load_dotenv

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


def evaluate(connection, client, model, case, group, expected):
    prompt = (
        f"Question: {case.question}\n{context_for(group)}\n"
        "If a required metric or time range is unspecified and you cannot answer "
        f"without assuming it, return exactly {CLARIFY}."
    )
    outcome = {"status": "", "sql": None, "parameters": [], "actual": None}
    try:
        response = client.models.generate_content(
            model=model, contents=prompt, config={"temperature": 0},
        )
    except Exception as exc:
        return {**outcome, "status": "API error", "reason": type(exc).__name__}

    raw = (response.text or "").strip()
    output = raw
    if output.startswith("```") and output.endswith("```"):
        output = output.partition("\n")[2][:-3].strip()
    outcome["model_version"] = getattr(response, "model_version", None)
    outcome["output"] = raw
    if output == CLARIFY:
        status = "Correct" if expected is None else "Incorrect"
        return {**outcome, "status": status, "reason": "Model requested clarification."}

    try:
        if group == "Compiled metrics":
            outcome["sql"], outcome["parameters"] = compile_query(json.loads(output))
        else:
            outcome["sql"] = output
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
    parser.add_argument("--model", default="gemini-3-flash-preview")
    parser.add_argument("--references-only", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not args.references_only:
        from google import genai

        load_dotenv()
        key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            parser.error("Set GEMINI_API_KEY in .env or the environment, or use --references-only.")
        client = genai.Client(api_key=key)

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
                outcome = evaluate(connection, client, args.model, case, group, expected)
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
            "model": None if args.references_only else args.model,
            "references_only": args.references_only, "summary": summary, "cases": cases,
        }
        args.output.write_text(json.dumps(report, default=str, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
