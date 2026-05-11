# pyrefly: ignore [missing-import]
import duckdb
from google import genai
from dotenv import load_dotenv
import os
import pandas as pd
from app.schema import get_schema
from app.semantic_layer import get_semantic_definitions

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
con = duckdb.connect("demo.db")

TEST_CASES = [
    {
        "name": "Basic Metric",
        "question": "What is our total revenue?"
    },
    {
        "name": "Complex Calculation (The Trap)",
        "question": "What is the average order value across all segments?"
    },
    {
        "name": "Multi-table Join",
        "question": "Show me the net revenue by product category for India."
    },
    {
        "name": "Business Logic",
        "question": "Which brand has the highest discount impact?"
    }
]

def get_sql(prompt):
    try:
        response = client.models.generate_content(model="gemini-3-flash-preview", contents=prompt)
        return response.text.strip().replace("```sql", "").replace("```", "").strip()
    except Exception as e:
        return f"Error: {e}"

results = []

schema = get_schema()
semantic = get_semantic_definitions()

print("🚀 Starting Benchmark Suite...")

for test in TEST_CASES:
    print(f"Testing: {test['name']}...")
    
    # Scenario A
    prompt_a = f"Generate DuckDB SQL for: {test['question']}. Schema: {schema}. Rules: Only SQL, no markdown."
    sql_a = get_sql(prompt_a)
    
    # Scenario B
    prompt_b = f"Generate DuckDB SQL for: {test['question']}. Schema: {schema}. Semantic Layer: {semantic}. Rules: Use semantic layer metrics. Only SQL, no markdown."
    sql_b = get_sql(prompt_b)
    
    # Validation
    def validate_sql(sql):
        if not sql or "Error" in sql:
            return None, f"LLM Error: {sql}"
        try:
            res = con.execute(sql).fetchdf()
            return res, None
        except Exception as e:
            return None, str(e)

    res_a, err_a = validate_sql(sql_a)
    res_b, err_b = validate_sql(sql_b)
    
    # Check if they produced the same numeric result (often they won't!)
    same_result = "N/A"
    if res_a is not None and res_b is not None:
        try:
            # Compare first value of first column
            val_a = res_a.iloc[0, 0]
            val_b = res_b.iloc[0, 0]
            same_result = "YES" if val_a == val_b else "NO (Discrepancy!)"
        except:
            same_result = "Comparison Error"

    results.append({
        "Test Case": test["name"],
        "Question": test["question"],
        "Raw Works": "✅" if not err_a else "❌",
        "Semantic Works": "✅" if not err_b else "❌",
        "Same Result?": same_result,
        "Raw Error/SQL": err_a[:50] if err_a else sql_a[:50],
        "Semantic Error/SQL": err_b[:50] if err_b else sql_b[:50]
    })

df = pd.DataFrame(results)
print("\n" + "="*50)
print("BENCHMARK RESULTS")
print("="*50)
print(df.to_markdown())

# Save to artifacts
# df.to_csv("evaluation/eval_results.csv", index=False)
