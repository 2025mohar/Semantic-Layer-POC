"""Compare generated DuckDB results against reference queries."""

import argparse
from collections import Counter
from decimal import Decimal
import os

from dotenv import load_dotenv

from app.query import open_demo, query_rows
from app.schema import get_schema
from app.semantic_layer import get_semantic_definitions

CASES = (
    (
        "What is our total revenue before discounts?",
        "SELECT SUM(quantity * price) FROM orders",
    ),
    (
        "What is the average gross order value across all segments?",
        "SELECT SUM(quantity * price) / COUNT(DISTINCT order_id) FROM orders",
    ),
    (
        "Show net revenue by product category for India after line discounts. "
        "Return category, then net revenue.",
        """
        SELECT p.category, SUM(o.quantity * o.price - o.discount)
        FROM orders o
        JOIN products p USING (product_id)
        JOIN customers c USING (customer_id)
        WHERE c.country = 'India'
        GROUP BY p.category
        """,
    ),
    (
        "For each brand, give the fraction of gross revenue lost to discounts. "
        "Return brand, then discount fraction between 0 and 1.",
        """
        SELECT p.brand, SUM(o.discount) / SUM(o.quantity * o.price)
        FROM orders o JOIN products p USING (product_id)
        GROUP BY p.brand
        """,
    ),
)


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


def evaluate(connection, client, model, question, context, expected):
    prompt = (
        f"Generate one DuckDB SELECT query for: {question}\n"
        f"{context}\nReturn SQL only."
    )
    try:
        response = client.models.generate_content(model=model, contents=prompt)
        sql = response.text.strip().removeprefix("```sql").removesuffix("```").strip()
    except Exception as exc:
        return f"API error ({type(exc).__name__})"
    try:
        actual = result_key(query_rows(connection, sql))
    except Exception as exc:
        return f"Query error ({type(exc).__name__})"
    return "Correct" if actual == expected else "Incorrect"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="gemini-3-flash-preview")
    parser.add_argument("--references-only", action="store_true")
    args = parser.parse_args()
    schema = get_schema()
    contexts = {
        "Raw": schema,
        "Semantic": f"{schema}\nUse these metric definitions: {get_semantic_definitions()}",
    }
    if not args.references_only:
        from google import genai

        load_dotenv()
        client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

    totals = {name: Counter() for name in contexts}
    with open_demo() as connection:
        for question, reference in CASES:
            expected = result_key(query_rows(connection, reference))
            print(question)
            print(f"  Reference: {list(expected[1].elements())}")
            if not args.references_only:
                for name, context in contexts.items():
                    status = evaluate(connection, client, args.model, question, context, expected)
                    totals[name][status] += 1
                    print(f"  {name}: {status}")

    if not args.references_only:
        for name, statuses in totals.items():
            print(f"{name}: {statuses['Correct']}/{len(CASES)} correct, {dict(statuses)}")


if __name__ == "__main__":
    main()
