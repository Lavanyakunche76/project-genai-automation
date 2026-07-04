# Prompt Library & Iteration Log

**Author:** Lavanya Kunche

This documents the prompt design process for the classification and extraction
tasks in `llm_processor.py` — the JD specifically calls out "prompt design,
testing, evaluation, and optimization," so the iteration itself (not just the
final prompt) is the deliverable here.

## Task 1: Document Classification

**v1 (naive):**
```
Classify this message: "{text}"
```
*Problem:* No fixed label set → the model invents its own categories
("this looks like a billing issue"), which breaks any downstream code
expecting one of N fixed values.

**v2 (constrained):**
```
Classify the following message into one of these categories:
Invoice Dispute, Payment Confirmation, Contract Amendment, Reconciliation Query, General Inquiry.
Message: "{text}"
```
*Problem:* Model sometimes adds explanation ("This is a Payment Confirmation
because...") — fine for a human, but breaks automated parsing that expects
just the label.

**v3 (final — used in `llm_processor.py`):**
```
You are a finance operations assistant. Classify the following message
into exactly one of these categories: {labels}.
Respond with only the category name, nothing else.
Message: """{text}"""
```
*Why this works:* role framing anchors the model to a finance-ops context,
the closed label list prevents drift, and "only the category name" removes
the need for fragile output-parsing logic downstream.

## Task 2: Field Extraction

**v1 (naive):** "Extract the vendor, amount, and date from this text."
*Problem:* Inconsistent output format — sometimes prose, sometimes a list,
sometimes JSON — made it impossible to parse reliably at scale.

**v2 (final — used in `llm_processor.py`):** forces a strict JSON schema with
explicit null-handling instructions, since finance messages often only
mention 1-2 of the 3 fields, and a naive prompt without null-handling causes
the model to hallucinate plausible-looking but fake values instead of saying
"not present."

## Evaluation approach
`run_pipeline.py` scores classification against a held-out `true_label` for
every synthetic document and reports per-category accuracy — the same
evaluation discipline used before promoting a prompt from a pilot into a
production automation, which is exactly the POC-to-production path the JD
describes.

## Note on mock vs. live mode
This repo runs in **MOCK mode** by default (keyword/regex-based simulation)
so it's fully demoable without an API key. Setting the `ANTHROPIC_API_KEY`
environment variable switches `llm_processor.py` to call the real Claude API
using these exact prompts — the prompts themselves don't change between modes.
