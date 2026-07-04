import pandas as pd
import numpy as np
import json

np.random.seed(21)

vendors = ["Alpha Supplies Ltd", "Bright Logistics", "Cognizant Business Services",
           "Deccan Traders", "Everest Consulting", "Falcon IT Solutions",
           "Global Print Co", "Horizon Facilities"]

# ---------------- Unstructured documents (emails/messages) for LLM classification+extraction ----------------
templates = {
    "Invoice Dispute": [
        "Hi team, we received invoice {inv} from {vendor} for INR {amt}, but our PO only authorized a lower amount. Can someone review this discrepancy before we release payment?",
        "There's a mismatch on {vendor}'s invoice {inv} — billed INR {amt} but the delivered quantity was short. Please hold payment pending review.",
        "Flagging invoice {inv} from {vendor}: the amount INR {amt} doesn't match the agreed contract rate. Requesting a credit note.",
    ],
    "Payment Confirmation": [
        "This confirms payment of INR {amt} has been processed to {vendor} against invoice {inv} on {date}.",
        "Payment reference for {vendor}, invoice {inv}, amount INR {amt}, has been settled as of {date}. Please update your records.",
        "{vendor} invoice {inv} for INR {amt} paid successfully on {date}. Attaching the remittance advice for your files.",
    ],
    "Contract Amendment": [
        "Please note the updated payment terms with {vendor} effective {date} — net terms have changed from 30 to 45 days.",
        "We've revised the master service agreement with {vendor}, effective {date}. Updated pricing applies to all POs raised after this date.",
        "Contract amendment for {vendor} approved: unit pricing revised effective {date}. Update the vendor master accordingly.",
    ],
    "Reconciliation Query": [
        "Our bank statement shows a debit of INR {amt} on {date} that doesn't tie to any GL entry for {vendor}. Can finance ops investigate?",
        "There's an unmatched transaction in the {date} bank feed for INR {amt}, possibly related to {vendor}. Requesting reconciliation support.",
        "GL entry for {vendor} shows INR {amt} but the bank statement for {date} reflects a different figure. Please reconcile.",
    ],
    "General Inquiry": [
        "Can you share the latest vendor master list? We need to onboard a new supplier this quarter.",
        "What's the current approval threshold for procurement in the Operations department?",
        "Requesting a status update on the Q2 audit findings review — any timeline update would help.",
    ],
}

docs = []
doc_id = 1
for label, texts in templates.items():
    for _ in range(24):
        text_template = np.random.choice(texts)
        vendor = np.random.choice(vendors)
        inv = f"INV-{np.random.randint(10000,99999)}"
        amt = round(np.random.uniform(5000, 500000), 2)
        date = (pd.Timestamp('2026-01-01') + pd.Timedelta(days=int(np.random.randint(0, 150)))).strftime('%d-%b-%Y')
        text = text_template.format(vendor=vendor, inv=inv, amt=f"{amt:,.2f}", date=date)
        docs.append({
            "doc_id": f"DOC-{doc_id:04d}",
            "text": text,
            "true_label": label,
            "true_vendor": vendor if "{vendor}" in text_template else None,
            "true_amount": amt if "{amt}" in text_template else None,
        })
        doc_id += 1

np.random.shuffle(docs)
with open('data/unstructured_documents.json', 'w') as f:
    json.dump(docs, f, indent=2)

# ---------------- GL entries and Bank statement (for SQL reconciliation) ----------------
gl_rows = []
bank_rows = []
gl_id = 1
bank_id = 1
for _ in range(300):
    vendor = np.random.choice(vendors)
    amount = round(np.random.uniform(5000, 300000), 2)
    date = pd.Timestamp('2026-01-01') + pd.Timedelta(days=int(np.random.randint(0, 150)))
    gl_rows.append({"gl_id": gl_id, "vendor": vendor, "amount": amount,
                     "entry_date": date.strftime('%Y-%m-%d'), "account": "Accounts Payable"})
    gl_id += 1

    r = np.random.random()
    if r < 0.85:
        bank_amount = amount  # matches
    elif r < 0.93:
        bank_amount = round(amount * np.random.uniform(0.97, 1.03), 2)  # small mismatch
    else:
        bank_amount = None  # missing from bank feed entirely

    if bank_amount is not None:
        bank_rows.append({"bank_id": bank_id, "vendor": vendor, "amount": bank_amount,
                           "txn_date": (date + pd.Timedelta(days=int(np.random.randint(0, 3)))).strftime('%Y-%m-%d')})
        bank_id += 1

# add a few bank-only transactions (no GL entry — potential unauthorized payments)
for _ in range(15):
    vendor = np.random.choice(vendors)
    amount = round(np.random.uniform(5000, 150000), 2)
    date = pd.Timestamp('2026-01-01') + pd.Timedelta(days=int(np.random.randint(0, 150)))
    bank_rows.append({"bank_id": bank_id, "vendor": vendor, "amount": amount, "txn_date": date.strftime('%Y-%m-%d')})
    bank_id += 1

pd.DataFrame(gl_rows).to_csv('data/gl_entries.csv', index=False)
pd.DataFrame(bank_rows).to_csv('data/bank_statement.csv', index=False)

print(f"Documents: {len(docs)} | GL entries: {len(gl_rows)} | Bank txns: {len(bank_rows)}")
