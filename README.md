# Semantic Layer POC for AI Analytics

This Proof of Concept (POC) demonstrates how a **Semantic Layer** significantly improves the accuracy, reliability, and business consistency of AI-driven analytics (Text-to-SQL).

## 🚀 The Core Comparison
The project compares two scenarios for an AI Agent:
1. **Scenario A (Raw Schema)**: The AI has direct access to tables but must guess the business logic.
2. **Scenario B (Semantic Layer)**: The AI is governed by a semantic definition layer (Metrics & Dimensions).

### 📊 The "Smoking Gun" Result
When asked: *"What is the average order value?"*
| Scenario | Logic Used | Result | Status |
| :--- | :--- | :--- | :--- |
| **Raw AI** | `AVG(price)` | **$266** | ❌ **Incorrect** (Averages items, not orders) |
| **Semantic AI** | `SUM(rev) / COUNT(orders)` | **$794** | ✅ **Correct** (Follows business rules) |

---

## 🛠️ Project Structure
- `app/main.py`: The interactive comparison engine (Run this to see side-by-side results).
- `app/semantic_layer.py`: The "Source of Truth" where metrics are defined.
- `app/database.py`: The data generator (Creates 1,000+ orders in DuckDB).
- `benchmark.py`: Automated testing suite.

## 📖 Key Research & Documentation
- [Research Summary](.gemini/antigravity/brain/c5f1136f-7643-433d-8eae-5ceedef336cc/research_summary.md): Deep dive into Semantic Layer tools (Cube, MetricFlow).
- [Architecture Diagrams](.gemini/antigravity/brain/c5f1136f-7643-433d-8eae-5ceedef336cc/architecture_diagrams.md): Visualizing the AI data flow.
- [Failure Analysis](.gemini/antigravity/brain/c5f1136f-7643-433d-8eae-5ceedef336cc/failure_analysis.md): Detailed breakdown of why Raw AI fails.
- [Future Scaling](.gemini/antigravity/brain/c5f1136f-7643-433d-8eae-5ceedef336cc/future_scaling.md): Roadmap for enterprise deployment.

---

## 💻 How to Run
1. **Setup**:
   ```bash
   ./venv/bin/python3 app/database.py
   ```
2. **Run Interactive Demo**:
   ```bash
   ./venv/bin/python3 app/main.py
   ```
3. **Run Benchmarks**:
   ```bash
   ./venv/bin/python3 benchmark.py
   ```

---
**Author**: Mohar
**Objective**: Proof of Concept for AI-driven Analytics Governance.
