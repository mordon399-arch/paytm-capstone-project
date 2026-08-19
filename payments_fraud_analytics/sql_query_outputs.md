# SQL Query Outputs — Part B (Payments & Fraud Analytics)

This file records the actual, executed output of every required SQL query against the committed `paytm_payments.db`, which is loaded directly from the committed `merchants.csv`, `users.csv`, and `ledger.csv` (seed 42, 547-row ledger, 365 users, 40 merchants). Outputs below were captured by running each query live against that exact database — nothing here is hand-typed or fabricated.

**Coverage across the 6 queries:** SELECT/WHERE/ORDER BY/LIMIT/DISTINCT (Query 6), GROUP BY/HAVING (Queries 3, 4, 5), INNER JOIN (Query 2), LEFT JOIN (Query 4).

---

## Query 1: Quantify Overall Chargeback Impact

**SQL clauses demonstrated:** SELECT, WHERE, aggregate functions (COUNT, COUNT DISTINCT, SUM)

```sql
SELECT
    COUNT(transaction_id) AS total_chargeback_txns,
    COUNT(DISTINCT user_id) AS unique_users_affected,
    SUM(amount_inr) AS total_chargeback_amount_inr
FROM transactions
WHERE status = 'chargeback';
```

**Output (1 row):**

| total_chargeback_txns | unique_users_affected | total_chargeback_amount_inr |
|---|---|---|
| 28 | 27 | 54472 |


**Chargeback impact summary:** 28 chargeback transactions, 27 unique users affected, total chargeback amount of INR 54,472.

---

## Query 2: Catch Burner Accounts (signup < 30 days before transaction, chargebacks only)

**SQL clauses demonstrated:** SELECT, INNER JOIN, WHERE, ORDER BY

```sql
SELECT
    t.transaction_id,
    t.user_id,
    t.transaction_time,
    u.signup_date,
    t.amount_inr,
    t.status,
    CAST((julianday(t.transaction_time) - julianday(u.signup_date)) AS INT) AS account_age_days
FROM transactions t
INNER JOIN users u ON t.user_id = u.user_id
WHERE t.status = 'chargeback'
  AND julianday(t.transaction_time) >= julianday(u.signup_date)
  AND (julianday(t.transaction_time) - julianday(u.signup_date)) < 30
ORDER BY t.transaction_time;
```

**Output (15 rows):**

| transaction_id | user_id | transaction_time | signup_date | amount_inr | status | account_age_days |
|---|---|---|---|---|---|---|
| TXN200001 | 352 | 2026-01-11 12:00:00 | 2025-12-31 12:00:00 | 4999 | chargeback | 11 |
| TXN200009 | 360 | 2026-01-13 13:00:00 | 2025-12-22 13:00:00 | 1999 | chargeback | 22 |
| TXN200004 | 355 | 2026-01-16 12:00:00 | 2026-01-05 12:00:00 | 4999 | chargeback | 11 |
| TXN200014 | 365 | 2026-01-18 21:00:00 | 2025-12-27 21:00:00 | 1999 | chargeback | 22 |
| TXN200010 | 361 | 2026-01-20 07:00:00 | 2026-01-11 07:00:00 | 4999 | chargeback | 9 |
| TXN200002 | 353 | 2026-01-21 14:00:00 | 2026-01-10 14:00:00 | 1999 | chargeback | 11 |
| TXN200003 | 354 | 2026-01-21 19:00:00 | 2025-12-29 19:00:00 | 4999 | chargeback | 23 |
| TXN200013 | 364 | 2026-01-22 22:00:00 | 2026-01-04 22:00:00 | 999 | chargeback | 18 |
| TXN200011 | 362 | 2026-01-23 02:00:00 | 2026-01-08 02:00:00 | 4999 | chargeback | 15 |
| TXN200006 | 357 | 2026-01-23 11:00:00 | 2026-01-19 11:00:00 | 1999 | chargeback | 4 |
| TXN200012 | 363 | 2026-01-23 17:00:00 | 2026-01-06 17:00:00 | 999 | chargeback | 17 |
| TXN200008 | 359 | 2026-01-25 22:00:00 | 2026-01-18 22:00:00 | 2999 | chargeback | 7 |
| TXN200007 | 358 | 2026-01-28 05:00:00 | 2026-01-06 05:00:00 | 999 | chargeback | 22 |
| TXN200005 | 356 | 2026-01-29 07:00:00 | 2026-01-18 07:00:00 | 2999 | chargeback | 11 |
| TXN200000 | 351 | 2026-01-30 06:00:00 | 2026-01-15 06:00:00 | 1999 | chargeback | 15 |


**Burner-account check:** this query surfaces **all 15 of the 15 seeded burner-account chargeback rows** (transaction IDs TXN200000–TXN200014), confirming the boundary condition `0 <= (transaction_time - signup_date).days < 30` is applied correctly.

---

## Query 3: Detect Velocity Attacks (>=3 txns within a floored 10-minute window)

**SQL clauses demonstrated:** SELECT, GROUP BY, HAVING, ORDER BY

```sql
SELECT
    user_id,
    strftime('%Y-%m-%d %H:', transaction_time) ||
    substr('001020304050', (CAST(strftime('%M', transaction_time) AS INT) / 10) * 2 + 1, 2) AS time_bucket_10m,
    COUNT(transaction_id) AS velocity_txn_count,
    SUM(amount_inr) AS total_bucket_amount,
    MIN(transaction_time) AS first_txn_time
FROM transactions
GROUP BY user_id, time_bucket_10m
HAVING COUNT(transaction_id) >= 3
ORDER BY first_txn_time;
```

**Output (8 rows):**

| user_id | time_bucket_10m | velocity_txn_count | total_bucket_amount | first_txn_time |
|---|---|---|---|---|
| 200 | 2026-01-01 22:00 | 4 | 1396 | 2026-01-01 22:00:00 |
| 314 | 2026-01-02 18:00 | 4 | 1496 | 2026-01-02 18:00:00 |
| 154 | 2026-01-02 22:00 | 4 | 1596 | 2026-01-02 22:00:00 |
| 59 | 2026-01-09 21:00 | 4 | 1596 | 2026-01-09 21:00:00 |
| 73 | 2026-01-12 09:00 | 4 | 1496 | 2026-01-12 09:00:00 |
| 229 | 2026-01-12 12:00 | 4 | 1496 | 2026-01-12 12:00:00 |
| 287 | 2026-01-14 14:00 | 4 | 1696 | 2026-01-14 14:00:00 |
| 345 | 2026-01-23 09:00 | 4 | 1696 | 2026-01-23 09:00:00 |


**Velocity-attack check:** this query surfaces **all 8 of the 8 seeded velocity-attack clusters**, one row per (user_id, floored-10-minute-bucket) group, each with `velocity_txn_count = 4` (matching the 4 rapid-fire transactions injected per cluster in `generate_data.py`).

---

## Query 4: Merchant Transaction Breakdown

**SQL clauses demonstrated:** SELECT, LEFT JOIN, GROUP BY, HAVING, ORDER BY

```sql
SELECT
    m.merchant_id,
    m.merchant_name,
    m.category,
    m.region,
    COUNT(t.transaction_id) AS total_txns,
    COALESCE(SUM(t.amount_inr), 0) AS total_volume_inr
FROM merchants m
LEFT JOIN transactions t ON m.merchant_id = t.merchant_id
GROUP BY m.merchant_id, m.merchant_name, m.category, m.region
HAVING total_txns > 0
ORDER BY total_volume_inr DESC;
```

**Output (40 rows):**

| merchant_id | merchant_name | category | region | total_txns | total_volume_inr |
|---|---|---|---|---|---|
| 39 | Merchant_039 | entertainment | North | 13 | 22687 |
| 13 | Merchant_013 | travel | East | 12 | 18388 |
| 7 | Merchant_007 | food_delivery | East | 16 | 15934 |
| 25 | Merchant_025 | travel | South | 17 | 15533 |
| 27 | Merchant_027 | ecommerce | North | 16 | 13584 |
| 10 | Merchant_010 | grocery | West | 14 | 13086 |
| 29 | Merchant_029 | ecommerce | North | 19 | 13081 |
| 17 | Merchant_017 | grocery | North | 13 | 13037 |
| 37 | Merchant_037 | entertainment | South | 19 | 12931 |
| 19 | Merchant_019 | grocery | North | 14 | 12836 |
| 22 | Merchant_022 | travel | South | 16 | 12534 |
| 36 | Merchant_036 | entertainment | East | 16 | 12534 |
| 16 | Merchant_016 | bill_payment | West | 20 | 11130 |
| 11 | Merchant_011 | ecommerce | North | 10 | 10940 |
| 1 | Merchant_001 | ecommerce | South | 9 | 10441 |
| 12 | Merchant_012 | ecommerce | East | 13 | 10387 |
| 33 | Merchant_033 | bill_payment | East | 11 | 10339 |
| 34 | Merchant_034 | travel | South | 16 | 10034 |
| 28 | Merchant_028 | ecommerce | South | 10 | 9540 |
| 35 | Merchant_035 | recharge | East | 14 | 9286 |
| 21 | Merchant_021 | food_delivery | East | 14 | 8886 |
| 40 | Merchant_040 | entertainment | South | 15 | 8735 |
| 3 | Merchant_003 | grocery | East | 17 | 8233 |
| 32 | Merchant_032 | food_delivery | West | 14 | 8086 |
| 30 | Merchant_030 | travel | West | 17 | 7883 |
| 15 | Merchant_015 | travel | North | 12 | 7838 |
| 6 | Merchant_006 | food_delivery | South | 14 | 7436 |
| 8 | Merchant_008 | food_delivery | North | 16 | 7434 |
| 18 | Merchant_018 | grocery | West | 11 | 7089 |
| 4 | Merchant_004 | ecommerce | East | 9 | 6941 |
| 14 | Merchant_014 | grocery | East | 12 | 6488 |
| 5 | Merchant_005 | recharge | South | 11 | 5839 |
| 26 | Merchant_026 | food_delivery | East | 12 | 5188 |
| 9 | Merchant_009 | ecommerce | North | 18 | 4982 |
| 31 | Merchant_031 | bill_payment | East | 15 | 4835 |
| 20 | Merchant_020 | food_delivery | East | 9 | 4241 |
| 38 | Merchant_038 | grocery | East | 10 | 3940 |
| 2 | Merchant_002 | grocery | West | 10 | 3640 |
| 24 | Merchant_024 | grocery | North | 13 | 3587 |
| 23 | Merchant_023 | travel | North | 10 | 3040 |

---

## Query 5: Payment Method Volume and Average Risk Score

**SQL clauses demonstrated:** SELECT, GROUP BY, ORDER BY, aggregate functions

```sql
SELECT
    payment_method,
    COUNT(transaction_id) AS txn_count,
    SUM(amount_inr) AS gmv_inr,
    ROUND(AVG(risk_score), 2) AS avg_risk_score
FROM transactions
GROUP BY payment_method
ORDER BY gmv_inr DESC;
```

**Output (4 rows):**

| payment_method | txn_count | gmv_inr | avg_risk_score |
|---|---|---|---|
| UPI | 276 | 172274 | 49.73 |
| Card | 121 | 102429 | 60.2 |
| Wallet | 96 | 71304 | 51.97 |
| Netbanking | 54 | 36596 | 56.98 |

---

## Query 6: Top 5 Highest-Risk Transactions

**SQL clauses demonstrated:** SELECT DISTINCT, WHERE, ORDER BY, LIMIT

```sql
SELECT DISTINCT
    transaction_id,
    user_id,
    merchant_id,
    amount_inr,
    payment_method,
    status,
    risk_score
FROM transactions
WHERE risk_score >= 85
ORDER BY risk_score DESC, amount_inr DESC
LIMIT 5;
```

**Output (5 rows):**

| transaction_id | user_id | merchant_id | amount_inr | payment_method | status | risk_score |
|---|---|---|---|---|---|---|
| TXN200004 | 355 | 19 | 4999 | Card | chargeback | 100 |
| TXN100156 | 21 | 20 | 2999 | UPI | captured | 100 |
| TXN200007 | 358 | 36 | 999 | Card | chargeback | 100 |
| TXN100436 | 330 | 25 | 799 | UPI | captured | 100 |
| TXN100498 | 154 | 31 | 499 | Wallet | captured | 100 |

---
