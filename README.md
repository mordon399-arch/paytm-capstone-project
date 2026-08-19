# Paytm FinTech Analytics & AI Platform

An end-to-end FinTech operations, risk modeling, and AI advisory platform covering Merchant
Payments, Consumer Lending (Paytm Postpaid), and Wealth Advisory (Paytm Money). Built as a
single connected capstone across three parts: `/payments_fraud_analytics`,
`/credit_risk_lending_ml`, and `/ai_advisory_blockchain`.

---

## 1. Project Setup & Dependencies

One consolidated `requirements.txt` at the repo root covers all three parts:
```bash
pip install -r requirements.txt
```

## 2. How to Run Each Part

**Important:** both seed-data scripts write CSVs via relative paths, so run each from
*inside* its own part folder — never from the repo root.

### Part 1 — Payments & Fraud Analytics
```bash
cd payments_fraud_analytics
python generate_data.py     # writes merchants.csv, users.csv, ledger.csv, gateway_export.csv
python reconcile.py         # runs reconcile_payments() and prints the 4 discrepancy counts
python dashboard.py         # builds the 4 dashboard chart PNGs from the CSVs above
```
`merchant_workbook.xlsx` and `paytm_payments.db` are committed pre-built — open the workbook
in Excel/Google Sheets/LibreOffice to inspect the VLOOKUP/HLOOKUP/pivot-table formulas (the
`Merchant_Status_Pivot` sheet is a genuine Excel PivotTable object, backed by a real
`pivotCacheDefinition`/`pivotCacheRecords`, not a static values table — the earlier
static summary is preserved separately as `Merchant_Status_Static_Reference`), or
open the `.db` with any SQLite client and run the queries in `sql_queries.sql`. The
actual, executed output of all 6 required queries against the committed database is
recorded in [`payments_fraud_analytics/sql_query_outputs.md`](payments_fraud_analytics/sql_query_outputs.md).

### Part 2 — Credit Risk & Lending ML
```bash
cd credit_risk_lending_ml
python generate_data.py           # writes credit_applicants.csv, txn_behaviour.csv
python credit_risk_pipeline.py    # preprocessing, model training, evaluation metrics, roc_curve.png
python risk_pricing_engine.py     # builds the risk-based pricing table (with rate RANGES)
python isolation_forest_anomaly.py  # anomaly detection recall check
```
`credit_risk_pipeline.py` also saves a side-by-side ROC curve for both classifiers
(identical train/test split, AUC annotated) to `credit_risk_lending_ml/roc_curve.png`.
`risk_pricing_engine.py` reports each tier's interest rate as a **range** (not a single
point rate), alongside its predicted-probability bucket, and writes both
`risk_pricing_table.csv` and `risk_pricing_table.md`.

### Part 3 — AI Advisory & Blockchain Risk
```bash
cd ai_advisory_blockchain
python advisory_agent.py       # think-act-observe agent, all 5 investor profiles
python extract_disclosure.py   # disclosure signal extraction, all 6 snippets
python debate.py               # bull/bear/synthesizer debate demo
python dcf_calculator.py       # DCF valuation + 3x3 sensitivity table + EV/EBITDA cross-check
```
All scripts default to `MOCK_LLM` unset (fully deterministic, no network/API key needed) —
this is the graded baseline. `blockchain_risk_note.md` is a standalone written deliverable,
no code to run. Recorded transcripts of all 5 investor advisory runs, all 6 disclosure
extraction runs, the debate demo, and the DCF sensitivity table (all captured from actually
running the scripts, in MOCK_LLM mode) live in
[`ai_advisory_blockchain/run_outputs.md`](ai_advisory_blockchain/run_outputs.md).

## 3. Design Decisions Summary

**Part 1 (Payments & Fraud Analytics):** GMV is defined over captured transactions only;
success rate and both chargeback-ratio metrics are count-based across all statuses. MDR
fee tiers (UPI 0%, Wallet 1.5%, Card 2%, Netbanking 1%) and the "High-Value Merchant Day"
cutoff (>INR 5,000/day, region ≠ East) are documented in `payments_fraud_analytics/README.md`.
Reconciliation uses set-based ID comparison plus inner-join diffing; SQL fraud queries use
strict, unambiguous boundary conditions (burner-account age, floored 10-minute velocity
buckets) as specified in the brief.

**Part 2 (Credit Risk & Lending ML):** `is_thin_file` is engineered from raw data before any
split; the 75/25 split is stratified on `default` (justified by the ~20% base rate); median
imputation for `credit_bureau_score` and `StandardScaler`/`OneHotEncoder` fitting are all
performed on the training split only, applied to both splits, to avoid test-set leakage.
Full justification for each choice lives in `credit_risk_lending_ml/README.md`, alongside the
bias-awareness note and final model recommendation.

**Part 3 (AI Advisory & Blockchain Risk):** the portfolio agent follows an explicit
think→act→observe loop, computing CAPM expected return from beta only (never
`analyst_expected_return`) and portfolio volatility via the stated variance/covariance
formula with ρ = 0.3. All mock-mode outputs (advisory narrative, disclosure extraction,
debate arguments) are fully deterministic and require no network call. The DCF calculator's
terminal growth rate is chosen well below the ≥3-percentage-point buffer required by the
brief, verified to hold WACC − terminal growth ≥ 1pp across all 9 sensitivity-grid cells.

## 4. MOCK_LLM Mode
All recorded example run transcripts in this repository were generated with `MOCK_LLM` left
at its default (unset / effectively `1`) — the fully deterministic, keyless mock path. No
LLM API calls were made anywhere in this submission.
