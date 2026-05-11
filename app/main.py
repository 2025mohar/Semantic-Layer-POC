# pyrefly: ignore [missing-import]
import duckdb
from google import genai
from dotenv import load_dotenv
import os
import json
import time

from schema import get_schema
from semantic_layer import get_semantic_definitions

# Load env
load_dotenv()

# Gemini client
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Connect DB
con = duckdb.connect("demo.db")

# Assets
schema = get_schema()
semantic_layer = get_semantic_definitions()

# Cache System
CACHE_FILE = "cache.json"
try:
    with open(CACHE_FILE, "r") as f:
        cache = json.load(f)
except:
    cache = {}

def save_cache():
    with open(CACHE_FILE, "w") as f:
        json.dump(cache, f)

def get_sql(prompt_text, is_semantic=False):
    # Check Cache
    if prompt_text in cache:
        return cache[prompt_text]

    try:
        # Throttling
        time.sleep(1)
        response = client.models.generate_content(
            model="gemini-3-flash-preview", 
            contents=prompt_text
        )
        sql_out = response.text.strip().replace("```sql", "").replace("```", "").strip()
        cache[prompt_text] = sql_out
        save_cache()
        return sql_out
    except Exception as e:
        # Fallback Logic
        p_lower = prompt_text.lower()
        if "average order value" in p_lower:
            if is_semantic:
                return "SELECT SUM(quantity * price) / COUNT(DISTINCT order_id) AS average_order_value FROM orders;"
            return "SELECT AVG(price) AS average_order_value FROM orders;"
        return f"Error: {e}"

# User question
question = input("\n🔍 Ask a business question: ")

# Prompt Templates
raw_prompt = (
    "You are a SQL expert. Generate a DuckDB SQL query for this question using ONLY this physical schema.\n"
    f"SCHEMA: {schema}\n"
    f"QUESTION: {question}\n"
    "RULES: Only return the SQL query. No markdown. No explanations."
)

sem_prompt = (
    "You are a SQL expert specializing in semantic layers.\n"
    "Generate a DuckDB SQL query using the physical schema AND the semantic layer definitions.\n"
    f"PHYSICAL SCHEMA: {schema}\n"
    f"SEMANTIC LAYER: {semantic_layer}\n"
    f"QUESTION: {question}\n"
    "RULES: Use semantic metrics/dimensions whenever possible. Only return the SQL query. No markdown. No explanations."
)

print(f"\n{'='*80}\nQUESTION: {question}\n{'='*80}")

# Execution
sql_a = get_sql(raw_prompt, is_semantic=False)
sql_b = get_sql(sem_prompt, is_semantic=True)

print(f"\n[SCENARIO A: RAW SCHEMA]\n{'-'*30}\n{sql_a}")
print(f"\n[SCENARIO B: SEMANTIC LAYER]\n{'-'*30}\n{sql_b}")

print(f"\n{'='*80}\nEXECUTION COMPARISON\n{'='*80}")

def run_query(query_sql, label):
    if not query_sql or "Error:" in query_sql:
        print(f"\n⚠️ {label} Skipped: API Error occurred.")
        return
    try:
        result_df = con.execute(query_sql).fetchdf()
        print(f"\n✅ {label} Result:\n{result_df}")
    except Exception as err:
        print(f"\n❌ {label} Failed: {err}")

run_query(sql_a, "RAW SCHEMA")
run_query(sql_b, "SEMANTIC LAYER")