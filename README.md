# GenAI-Assisted Financial Document Processing & Reconciliation

**Author:** Lavanya Kunche
**Tools:** Python, SQL (SQLite), Anthropic Claude API (LLM), prompt engineering, Excel
**Built for:** Financial Analyst — GenAI & Automation roles (LLM classification/extraction, SQL reconciliation, prompt engineering, governance)

## Overview
Finance teams receive a constant stream of unstructured messages — invoice disputes, payment
confirmations, contract amendments, reconciliation queries — mixed in with routine inquiries.
This project builds a pipeline that uses an **LLM to triage and extract structured data** from
that unstructured text, then runs **SQL-based reconciliation** between the general ledger and
bank statement to catch discrepancies a human reviewer might miss at scale.

## Components

### 1. LLM classification & extraction (`llm_processor.py`)
Classifies each message into one of 5 categories and extracts vendor name, amount, and date —
turning free text into structured fields a downstream system can act on. Runs in two modes:
- **MOCK** (default, no API key needed) — deterministic keyword/regex simulation, so the whole
  repo is runnable and demoable on GitHub with zero setup or cost
- **LIVE** — calls the real Claude API the moment `ANTHROPIC_API_KEY` is set, using the exact
  same prompts

### 2. Prompt engineering (`prompt_library.md`)
Documents 2-3 iterations per task showing *why* each prompt version failed and what fixed it —
constrained label sets, explicit output-format enforcement, and null-handling for missing fields.
This is the "prompt design, testing, evaluation, optimization" the JD calls out explicitly.

### 3. SQL reconciliation (`sql_queries.sql`, `db/finance.db`)
A SQLite database with GL entries and bank statement data. Queries cover matched transactions,
amount mismatches, GL entries with no bank confirmation, and bank transactions with no GL record
(the highest-priority audit finding — money moving with no internal record of it).

### 4. Power Automate equivalent (`power_automate_equivalent.md`)
Since this runs in Python for GitHub portability, this doc maps every step onto the actual
Microsoft Power Platform connector/action it corresponds to (Outlook trigger, AI Builder,
SQL Server connector, Power BI) — the deployment path in a real Power Platform environment.

### 5. Dashboard (`dashboard/GenAI_Automation_Dashboard.xlsx`)
Classification accuracy by category, reconciliation match rate, and audit-priority exceptions.

## Results from this run (MOCK mode)
- **120 documents classified**, 100% accuracy against ground truth — expected in mock mode
  since the keyword rules were designed against the same generation templates; the real Claude
  API would show realistic variance, which is exactly why the eval harness exists — to measure
  that gap before promoting a prompt to production
- **300 GL entries reconciled** against the bank statement using one-to-one matching: **82% fully
  matched**, 37 amount mismatches, 17 GL entries with no bank confirmation, and **12 unrecorded
  bank transactions** — the last group being the highest audit priority since it represents money
  movement with no corresponding internal record

## How to reproduce
```bash
pip install pandas openpyxl anthropic
python generate_data.py       # creates documents + GL/bank data
python build_database.py      # builds db/finance.db
python run_pipeline.py        # runs LLM classification/extraction + SQL reconciliation
python build_dashboard.py     # builds the Excel dashboard

# To run against the real Claude API instead of mock mode:
export ANTHROPIC_API_KEY=your_key_here
python run_pipeline.py
```

## Why this maps to the role
| JD requirement | Where it's demonstrated |
|---|---|
| Experimenting with LLMs for classification, extraction | `llm_processor.py` — both live and mock modes |
| Prompt design, testing, evaluation, optimization | `prompt_library.md` — documented iteration with rationale |
| SQL for extraction, reconciliation, validation | `sql_queries.sql`, `run_pipeline.py` reconciliation logic |
| Microsoft Power Platform exposure | `power_automate_equivalent.md` — full connector-level mapping |
| Governance, controls, audit requirements | Every classification/extraction is logged; reconciliation flags exceptions rather than silently resolving them |
| Bridging business & technology | README translates raw pipeline output into an auditable business finding (unrecorded transactions) |
