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
                "sql": "SUM(quantity * price) / COUNT(DISTINCT order_id)"
            },
            {
                "name": "discount_impact",
                "description": "Percentage of revenue lost to discounts",
                "sql": "SUM(discount) / SUM(quantity * price)"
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
