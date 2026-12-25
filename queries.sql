-- Demo queries for the presentation (run in DB Browser for SQLite, or: sqlite3 fraud.db < queries.sql)
-- Rule 1: High amount
SELECT transaction_id, account_id, amount, transaction_type FROM "TRANSACTION" WHERE amount > 200000 ORDER BY amount DESC LIMIT 10;
-- Rule 2: Rapid transactions (3+ by one account within 2 hours)
SELECT account_id, COUNT(*) AS txn_count, MIN(step) AS first_step, MAX(step) AS last_step
FROM "TRANSACTION" GROUP BY account_id HAVING COUNT(*) >= 3 AND MAX(step) - MIN(step) <= 2;
-- Rule 3: Balance drain (90%+ of the balance moved at once)
SELECT transaction_id, account_id, amount, old_balance FROM "TRANSACTION" WHERE old_balance > 0 AND amount >= 0.9 * old_balance LIMIT 10;
-- Alerts with their transaction details
SELECT a.alert_id, a.risk_score, a.alert_type, t.account_id, t.amount FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id) ORDER BY a.risk_score DESC LIMIT 10;
-- Alert -> investigation trail (the audit trail)
SELECT a.alert_id, a.risk_score, i.investigator, i.outcome, i.remarks FROM INVESTIGATION i JOIN FRAUD_ALERT a USING(alert_id);
-- Accuracy against the dataset labels
SELECT COUNT(*) AS alerts, SUM(t.is_fraud_label) AS real_fraud_caught
FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id);
