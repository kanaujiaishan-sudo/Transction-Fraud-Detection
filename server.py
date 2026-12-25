"""Run:  python server.py --data PS_20174392719_1491204439457_log.csv
Then open http://localhost:8000"""
import argparse, os, json, datetime, sqlite3
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import stream

HERE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(HERE, "fraud.db")

def rows(c, sql, args=()): return [dict(r) for r in c.execute(sql, args).fetchall()]

def stats(c):
    one = lambda s: c.execute(s).fetchone()[0]
    tp = one("SELECT COUNT(*) FROM FRAUD_ALERT a JOIN \"TRANSACTION\" t USING(transaction_id) WHERE t.is_fraud_label=1")
    alerts = one("SELECT COUNT(*) FROM FRAUD_ALERT")
    fraud = one("SELECT COUNT(*) FROM \"TRANSACTION\" WHERE is_fraud_label=1")
    return dict(progress=stream.progress, transactions=one('SELECT COUNT(*) FROM "TRANSACTION"'), alerts=alerts,
        open_alerts=one("SELECT COUNT(*) FROM FRAUD_ALERT WHERE status='Open'"),
        investigations=one("SELECT COUNT(*) FROM INVESTIGATION"),
        amount_flagged=one("SELECT COALESCE(SUM(t.amount),0) FROM FRAUD_ALERT a JOIN \"TRANSACTION\" t USING(transaction_id)"),
        eval=dict(true_alerts=tp, false_alerts=alerts - tp, actual_fraud=fraud, missed=fraud - tp,
                  precision=round(tp / alerts, 3) if alerts else None, recall=round(tp / fraud, 3) if fraud else None),
        by_rule=rows(c, "SELECT alert_type, COUNT(*) n FROM FRAUD_ALERT GROUP BY alert_type ORDER BY n DESC LIMIT 8"))

REPLAY_CONFIG = {}

def reset_db():
    con = sqlite3.connect(DB, timeout=30)
    con.execute("PRAGMA foreign_keys = OFF")
    tables = [r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()]
    for t in tables:
        con.execute(f'DROP TABLE IF EXISTS "{t}"')
    con.commit()
    con.execute("PRAGMA foreign_keys = ON")
    schema_path = os.path.join(HERE, "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        con.executescript(f.read())
    con.commit()
    con.close()

def perform_restart():
    stream.stop_stream()
    reset_db()
    data = REPLAY_CONFIG.get("data")
    limit = REPLAY_CONFIG.get("limit", 10000)
    rate = REPLAY_CONFIG.get("rate", 25)
    stream.start_thread(DB, data, limit, rate)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, obj, code=200, ctype="application/json"):
        body = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query); c = stream.connect(DB)
        try:
            if u.path == "/": self.send(open(os.path.join(HERE, "dashboard.html"), "rb").read(), ctype="text/html; charset=utf-8")
            elif u.path == "/api/stats": self.send(stats(c))
            elif u.path == "/api/restart":
                c.close()
                perform_restart()
                return self.send({"ok": True})
            elif u.path == "/api/alerts":
                st = q.get("status", ["Open"])[0]
                self.send(rows(c, """SELECT a.alert_id,a.risk_score,a.alert_type,a.alert_date,a.status,t.transaction_id,t.account_id,
                    t.amount,t.transaction_type,t.transaction_date FROM FRAUD_ALERT a JOIN "TRANSACTION" t USING(transaction_id)
                    WHERE a.status=? ORDER BY a.alert_id DESC LIMIT 30""", (st,)))
            elif u.path == "/api/transactions":
                self.send(rows(c, """SELECT t.transaction_id,t.account_id,t.amount,t.transaction_type,t.transaction_date,
                    (SELECT MAX(risk_score) FROM FRAUD_ALERT a WHERE a.transaction_id=t.transaction_id) risk
                    FROM "TRANSACTION" t ORDER BY t.transaction_id DESC LIMIT 15"""))
            elif u.path == "/api/report":
                self.send(rows(c, """SELECT i.investigation_id,i.investigator,i.investigation_date,i.outcome,i.remarks,
                    a.alert_id,a.risk_score,a.alert_type,t.account_id,t.amount FROM INVESTIGATION i
                    JOIN FRAUD_ALERT a USING(alert_id) JOIN "TRANSACTION" t USING(transaction_id)
                    ORDER BY i.investigation_id DESC LIMIT 50"""))
            else: self.send({"error": "not found"}, 404)
        finally:
            try: c.close()
            except: pass
    def do_POST(self):
        if self.path == "/api/restart":
            perform_restart()
            return self.send({"ok": True})
        if self.path != "/api/investigate": return self.send({"error": "not found"}, 404)
        d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        if d.get("outcome") not in ("Confirmed Fraud", "False Positive"): return self.send({"error": "bad outcome"}, 400)
        c = stream.connect(DB)
        try:
            if not c.execute("SELECT 1 FROM FRAUD_ALERT WHERE alert_id=?", (d.get("alert_id"),)).fetchone():
                return self.send({"error": "no such alert"}, 404)
            c.execute("INSERT INTO INVESTIGATION(alert_id,investigator,investigation_date,outcome,remarks) VALUES(?,?,?,?,?)",
                      (d["alert_id"], d.get("investigator") or "Analyst", datetime.datetime.now().isoformat(sep=" ", timespec="seconds"),
                       d["outcome"], d.get("remarks", "")))
            c.execute("UPDATE FRAUD_ALERT SET status='Closed' WHERE alert_id=?", (d["alert_id"],)); c.commit()
            self.send({"ok": True})
        finally: c.close()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="PS_20174392719_1491204439457_log.csv", help="path to PaySim CSV")
    ap.add_argument("--limit", type=int, default=50000, help="how many transactions to replay")
    ap.add_argument("--rate", type=float, default=200, help="transactions per second (0 = as fast as possible)")
    ap.add_argument("--port", type=int, default=8000)
    a = ap.parse_args()
    data_path = a.data
    if not os.path.isabs(data_path):
        if not os.path.exists(data_path) and os.path.exists(os.path.join(HERE, data_path)):
            data_path = os.path.join(HERE, data_path)
    REPLAY_CONFIG["data"] = data_path
    REPLAY_CONFIG["limit"] = a.limit
    REPLAY_CONFIG["rate"] = a.rate
    perform_restart()
    print(f"Dashboard: http://localhost:{a.port}   (Ctrl+C to stop)")
    ThreadingHTTPServer(("", a.port), H).serve_forever()
