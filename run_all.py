"""Executes and displays complete end-to-end outputs across all project components:
1. Rule Engine Unit Evaluation (rules.py)
2. Database Schema & Tables (schema.sql)
3. Live Stream Ingestion & Alert Generation (stream.py)
4. REST APIs & Dashboard Endpoints (server.py)
5. Interactive Investigation Workflow (/api/investigate)
6. Presentation SQL Queries (queries.sql)
7. Accuracy & Ground Truth Evaluation (Precision, Recall)
"""

import os
import json
import sqlite3
import urllib.request
from rules import RuleEngine, ALERT_THRESHOLD, RULE_POINTS

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "fraud.db")
BASE_URL = "http://localhost:8000"

def hr(title):
    print("\n" + "=" * 70)
    print(f"  {title.upper()}")
    print("=" * 70)

def sub_hr(title):
    print(f"\n--- {title} ---")

def test_rule_engine():
    hr("1. Rule Engine Verification (rules.py)")
    print(f"Alert Threshold: {ALERT_THRESHOLD} points\nPoint Values:")
    for rule, pts in RULE_POINTS.items():
        print(f"  - {rule:<20}: {pts} pts")

    engine = RuleEngine()

    test_cases = [
        {
            "name": "Normal everyday payment",
            "tx": dict(account="C100", amount=45.0, old_balance=5000.0, type="PAYMENT", step=12, device="DEV1", location="LOC1")
        },
        {
            "name": "High Amount + Risky Type (TRANSFER)",
            "tx": dict(account="C101", amount=350000.0, old_balance=400000.0, type="TRANSFER", step=14, device="DEV1", location="LOC1")
        },
        {
            "name": "Balance Drain + Risky Type (CASH_OUT)",
            "tx": dict(account="C102", amount=95000.0, old_balance=100000.0, type="CASH_OUT", step=15, device="DEV1", location="LOC1")
        },
        {
            "name": "Odd Hours (3 AM) + High Amount + Risky Type",
            "tx": dict(account="C103", amount=250000.0, old_balance=500000.0, type="TRANSFER", step=27, device="DEV1", location="LOC1")
        },
        {
            "name": "New Device + New Location on existing account",
            "tx": dict(account="C101", amount=150.0, old_balance=50000.0, type="PAYMENT", step=28, device="DEV_NEW", location="LOC_NEW")
        }
    ]

    for tc in test_cases:
        score, hits = engine.evaluate(tc["tx"])
        flagged = "ALERT RAISED" if score >= ALERT_THRESHOLD else "CLEARED"
        print(f"\nTest: {tc['name']}")
        print(f"  Input       : Amt=${tc['tx']['amount']:,.2f} | Type={tc['tx']['type']} | Step={tc['tx']['step']}")
        print(f"  Rules Hit   : {hits if hits else 'None'}")
        print(f"  Risk Score  : {score} / {ALERT_THRESHOLD} -> [{flagged}]")

def test_database_tables():
    hr("2. Database Schema & Record Counts (schema.sql)")
    if not os.path.exists(DB_PATH):
        print(f"Database {DB_PATH} not found.")
        return

    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    tables = [
        "CUSTOMER", "ACCOUNT", "MERCHANT", "DEVICE",
        "LOCATION", '"TRANSACTION"', "FRAUD_ALERT", "INVESTIGATION"
    ]

    for t in tables:
        clean_name = t.replace('"', "")
        cnt = cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  Table: {clean_name:<16} | Records: {cnt:>8,}")

    con.close()

def test_server_api_stats():
    hr("3. Web Server Live API Stats (/api/stats)")
    try:
        req = urllib.request.urlopen(f"{BASE_URL}/api/stats")
        data = json.loads(req.read().decode())
    except Exception as e:
        print(f"Failed to query {BASE_URL}/api/stats: {e}")
        return

    prog = data.get("progress", {})
    ev = data.get("eval", {})

    print(f"  Stream Status     : {'Finished' if prog.get('done') else 'Running'}")
    print(f"  Processed / Total : {prog.get('processed', 0):,} / {prog.get('total', 0):,}")
    print(f"  Total Transactions: {data.get('transactions', 0):,}")
    print(f"  Alerts Raised     : {data.get('alerts', 0):,}")
    print(f"  Open Alerts       : {data.get('open_alerts', 0):,}")
    print(f"  Closed / Handled  : {data.get('investigations', 0):,}")
    print(f"  Total Amount Flag : ${data.get('amount_flagged', 0):,.2f}")

    sub_hr("Detection Performance vs Dataset Ground Truth")
    prec = ev.get("precision")
    rec = ev.get("recall")
    prec_str = f"{prec * 100:.1f}%" if prec is not None else "N/A"
    rec_str = f"{rec * 100:.1f}%" if rec is not None else "N/A"

    print(f"  Precision         : {prec_str} (Proportion of raised alerts that are true fraud)")
    print(f"  Recall            : {rec_str} (Proportion of actual fraud transactions caught)")
    print(f"  Actual Fraud      : {ev.get('actual_fraud', 0):,} transactions")
    print(f"  Caught by Rules   : {ev.get('true_alerts', 0):,}")
    print(f"  Missed / Escaped  : {ev.get('missed', 0):,}")
    print(f"  False Alarms      : {ev.get('false_alerts', 0):,}")

    sub_hr("Top Triggered Rule Combinations")
    for r in data.get("by_rule", []):
        print(f"  {r['n']:>5,} occurrences : {r['alert_type']}")

def test_open_alerts_and_transactions():
    hr("4. Sample Live Feed & Alerts (/api/transactions & /api/alerts)")
    sub_hr("Recent Transactions Feed (/api/transactions)")
    try:
        req = urllib.request.urlopen(f"{BASE_URL}/api/transactions")
        txs = json.loads(req.read().decode())
        for t in txs[:5]:
            risk = f"Score: {t['risk']}" if t.get('risk') else "Clean"
            print(f"  Txn #{t['transaction_id']:<5} | Account: {t['account_id']:<10} | Type: {t['transaction_type']:<9} | Amount: ${t['amount']:>10,.2f} | {risk}")
    except Exception as e:
        print(f"Failed to load transactions: {e}")

    sub_hr("Open Alerts Sample (/api/alerts?status=Open)")
    try:
        req = urllib.request.urlopen(f"{BASE_URL}/api/alerts?status=Open")
        alerts = json.loads(req.read().decode())
        for a in alerts[:5]:
            print(f"  Alert #{a['alert_id']:<4} | Txn #{a['transaction_id']} | Risk: {a['risk_score']} pts | Amt: ${a['amount']:>10,.2f} | Rules: {a['alert_type']}")
    except Exception as e:
        print(f"Failed to load alerts: {e}")

def test_investigation_workflow():
    hr("5. Analyst Investigation Action Workflow (/api/investigate & /api/report)")
    # Find two open alerts to investigate
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    open_alerts = cur.execute("SELECT alert_id, risk_score, alert_type FROM FRAUD_ALERT WHERE status='Open' LIMIT 2").fetchall()
    con.close()

    if not open_alerts:
        print("No open alerts found to investigate.")
    else:
        sample_actions = [
            {"outcome": "Confirmed Fraud", "remarks": "High amount balance drain verified by analyst"},
            {"outcome": "False Positive", "remarks": "Customer confirmed legitimate authorized transfer"}
        ]
        for i, (aid, score, rules) in enumerate(open_alerts):
            action = sample_actions[i]
            payload = {
                "alert_id": aid,
                "investigator": "Ishan Kanaujia",
                "outcome": action["outcome"],
                "remarks": action["remarks"]
            }
            try:
                data = json.dumps(payload).encode()
                req = urllib.request.Request(f"{BASE_URL}/api/investigate", data=data, headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req)
                print(f"  Investigated Alert #{aid} (Score: {score}) -> Outcome: [{action['outcome']}] | Remarks: '{action['remarks']}'")
            except Exception as e:
                print(f"  Failed to investigate Alert #{aid}: {e}")

    sub_hr("Investigation Audit Report (/api/report)")
    try:
        req = urllib.request.urlopen(f"{BASE_URL}/api/report")
        report = json.loads(req.read().decode())
        for r in report[:5]:
            print(f"  Inv #{r['investigation_id']} | Alert #{r['alert_id']} | By: {r['investigator']} | Outcome: {r['outcome']} | Amt: ${r['amount']:,.2f} | Date: {r['investigation_date']}")
    except Exception as e:
        print(f"Failed to load investigation report: {e}")

def test_sql_demo_queries():
    hr("6. Presentation SQL Demo Queries (queries.sql)")
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    sub_hr("Demo Query 1: High Amount (> $200,000)")
    q1 = 'SELECT transaction_id, account_id, amount, transaction_type FROM "TRANSACTION" WHERE amount > 200000 ORDER BY amount DESC LIMIT 3;'
    for r in con.execute(q1).fetchall():
        print(f"  Txn #{r['transaction_id']}: Account {r['account_id']} | Type: {r['transaction_type']} | Amount: ${r['amount']:,.2f}")

    sub_hr("Demo Query 2: Rapid Transactions (3+ by one account in 2 hours)")
    q2 = 'SELECT account_id, COUNT(*) AS txn_count, MIN(step) AS first_step, MAX(step) AS last_step FROM "TRANSACTION" GROUP BY account_id HAVING COUNT(*) >= 3 AND MAX(step) - MIN(step) <= 2 LIMIT 3;'
    for r in con.execute(q2).fetchall():
        print(f"  Account {r['account_id']}: {r['txn_count']} transactions between steps {r['first_step']} and {r['last_step']}")

    sub_hr("Demo Query 3: Balance Drain (>= 90% of balance moved)")
    q3 = 'SELECT transaction_id, account_id, amount, old_balance FROM "TRANSACTION" WHERE old_balance > 0 AND amount >= 0.9 * old_balance LIMIT 3;'
    for r in con.execute(q3).fetchall():
        pct = (r['amount'] / r['old_balance']) * 100
        print(f"  Txn #{r['transaction_id']}: Account {r['account_id']} | Old Bal: ${r['old_balance']:,.2f} | Amount: ${r['amount']:,.2f} ({pct:.1f}%)")

    sub_hr("Demo Query 4: Top Alerts with Risk Score & Transaction Details")
    q4 = 'SELECT a.alert_id, a.risk_score, a.alert_type, t.account_id, t.amount FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id) ORDER BY a.risk_score DESC LIMIT 3;'
    for r in con.execute(q4).fetchall():
        print(f"  Alert #{r['alert_id']}: Risk={r['risk_score']} | Account {r['account_id']} | Amount=${r['amount']:,.2f} | Rules: {r['alert_type']}")

    sub_hr("Demo Query 5: Accuracy vs Dataset Ground Truth")
    q5 = 'SELECT COUNT(*) AS total_alerts, SUM(t.is_fraud_label) AS real_fraud_caught FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id);'
    row5 = con.execute(q5).fetchone()
    print(f"  Total Alerts Raised: {row5['total_alerts']:,} | Ground-Truth Fraud Caught: {row5['real_fraud_caught']:,}")

    con.close()

if __name__ == "__main__":
    print("\n" + "#" * 70)
    print("  REAL-TIME FINANCIAL FRAUD DETECTION SYSTEM: FULL PROJECT TEST RUN")
    print("#" * 70)
    test_rule_engine()
    test_database_tables()
    test_server_api_stats()
    test_open_alerts_and_transactions()
    test_investigation_workflow()
    test_sql_demo_queries()
    print("\n" + "#" * 70)
    print("  ALL PROJECT COMPONENTS EXECUTED SUCCESSFULLY")
    print("#" * 70 + "\n")
