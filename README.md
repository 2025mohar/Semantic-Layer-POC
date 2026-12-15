# Semantic Layer POC for AI Analytics

This Proof of Concept (POC) demonstrates how a **Semantic Layer** significantly improves the accuracy, reliability, and business consistency of AI-driven analytics (Text-to-SQL).

## 🚀 The Core Comparison

The project compares two scenarios for an AI Agent:
1. **Scenario A (Raw Schema)**: The AI has direct access to tables but must guess the business logic.
2. **Scenario B (Semantic Layer)**: The AI is governed by a semantic definition layer (Metrics & Dimensions).

### Example

Average gross order value is total gross revenue divided by the number of unique
orders. The seeded dataset includes orders with multiple lines, so averaging
line prices gives a different answer. The benchmark compares both prompt
variants with the same reference query.

## 🛠️ Project Structure

- `app/main.py`: The interactive comparison engine (Run this to see side-by-side results).
- `app/semantic_layer.py`: The "Source of Truth" where prompt context for metrics is defined.
- `app/database.py`: The data generator (Creates 1,000+ orders in DuckDB).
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

### 2. Configure API Keys
Create a `.env` file in the root directory and add your Gemini API key:
```bash
cp .env.example .env
# Edit .env and add your key: GEMINI_API_KEY=your_actual_key
```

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
python3 benchmark.py --model gemini-3-flash-preview
# Print the deterministic reference results without an API call
python3 benchmark.py --references-only
```

---

## 📜 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

**Author**: Mohar
**Objective**: Proof of Concept for AI-driven Analytics Governance.
