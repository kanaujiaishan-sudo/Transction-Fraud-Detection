"""Runs and verifies the presentation queries in queries.sql against the live fraud.db."""
import sqlite3

con = sqlite3.connect("fraud.db")
con.row_factory = sqlite3.Row

print("=" * 60)
print("1. RULE 1: HIGH AMOUNT (> 200,000)")
print("=" * 60)
q1 = 'SELECT transaction_id, account_id, amount, transaction_type FROM "TRANSACTION" WHERE amount > 200000 ORDER BY amount DESC LIMIT 5;'
for r in con.execute(q1).fetchall():
    print(f"  Txn #{r['transaction_id']}: Account {r['account_id']} | Type: {r['transaction_type']} | Amount: ${r['amount']:,.2f}")

print("\n" + "=" * 60)
print("2. RULE 2: RAPID TRANSACTIONS (3+ by one account in 2 hours)")
print("=" * 60)
q2 = 'SELECT account_id, COUNT(*) AS txn_count, MIN(step) AS first_step, MAX(step) AS last_step FROM "TRANSACTION" GROUP BY account_id HAVING COUNT(*) >= 3 AND MAX(step) - MIN(step) <= 2 LIMIT 5;'
rows2 = con.execute(q2).fetchall()
if rows2:
    for r in rows2:
        print(f"  Account {r['account_id']}: {r['txn_count']} transactions between steps {r['first_step']} and {r['last_step']}")
else:
    print("  (None in current sample window)")

print("\n" + "=" * 60)
print("3. RULE 3: BALANCE DRAIN (>= 90% of balance moved)")
print("=" * 60)
q3 = 'SELECT transaction_id, account_id, amount, old_balance FROM "TRANSACTION" WHERE old_balance > 0 AND amount >= 0.9 * old_balance LIMIT 5;'
for r in con.execute(q3).fetchall():
    drain_pct = (r['amount'] / r['old_balance']) * 100
    print(f"  Txn #{r['transaction_id']}: Account {r['account_id']} | Old Bal: ${r['old_balance']:,.2f} | Drain: ${r['amount']:,.2f} ({drain_pct:.1f}%)")

print("\n" + "=" * 60)
print("4. FRAUD ALERTS WITH TRANSACTION DETAILS")
print("=" * 60)
q4 = 'SELECT a.alert_id, a.risk_score, a.alert_type, t.account_id, t.amount FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id) ORDER BY a.risk_score DESC LIMIT 5;'
for r in con.execute(q4).fetchall():
    print(f"  Alert #{r['alert_id']} (Score: {r['risk_score']}): Account {r['account_id']} | Amount: ${r['amount']:,.2f} | Rules: {r['alert_type']}")

print("\n" + "=" * 60)
print("5. INVESTIGATION AUDIT TRAIL")
print("=" * 60)
q5 = 'SELECT a.alert_id, a.risk_score, i.investigator, i.outcome, i.remarks FROM INVESTIGATION i JOIN FRAUD_ALERT a USING(alert_id);'
for r in con.execute(q5).fetchall():
    print(f"  Alert #{r['alert_id']} (Score: {r['risk_score']}): Investigator: {r['investigator']} | Outcome: {r['outcome']} | Remarks: {r['remarks']}")

print("\n" + "=" * 60)
print("6. ACCURACY AGAINST DATASET GROUND TRUTH LABELS")
print("=" * 60)
q6 = 'SELECT COUNT(*) AS alerts, SUM(t.is_fraud_label) AS real_fraud_caught FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id);'
r = con.execute(q6).fetchone()
print(f"  Total Alerts Raised: {r['alerts']} | Real Fraud Cases Caught: {r['real_fraud_caught']}")

con.close()
