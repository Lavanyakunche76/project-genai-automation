-- ============================================================
-- Financial Reconciliation & Validation Queries
-- Author: Lavanya Kunche
-- Database: db/finance.db (SQLite)
-- ============================================================
-- These queries perform GL-to-Bank reconciliation, the core SQL
-- skill listed in the JD ("SQL queries for data extraction,
-- reconciliation, validation, and analytics").
--
-- NOTE: queries 1-4 below are exploratory/ad-hoc — useful for a human
-- analyst investigating a specific vendor, but they can double-count
-- when several transactions for the same vendor land in the same
-- date window (a plain join isn't one-to-one). The production numbers
-- reported by run_pipeline.py use a one-to-one greedy match in pandas
-- for that reason. Query 5 (vendor summary) is not affected.
-- ============================================================

-- 1. FULLY MATCHED transactions: same vendor, same amount, within a 3-day window
SELECT
    g.gl_id, g.vendor, g.amount AS gl_amount, g.entry_date,
    b.bank_id, b.amount AS bank_amount, b.txn_date
FROM gl_entries g
JOIN bank_statement b
    ON g.vendor = b.vendor
    AND ABS(g.amount - b.amount) < 0.01
    AND ABS(JULIANDAY(b.txn_date) - JULIANDAY(g.entry_date)) <= 3;

-- 2. AMOUNT MISMATCHES: same vendor and date window, but amounts differ
SELECT
    g.gl_id, g.vendor, g.amount AS gl_amount, b.amount AS bank_amount,
    ROUND(ABS(g.amount - b.amount), 2) AS variance,
    ROUND(ABS(g.amount - b.amount) / g.amount * 100, 2) AS variance_pct,
    g.entry_date, b.txn_date
FROM gl_entries g
JOIN bank_statement b
    ON g.vendor = b.vendor
    AND ABS(JULIANDAY(b.txn_date) - JULIANDAY(g.entry_date)) <= 3
    AND ABS(g.amount - b.amount) >= 0.01
ORDER BY variance DESC;

-- 3. GL ENTRIES WITH NO MATCHING BANK TRANSACTION (payment recorded but not seen in bank feed)
SELECT g.*
FROM gl_entries g
WHERE NOT EXISTS (
    SELECT 1 FROM bank_statement b
    WHERE b.vendor = g.vendor
      AND ABS(JULIANDAY(b.txn_date) - JULIANDAY(g.entry_date)) <= 3
);

-- 4. BANK TRANSACTIONS WITH NO GL ENTRY (potential unauthorized/unrecorded payments — highest audit priority)
SELECT b.*
FROM bank_statement b
WHERE NOT EXISTS (
    SELECT 1 FROM gl_entries g
    WHERE g.vendor = b.vendor
      AND ABS(JULIANDAY(b.txn_date) - JULIANDAY(g.entry_date)) <= 3
);

-- 5. VENDOR-LEVEL RECONCILIATION SUMMARY: match rate and total exposure per vendor
SELECT
    g.vendor,
    COUNT(DISTINCT g.gl_id) AS total_gl_entries,
    SUM(g.amount) AS total_gl_amount,
    ROUND(100.0 * SUM(CASE WHEN EXISTS (
        SELECT 1 FROM bank_statement b
        WHERE b.vendor = g.vendor
          AND ABS(g.amount - b.amount) < 0.01
          AND ABS(JULIANDAY(b.txn_date) - JULIANDAY(g.entry_date)) <= 3
    ) THEN 1 ELSE 0 END) / COUNT(*), 1) AS match_rate_pct
FROM gl_entries g
GROUP BY g.vendor
ORDER BY match_rate_pct ASC;
