# pyrefly: ignore [missing-import]
import duckdb
import pandas as pd
import random
from datetime import datetime, timedelta

con = duckdb.connect("demo.db")

# Create customers
customers = []

countries = ["USA", "UK", "India", "Germany"]
segments = ["Premium", "Standard", "Enterprise"]

for i in range(1, 101):
    customers.append({
        "customer_id": i,
        "country": random.choice(countries),
        "segment": random.choice(segments),
        "signup_date": datetime.now() - timedelta(days=random.randint(1, 1000))
    })

customers_df = pd.DataFrame(customers)

# Create products
products = []

categories = ["Electronics", "Clothing", "Books"]
brands = ["BrandA", "BrandB", "BrandC"]

for i in range(1, 51):
    products.append({
        "product_id": i,
        "category": random.choice(categories),
        "brand": random.choice(brands)
    })

products_df = pd.DataFrame(products)

# Create orders
orders = []

for i in range(1, 1001):
    quantity = random.randint(1, 5)
    price = random.randint(20, 500)
    discount = random.randint(0, 50)

    orders.append({
        "order_id": i,
        "customer_id": random.randint(1, 100),
        "product_id": random.randint(1, 50),
        "order_date": datetime.now() - timedelta(days=random.randint(1, 365)),
        "quantity": quantity,
        "price": price,
        "discount": discount
    })

orders_df = pd.DataFrame(orders)

# Create tables
con.execute("CREATE OR REPLACE TABLE customers AS SELECT * FROM customers_df")
con.execute("CREATE OR REPLACE TABLE products AS SELECT * FROM products_df")
con.execute("CREATE OR REPLACE TABLE orders AS SELECT * FROM orders_df")

print("Database created successfully!")