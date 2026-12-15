# pyrefly: ignore [missing-import]
import duckdb
import pandas as pd
import random
from datetime import datetime, timedelta

con = duckdb.connect("demo.db")
rng = random.Random(42)
reference_date = datetime(2025, 1, 1)

# Create customers
customers = []

countries = ["USA", "UK", "India", "Germany"]
segments = ["Premium", "Standard", "Enterprise"]

for i in range(1, 101):
    customers.append({
        "customer_id": i,
        "country": rng.choice(countries),
        "segment": rng.choice(segments),
        "signup_date": reference_date - timedelta(days=rng.randint(1, 1000))
    })

customers_df = pd.DataFrame(customers)

# Create products
products = []

categories = ["Electronics", "Clothing", "Books"]
brands = ["BrandA", "BrandB", "BrandC"]

for i in range(1, 51):
    products.append({
        "product_id": i,
        "category": rng.choice(categories),
        "brand": rng.choice(brands)
    })

products_df = pd.DataFrame(products)

# Create orders
orders = []

for order_id in range(1, 1001):
    customer_id = rng.randint(1, 100)
    order_date = reference_date - timedelta(days=rng.randint(1, 365))
    for _ in range(rng.randint(1, 4)):
        quantity = rng.randint(1, 5)
        price = rng.randint(20, 500)
        orders.append({
            "order_id": order_id,
            "customer_id": customer_id,
            "product_id": rng.randint(1, 50),
            "order_date": order_date,
            "quantity": quantity,
            "price": price,
            "discount": rng.randint(0, min(50, quantity * price)),
        })

orders_df = pd.DataFrame(orders)

# Create tables
con.execute("CREATE OR REPLACE TABLE customers AS SELECT * FROM customers_df")
con.execute("CREATE OR REPLACE TABLE products AS SELECT * FROM products_df")
con.execute("CREATE OR REPLACE TABLE orders AS SELECT * FROM orders_df")

print("Database created successfully!")