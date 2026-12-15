def get_semantic_definitions():
    return {
        "metrics": [
            {
                "name": "total_revenue",
                "description": "Total revenue before discounts",
                "sql": "SUM(quantity * price)"
            },
            {
                "name": "net_revenue",
                "description": "Total revenue after discounts",
                "sql": "SUM(quantity * price - discount)"
            },
            {
                "name": "order_count",
                "description": "Number of unique orders",
                "sql": "COUNT(DISTINCT order_id)"
            },
            {
                "name": "average_order_value",
                "description": "Average total value per unique order",
                "sql": "SUM(quantity * price) / NULLIF(COUNT(DISTINCT order_id), 0)"
            },
            {
                "name": "discount_impact",
                "description": "Fraction of gross revenue lost to discounts (0 to 1)",
                "sql": "SUM(discount) / NULLIF(SUM(quantity * price), 0)"
            }
        ],
        "dimensions": [
            {
                "name": "country",
                "table": "customers",
                "column": "country"
            },
            {
                "name": "segment",
                "table": "customers",
                "column": "segment"
            },
            {
                "name": "category",
                "table": "products",
                "column": "category"
            },
            {
                "name": "brand",
                "table": "products",
                "column": "brand"
            }
        ]
    }


def compile_query(intent):
    """Compile a metric request to SQL and bound parameters."""
    if not isinstance(intent, dict) or set(intent) != {"metric", "dimensions", "filters"}:
        raise ValueError("Expected metric, dimensions, and filters.")
    catalog = get_semantic_definitions()
    metrics = {metric["name"]: metric["sql"] for metric in catalog["metrics"]}
    dimensions = {
        dimension["name"]: f'{dimension["table"]}.{dimension["column"]}'
        for dimension in catalog["dimensions"]
    }
    dimensions["order_date"] = "CAST(orders.order_date AS DATE)"
    metric, groups, filters = (intent[key] for key in ("metric", "dimensions", "filters"))
    if not isinstance(metric, str) or metric not in metrics:
        raise ValueError("Unknown metric.")
    if not isinstance(groups, list) or not all(
        isinstance(group, str) and group in dimensions for group in groups
    ):
        raise ValueError("Unknown grouping dimension.")
    if len(set(groups)) != len(groups) or not isinstance(filters, list):
        raise ValueError("Expected unique dimensions and a list of filters.")

    clauses, parameters = [], []
    for condition in filters:
        if not isinstance(condition, dict) or set(condition) != {"dimension", "op", "value"}:
            raise ValueError("Expected dimension, op, and value for every filter.")
        dimension, op, value = (condition[key] for key in ("dimension", "op", "value"))
        if not isinstance(dimension, str) or dimension not in dimensions:
            raise ValueError("Unknown filter dimension.")
        if not isinstance(value, str):
            raise ValueError("Expected a string filter value.")
        operators = {"eq": "="}
        if dimension == "order_date":
            from datetime import date

            value = date.fromisoformat(value)
            operators.update({"gte": ">=", "lt": "<"})
        if not isinstance(op, str) or op not in operators:
            raise ValueError("Unsupported filter operator.")
        clauses.append(f"{dimensions[dimension]} {operators[op]} ?")
        parameters.append(value)

    group_columns = [dimensions[group] for group in groups]
    select_list = ", ".join([*group_columns, metrics[metric]])
    sql = (
        f"SELECT {select_list} FROM orders "
        "JOIN customers USING (customer_id) JOIN products USING (product_id)"
    )
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    if group_columns:
        sql += " GROUP BY " + ", ".join(group_columns)
    return sql, parameters
