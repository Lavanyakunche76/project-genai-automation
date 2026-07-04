"""
LLM Document Processor
Author: Lavanya Kunche

Provides classification, field extraction, and summarization of unstructured
finance documents (emails, vendor messages) using an LLM.

Two modes:
  - LIVE mode: calls the real Anthropic Claude API (requires ANTHROPIC_API_KEY)
  - MOCK mode: deterministic keyword-based simulation of what the LLM would
    return, so the pipeline is fully runnable/demoable on GitHub without an
    API key or incurring any cost. Every mock output is clearly labeled.

This mirrors a common real-world engineering pattern: a feature flag that lets
a pipeline run in CI/demo environments without live external dependencies.
"""

import os
import json
import re

LABELS = ["Invoice Dispute", "Payment Confirmation", "Contract Amendment",
          "Reconciliation Query", "General Inquiry"]

USE_LIVE_LLM = bool(os.environ.get("ANTHROPIC_API_KEY"))

CLASSIFY_PROMPT = """You are a finance operations assistant. Classify the following message
into exactly one of these categories: {labels}.
Respond with only the category name, nothing else.

Message:
\"\"\"{text}\"\"\"
"""

EXTRACT_PROMPT = """Extract the following fields from this finance message, if present:
- vendor_name
- amount (as a number, no currency symbol or commas)
- date_mentioned

Respond ONLY with valid JSON in this exact format:
{{"vendor_name": "...", "amount": ..., "date_mentioned": "..."}}
Use null for any field not present in the message.

Message:
\"\"\"{text}\"\"\"
"""


def _call_claude(prompt):
    """Real API call — used when ANTHROPIC_API_KEY is set."""
    import anthropic
    client = anthropic.Anthropic()
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=200,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


def _mock_classify(text):
    """[MOCK] Keyword-based simulation of LLM classification for offline demo."""
    t = text.lower()
    if any(k in t for k in ["dispute", "discrepancy", "mismatch", "credit note", "hold payment"]):
        return "Invoice Dispute"
    if any(k in t for k in ["payment of", "paid successfully", "remittance", "settled"]):
        return "Payment Confirmation"
    if any(k in t for k in ["amendment", "revised", "effective", "master service agreement"]):
        return "Contract Amendment"
    if any(k in t for k in ["bank statement", "unmatched", "reconcile", "bank feed"]):
        return "Reconciliation Query"
    return "General Inquiry"


def _mock_extract(text):
    """[MOCK] Regex-based simulation of LLM field extraction for offline demo."""
    vendor = None
    known_vendors = ["Alpha Supplies Ltd", "Bright Logistics", "Cognizant Business Services",
                      "Deccan Traders", "Everest Consulting", "Falcon IT Solutions",
                      "Global Print Co", "Horizon Facilities"]
    for v in known_vendors:
        if v.lower() in text.lower():
            vendor = v
            break

    amount_match = re.search(r'INR\s*([\d,]+\.\d{2})', text)
    amount = float(amount_match.group(1).replace(',', '')) if amount_match else None

    date_match = re.search(r'(\d{1,2}-[A-Za-z]{3}-\d{4})', text)
    date_mentioned = date_match.group(1) if date_match else None

    return {"vendor_name": vendor, "amount": amount, "date_mentioned": date_mentioned}


def classify_document(text):
    if USE_LIVE_LLM:
        prompt = CLASSIFY_PROMPT.format(labels=", ".join(LABELS), text=text)
        result = _call_claude(prompt)
        return result if result in LABELS else "General Inquiry"
    return _mock_classify(text)


def extract_fields(text):
    if USE_LIVE_LLM:
        prompt = EXTRACT_PROMPT.format(text=text)
        result = _call_claude(prompt)
        try:
            return json.loads(result)
        except json.JSONDecodeError:
            return {"vendor_name": None, "amount": None, "date_mentioned": None}
    return _mock_extract(text)


if __name__ == '__main__':
    mode = "LIVE (Claude API)" if USE_LIVE_LLM else "MOCK (offline demo)"
    print(f"Running in {mode} mode\n")
    sample = "This confirms payment of INR 45,230.00 has been processed to Falcon IT Solutions against invoice INV-88213 on 12-Mar-2026."
    print("Classification:", classify_document(sample))
    print("Extraction:", extract_fields(sample))
