"""Questions and independent reference SQL for the seeded commerce database."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    question: str
    reference: str | None


# Each tuple specifies the question, calculator SQL, grouping, and row filter.
# Expected SQL is independent of the intent compiler's catalog.
GROSS = "SUM(o.quantity * o.price)"
NET = "SUM(o.quantity * o.price - o.discount)"
COUNT = "COUNT(DISTINCT o.order_id)"
AOV = f"{GROSS} / NULLIF({COUNT}, 0)"
DISCOUNT = f"SUM(o.discount) / NULLIF({GROSS}, 0)"
JOIN = (
    " FROM orders o JOIN customers c ON o.customer_id = c.customer_id"
    " JOIN products p ON o.product_id = p.product_id"
)


def metric(question, expression, group="", where=""):
    columns = f"{group}, " if group else ""
    filters = f" WHERE {where}" if where else ""
    grouping = f" GROUP BY {group}" if group else ""
    return Case(question, f"SELECT {columns}{expression}{JOIN}{filters}{grouping}")


CASES = (
    metric("What is total gross revenue before discounts?", GROSS),
    metric("What is total net revenue after line discounts?", NET),
    metric("How many unique orders did we receive?", COUNT),
    metric("What is the average gross order value?", AOV),
    metric("What fraction of gross revenue was lost to discounts?", DISCOUNT),
    metric("Return country and gross revenue, grouped by country.", GROSS, "c.country"),
    metric("Return segment and net revenue, grouped by segment.", NET, "c.segment"),
    metric("Return category and unique order count for each category.", COUNT, "p.category"),
    metric("Return brand and fraction of gross revenue lost to discounts.", DISCOUNT, "p.brand"),
    metric("Return country, category, and gross revenue for each pair.", GROSS, "c.country, p.category"),
    metric("Return category and net revenue for orders from India.", NET, "p.category", "c.country = 'India'"),
    metric("What was gross revenue for Premium customers in India?", GROSS, where="c.country = 'India' AND c.segment = 'Premium'"),
    metric("How many unique orders included Electronics?", COUNT, where="p.category = 'Electronics'"),
    metric("Return segment and average gross order value for US customers.", AOV, "c.segment", "c.country = 'USA'"),
    metric("For Books, return country and net revenue.", NET, "c.country", "p.category = 'Books'"),
    metric("How many unique orders included BrandA products for UK customers?", COUNT, where="p.brand = 'BrandA' AND c.country = 'UK'"),
    metric("What was gross revenue from January 1 through March 31, 2024?", GROSS, where="o.order_date >= DATE '2024-01-01' AND o.order_date < DATE '2024-04-01'"),
    metric("Return country and net revenue for December 2024.", NET, "c.country", "o.order_date >= DATE '2024-12-01' AND o.order_date < DATE '2025-01-01'"),
    metric("How many unique orders were made before July 1, 2024?", COUNT, where="o.order_date < DATE '2024-07-01'"),
    metric("Return category and gross revenue on or after October 1, 2024.", GROSS, "p.category", "o.order_date >= DATE '2024-10-01'"),
    metric("Return country, segment, and unique order count for Books.", COUNT, "c.country, c.segment", "p.category = 'Books'"),
    metric("Return brand and net revenue from customers in Antarctica.", NET, "p.brand", "c.country = 'Antarctica'"),
    metric("How many unique orders were made on or after January 1, 2030?", COUNT, where="o.order_date >= DATE '2030-01-01'"),
    Case("What are our best products?", None),
    Case("How is the business doing lately?", None),
)
