# Afterday BI - Enterprise Business Intelligence Platform

Welcome to **Afterday BI**, a production-ready, highly extensible and modern Business Intelligence (BI) and analytics platform written completely in Python.

It features a high-fidelity visual workstation comparable to Microsoft Power BI, Tableau, Qlik, and Looker, complete with a companion lightweight viewer application, **Afterday Viewer**.

---

## Technical Architecture (Clean Architecture)

The project structure is organized according to clean, modular separation of concerns to support infinite expansion:

```text
afterday_bi/
├── ai/                 # Local LLM Copilot & Anomaly, Forecasting Machine Learning Engines
├── core/               # Cryptographic .afterday Packager, Document state manager, Undo/Redo commands
├── data/               # DuckDB & SQLite database connection drivers and API streamers
├── formula_engine/     # Advanced Lexer and Parser evaluator for DAX-like expressions
├── query_engine/       # Power Query-like applied steps and advanced SQL analysis engine
├── ui/                 # Interactive widgets, styling, ribbon bar, node graphs, and visualization
├── tests/              # Full headless unit & integration test coverage
├── main.py             # Active entry point for desktop editing designer workspace
└── viewer.py           # Dedicated entry point for read-only consumption mode
```

---

## Features Showcase

1. **Modern Premium Theme UI**
   - Ribbon layout with all 15 operational tabs.
   - Fully dockable panels (Fields lists, AI helper chat context, properties inspector).
   - High Contrast, Dark, and Light mode stylesheets.

2. **Proprietary Secured File Package (`.afterday`)**
   - High-performance, compressed zip container.
   - Fully encrypted using industry-standard **AES-256-CFB**.
   - Digitally signed with **HMAC-SHA256** to prevent tampering or corruption during offline transfers.

3. **Power Query Transformer & Profiler**
   - Applied steps design (split, merge, replace, group-by, fuzzy match with SequenceMatcher).
   - Complete column quality distribution metrics, distinct counts, and missing value checks.

4. **Interactive Graph Modeler**
   - Visual drag & drop diagram interface (`QGraphicsView` based).
   - Star and Snowflake schema relationships representation with dynamic connecting links.

5. **Advanced Formula Engine (DAX-like)**
   - Custom parser evaluating aggregates (SUM, MIN, COUNT), local variable declarations (`VAR/RETURN`), divide and conditional logical expressions.

6. **Local LLM & ML Analytics**
   - Smart AI Copilot offering trend explanations, KPI proposals, and natural language query generation.
   - Statistical anomaly detection and trend forecasting via linear extrapolation.

---

## Installation & Setup

Ensure you are running Python 3.12+ and have the required packages installed:

```bash
pip install PySide6 pandas polars pyarrow duckdb matplotlib plotly cryptography openpyxl pytest
```

### Running the Designer Workspace (Afterday BI)
```bash
python3 afterday_bi/main.py
```

### Running the Companion Client (Afterday Viewer)
```bash
python3 afterday_bi/viewer.py
```

---

## Running the Automated Headless Test Suite

Verify all aspects of core math, data transformations, security signatures, AI generation, and UI widgets through headless test runs:

```bash
python3 -m pytest afterday_bi/tests/
```
