"""
GenAI-Assisted Financial Document Processing — Main Pipeline
Author: Lavanya Kunche

End-to-end run:
  1. Load unstructured finance documents
  2. Classify + extract fields using the LLM processor (mock or live)
  3. Evaluate classification accuracy against ground truth
  4. Run SQL reconciliation queries against the GL/bank database
  5. Write results + metrics for the dashboard
"""

import json
import sqlite3
import pandas as pd
from llm_processor import classify_document, extract_fields, USE_LIVE_LLM


def process_documents():
    with open('data/unstructured_documents.json') as f:
        docs = json.load(f)

    results = []
    for doc in docs:
        predicted_label = classify_document(doc['text'])
        extracted = extract_fields(doc['text'])
        results.append({
            "doc_id": doc['doc_id'],
            "text": doc['text'],
            "true_label": doc['true_label'],
            "predicted_label": predicted_label,
            "correct": predicted_label == doc['true_label'],
            "extracted_vendor": extracted.get('vendor_name'),
            "extracted_amount": extracted.get('amount'),
            "extracted_date": extracted.get('date_mentioned'),
        })

    df = pd.DataFrame(results)
    overall_accuracy = df['correct'].mean()
    per_category = df.groupby('true_label')['correct'].mean()

    print(f"Mode: {'LIVE' if USE_LIVE_LLM else 'MOCK'}")
    print(f"Overall classification accuracy: {overall_accuracy:.1%}")
    print("\nPer-category accuracy:")
    print(per_category)

    df.to_csv('data/document_processing_results.csv', index=False)

    metrics = {
        "mode": "LIVE" if USE_LIVE_LLM else "MOCK",
        "total_documents": len(df),
        "overall_accuracy": round(overall_accuracy, 4),
        "per_category_accuracy": per_category.round(4).to_dict(),
    }
    with open('data/classification_metrics.json', 'w') as f:
        json.dump(metrics, f, indent=2)

    return df, metrics


def run_reconciliation():
    """
    One-to-one greedy reconciliation: for each GL entry, match the closest
    unmatched bank transaction for the same vendor within a 3-day window.
    (A plain SQL join on vendor+date-window over-counts when several
    transactions for the same vendor fall in the same window — this greedy
    pass avoids that many-to-many blow-up and gives a true 1:1 match rate.)
    """
    conn = sqlite3.connect('db/finance.db')
    gl = pd.read_sql("SELECT * FROM gl_entries", conn)
    bank = pd.read_sql("SELECT * FROM bank_statement", conn)
    conn.close()

    gl['entry_date'] = pd.to_datetime(gl['entry_date'])
    bank['txn_date'] = pd.to_datetime(bank['txn_date'])

    bank_available = bank.copy()
    bank_available['matched'] = False

    matched_rows, mismatch_rows, no_bank_rows = [], [], []

    for _, g in gl.iterrows():
        candidates = bank_available[
            (bank_available['vendor'] == g['vendor']) &
            (~bank_available['matched']) &
            ((bank_available['txn_date'] - g['entry_date']).abs().dt.days <= 3)
        ].copy()

        if candidates.empty:
            no_bank_rows.append(g.to_dict())
            continue

        candidates['amt_diff'] = (candidates['amount'] - g['amount']).abs()
        best = candidates.sort_values('amt_diff').iloc[0]
        bank_available.loc[bank_available['bank_id'] == best['bank_id'], 'matched'] = True

        row = {**g.to_dict(), 'bank_id': best['bank_id'], 'bank_amount': best['amount'],
               'txn_date': best['txn_date'], 'variance': round(abs(g['amount'] - best['amount']), 2)}
        if row['variance'] < 0.01:
            matched_rows.append(row)
        else:
            mismatch_rows.append(row)

    no_gl_rows = bank_available[~bank_available['matched']].drop(columns=['matched'])

    matched = pd.DataFrame(matched_rows)
    mismatches = pd.DataFrame(mismatch_rows)
    no_bank_match = pd.DataFrame(no_bank_rows)

    total_gl = len(gl)
    recon_metrics = {
        "total_gl_entries": total_gl,
        "fully_matched": len(matched),
        "amount_mismatches": len(mismatches),
        "no_bank_match": len(no_bank_match),
        "unrecorded_bank_txns": len(no_gl_rows),
        "match_rate_pct": round(len(matched) / total_gl * 100, 1),
    }
    print("\n=== Reconciliation Summary ===")
    print(json.dumps(recon_metrics, indent=2))

    with open('data/reconciliation_metrics.json', 'w') as f:
        json.dump(recon_metrics, f, indent=2)

    matched.to_csv('data/recon_matched.csv', index=False)
    mismatches.to_csv('data/recon_mismatches.csv', index=False)
    no_bank_match.to_csv('data/recon_no_bank_match.csv', index=False)
    no_gl_rows.to_csv('data/recon_unrecorded_bank_txns.csv', index=False)

    return recon_metrics


if __name__ == '__main__':
    print("=== Step 1-3: LLM Document Classification & Extraction ===")
    doc_results, class_metrics = process_documents()
    print("\n=== Step 4: SQL Reconciliation ===")
    recon_metrics = run_reconciliation()
