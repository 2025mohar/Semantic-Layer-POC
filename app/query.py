"""Run analytics queries against an isolated, read-only DuckDB connection."""

import duckdb


def open_demo(path="demo.db"):
    return duckdb.connect(
        path,
        read_only=True,
        config={"enable_external_access": "false"},
    )


def query_rows(connection, sql, parameters=None):
    statements = connection.extract_statements(sql)
    if len(statements) != 1 or statements[0].type != duckdb.StatementType.SELECT:
        raise ValueError("Expected one SELECT query.")
    return connection.execute(sql, parameters)
