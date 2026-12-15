# Semantic Layer POC for AI Analytics

This project measures how business metric definitions and a SQL compiler affect the accuracy of text-to-SQL on a synthetic commerce dataset.

## 🚀 The Core Comparison

The benchmark compares three approaches on the same questions and model:

1. **Raw SQL** receives the physical schema.
2. **Semantic SQL** receives the schema and business definitions.
3. **Compiled metrics** asks the model to select a metric, grouping dimensions,
   and filters. Python validates those choices, compiles one SELECT, and binds
   filter values as parameters.

The suite contains 25 questions covering aggregates, joins, date filters, empty
results, and clarification. Query results are compared as unordered rows with
duplicates preserved.

### Local benchmark results

One run on December 15, 2026 used the same locally installed Qwen3 14B model
and 25 synthetic questions for all three approaches. Both SQL approaches used
read-only DuckDB. The evaluator counted full-result matches and correct
clarification responses.

| Approach | Correct | Incorrect | Query or validation errors | API errors |
| --- | ---: | ---: | ---: | ---: |
| Raw SQL | 10/25 (40%) | 15 | 0 | 0 |
| Semantic SQL | 17/25 (68%) | 6 | 2 | 0 |
| Compiled metrics | 10/25 (40%) | 3 | 12 | 0 |

- **Raw SQL:** For net revenue after line discounts, it used
  `SUM((price * quantity) * (1 - discount))` and returned −47,294,619. The
  reference subtracts the discount amount and returns 1,872,785.
- **Semantic SQL:** For average gross order value, it queried
  `SELECT average_order_value FROM orders`. DuckDB rejected the nonexistent
  column. The reference calculates gross revenue divided by unique orders
  and returns 1,936.493.
- **Compiled metrics:** For Indian net revenue by category, the model used
  `string_value` in a filter where the schema requires `value`. Validation
  rejected the request before generating SQL. The reference returns three
  category totals.

The 28-point improvement applies to semantic prompting on this dataset and
model. The compiled approach enforces the metric formulas for valid requests,
and its filter-format errors limited end-to-end accuracy in this run.

[Full benchmark output](evaluation/qwen3-14b.json) · [Qwen3 14B model card](https://huggingface.co/Qwen/Qwen3-14B)

### Example

Average gross order value is total gross revenue divided by the number of unique
orders. The seeded dataset includes orders with multiple lines, so averaging
line prices gives a different answer. The benchmark compares both prompt
variants with the same reference query.

## 🛠️ Project Structure

- `app/main.py`: The interactive comparison engine (Run this to see side-by-side results).
- `app/semantic_layer.py`: The "Source of Truth" where prompt context for metrics is defined.
- `app/database.py`: The data generator (Creates 1,000 orders in DuckDB).
- `app/schema.py`: Physical database schema definitions.
- `benchmark.py`: Automated testing suite for comparing accuracy across different models.

---

## 💡 How It Works

### The Problem: "Context Gap"
AI models are excellent at SQL syntax but lack **Business Context**. In a raw database, a "customer" might be defined by `status='active'`, but the AI doesn't know that. It might simply count all rows in the `customers` table, leading to incorrect metrics.

### The Solution: Semantic Layer
By providing a middle layer that defines:
- **Metrics**: Standardized calculations (e.g., `Revenue = price * quantity`).
- **Dimensions**: Standardized attributes (e.g., `Country`, `Segment`).
- **Joins**: Pre-defined relationships between tables.

The semantic prompt provides metric definitions. The benchmark checks whether the model applied them correctly.

---

## 💻 Getting Started

### 1. Setup Environment
```bash
# Clone the repository
git clone https://github.com/2025mohar/Semantic-Layer-POC.git
cd Semantic-Layer-POC

# Create a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Set up the local model

Install [Ollama](https://ollama.com/), start it, and pull Qwen3. The benchmark
and interactive CLI use your local model by default, with no API key.

```bash
ollama pull qwen3:14b
```

On a smaller machine, pull `qwen3:4b` and pass `--model qwen3:4b` to either
command. The published benchmark uses `qwen3:14b`.

### 3. Initialize Database
Generate the sample data for the demo:
```bash
python3 app/database.py
```

### 4. Run the Comparison
Launch the interactive CLI to ask questions:
```bash
python3 -m app.main
```

---

## 📊 Running Benchmarks
To run a batch evaluation of multiple questions and see the accuracy difference:
```bash
python3 benchmark.py --output evaluation/run.json
# Print the deterministic reference results without an API call
python3 benchmark.py --references-only --output evaluation/references.json
```

To compare against Gemini, install the optional SDK with `pip install google-genai`,
set `GEMINI_API_KEY` in the ignored local `.env`, and add `--provider gemini` to the command.

A live report records the UTC run time, requested model, response model version
when provided, accuracy by approach, API and query errors, generated SQL, and
expected and actual rows. The console shows one incorrect result or query error
per approach when available. The reference-only run makes no API calls and
reports no model accuracy.

---

## 📜 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

**Author**: Mohar
**Objective**: Proof of Concept for AI-driven Analytics Governance.
