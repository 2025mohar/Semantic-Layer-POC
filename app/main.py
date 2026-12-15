"""Compare three approaches to answering one analytics question."""

import argparse

from app.model import DEFAULT_MODELS, model_runner
from app.query import open_demo, query_rows
from benchmark import CLARIFY, GROUPS, prompt_for, sql_for, unwrap_output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=DEFAULT_MODELS, default="ollama")
    parser.add_argument("--model")
    parser.add_argument("--question")
    args = parser.parse_args()

    try:
        generate = model_runner(args.provider, args.model or DEFAULT_MODELS[args.provider])
    except ValueError as error:
        parser.error(str(error))

    question = args.question or input("Ask a business question: ")
    with open_demo() as connection:
        for group in GROUPS:
            print(f"\n[{group}]")
            try:
                response, _ = generate(prompt_for(question, group))
            except Exception as error:
                print(f"Model request failed: {error}")
                continue

            output = unwrap_output(response)
            if output == CLARIFY:
                print("Please specify the metric or time range.")
                continue

            try:
                sql, parameters = sql_for(output, group)
                print(sql)
                if parameters:
                    print(f"Parameters: {parameters}")
                print(query_rows(connection, sql, parameters).fetchdf().to_string(index=False))
            except Exception as error:
                print(f"Query rejected: {error}")


if __name__ == "__main__":
    main()
