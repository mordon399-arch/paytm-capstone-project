-- SQLite Schema & 6 Required Analysis Queries

-- 1. Table Definitions (with PK / FK constraints)
CREATE TABLE IF NOT EXISTS merchants (
    merchant_id INTEGER PRIMARY KEY,
    merchant_name TEXT,
    category TEXT,
    region TEXT
);

CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    signup_date TEXT
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    user_id INTEGER,
    merchant_id INTEGER,
    transaction_time TEXT,
    amount_inr INTEGER,
    payment_method TEXT,
    status TEXT,
    risk_score INTEGER,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (merchant_id) REFERENCES merchants(merchant_id)
);

-- Query 1: Quantify Overall Chargeback Impact
SELECT 
    COUNT(transaction_id) AS total_chargeback_txns,
    COUNT(DISTINCT user_id) AS unique_users_affected,
    SUM(amount_inr) AS total_chargeback_amount_inr
FROM transactions
WHERE status = 'chargeback';

-- Query 2: Catch Burner Accounts (Signup < 30 days before transaction)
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

-- Query 3: Detect Velocity Attacks (>= 3 txns within 10-minute floor buckets)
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

-- Query 4: Merchant Transaction Breakdown (LEFT JOIN + GROUP BY / HAVING)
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

-- Query 5: Payment Method Volume and Average Risk Score
SELECT 
    payment_method,
    COUNT(transaction_id) AS txn_count,
    SUM(amount_inr) AS gmv_inr,
    ROUND(AVG(risk_score), 2) AS avg_risk_score
FROM transactions
GROUP BY payment_method
ORDER BY gmv_inr DESC;

-- Query 6: Top 5 Highest Risk Transactions (SELECT / ORDER BY / LIMIT)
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
