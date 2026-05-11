def get_schema():

    return """
    TABLE: customers
    columns:
    - customer_id
    - country
    - segment
    - signup_date

    TABLE: products
    columns:
    - product_id
    - category
    - brand

    TABLE: orders
    columns:
    - order_id
    - customer_id
    - product_id
    - order_date
    - quantity
    - price
    - discount
    """