# Part 1: Payments & Fraud Analytics

## Overview
This module covers merchant/transaction spreadsheet analysis, SQL fraud-pattern
detection, payment reconciliation, and a code-generated four-layer dashboard for
Paytm Payments, all built against one synthetic dataset generated with a fixed
random seed (seed 42, no real Paytm data used).

## How to run (in this order)
```bash
pip install pandas numpy openpyxl matplotlib

cd payments_fraud_analytics
python generate_data.py     # writes merchants.csv, users.csv, ledger.csv, gateway_export.csv
python reconcile.py         # runs reconcile_payments() and prints the 4 discrepancy counts
python dashboard.py         # builds the 4 dashboard PNGs from the CSVs above
# merchant_workbook.xlsx and paytm_payments.db are committed pre-built; open the workbook
# in Excel/Sheets/LibreOffice to inspect formulas, or open the .db with any SQLite client
# to run the queries in sql_queries.sql.
```
`generate_data.py` must be run with `payments_fraud_analytics/` as the working directory
(it writes CSVs via relative paths).

## Design Decisions
- **GMV definition:** GMV is summed over `status == "captured"` transactions only — it
  represents value actually processed, not value attempted. Success rate and both
  chargeback-ratio metrics are count-based across *all* statuses (captured/failed/chargeback),
  per the brief's exact definitions.
- **MDR fee-tier assumptions (HLOOKUP table, `MDR_Rates` sheet):** UPI 0.0% (regulatory
  zero-MDR mandate on UPI in India), Wallet 1.5%, Card 2.0%, Netbanking 1.0% — illustrative
  figures broadly consistent with real-world Indian MDR structures, chosen for the exercise.
- **"High-Value Merchant Day" classification cutoff:** a transaction is flagged when its
  merchant's total `amount_inr` for that calendar day exceeds INR 5,000 **and** the
  merchant's region is not "East" (computed via `SUMIFS` over same-merchant/same-day rows,
  equivalent to reading the value off a merchant-day pivot table).
- **Reconciliation logic (`reconcile.py`):** uses set-theoretic ID comparison (`isin`) to find
  rows missing on each side, and an inner `pd.merge` on `transaction_id` to diff amount and
  status for rows present in both files.
- **SQL bounds:** burner-account query enforces a strict `0 <= age_days < 30` window (never
  negative, never exactly 30+); velocity-attack query groups by `user_id` and a floored
  10-minute time bucket of `transaction_time`, per the brief's grading clarification.
- **Chart choices:** headline layer as 4 flat scorecards; trends layer as a dual-axis
  line+bar (GMV vs. chargeback count) to show both series without rescaling either; breakdown
  layer as two side-by-side bar charts (by payment method, by category); details layer as a
  saved table image (not a live DataFrame) with flagged rows shaded to satisfy the
  "no live/printed DataFrame" requirement.

## Dashboard Interpretations
- **Headline Layer:** Total GMV is ₹290,382 with an 85.6% success rate. The reconciliation
  match rate is 90.5%, meaning roughly 1 in 10 ledger transactions has a discrepancy in the
  gateway export somewhere (missing, amount, or status), which the Part C reconciliation
  breakdown explains further. The count-based chargeback ratio sits at 5.12% platform-wide —
  notably above what a healthy payments platform would target, driven largely by the
  deliberately injected burner-account fraud.
- **Trends Layer:** Daily GMV holds a fairly steady baseline across the 30-day window,
  while daily chargeback counts spike sharply on the specific days the burner-account and
  velocity-attack rows were injected. The two series don't move together — a GMV spike alone
  isn't a fraud signal, but a chargeback-count spike without a matching GMV spike is exactly
  the pattern a burner-account attack produces (many high-risk txns, each individually small).
  This separation argues for monitoring chargeback count as its own alert rather than inferring
  it from GMV trends.
- **Breakdown Layer:** UPI carries the highest transaction volume (276 of 547 txns), but
  Cards show the highest chargeback rate at 13.2%, versus 1.0–3.6% for Wallet/Netbanking/UPI.
  This mirrors real-world card-not-present risk, where cards are more exposed to disputes than
  push-payment rails like UPI. It suggests fraud controls (velocity checks, step-up
  authentication) should be weighted toward card transactions even though cards aren't the
  highest-volume method.
- **Details Layer:** 7 of the top 10 merchants by transaction count exceed the 1%
  per-merchant chargeback-ratio threshold and are flagged "HIGH RISK" in the table. The two
  highest ratios (Merchant_027 at 18.75% and Merchant_029 at 15.79%) both trace back to the
  injected burner-account fraud rows landing on those merchants, and would be the first
  candidates for underwriting review or a temporary payout hold in a real ops workflow.
