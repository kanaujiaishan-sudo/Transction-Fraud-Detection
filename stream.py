"""Replays a real transaction dataset (PaySim format) row by row, like a live feed:
store -> apply rules -> raise alert."""
import csv, time, sqlite3, datetime, threading
from rules import RuleEngine, ALERT_THRESHOLD

BASE = datetime.datetime(2026, 1, 1)
progress = {"processed": 0, "alerts": 0, "total": 0, "running": False, "done": False}

def connect(path):
    c = sqlite3.connect(path, timeout=30); c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA journal_mode=WAL"); c.row_factory = sqlite3.Row
    return c

def ensure_account(c, acc, balance):
    c.execute("INSERT OR IGNORE INTO CUSTOMER(customer_id,name) VALUES(?,?)", (acc, acc))
    c.execute("INSERT OR IGNORE INTO ACCOUNT(account_id,customer_id,account_type,balance) VALUES(?,?,?,?)",
              (acc, acc, "Savings", balance))

def run(db, csv_path, limit, rate, stop=None):
    c = connect(db); engine = RuleEngine()
    progress.update(processed=0, alerts=0, total=limit, running=True, done=False)
    delay = 1.0 / rate if rate else 0
    with open(csv_path, newline="") as f:
        for i, row in enumerate(csv.DictReader(f)):
            if i >= limit or (stop and stop.is_set()): break
            amt, old, new = float(row["amount"]), float(row["oldbalanceOrg"]), float(row["newbalanceOrig"])
            acc, dest, step = row["nameOrig"], row["nameDest"], int(row["step"])
            dev, loc = row.get("device_id") or None, row.get("location_id") or None
            ensure_account(c, acc, old)
            merchant = dest_acc = None
            if dest.startswith("M"):
                merchant = dest
                c.execute("INSERT OR IGNORE INTO MERCHANT(merchant_id,name,category) VALUES(?,?,?)", (dest, dest, "Merchant"))
            else:
                dest_acc = dest; ensure_account(c, dest, float(row["oldbalanceDest"]))
            if dev: c.execute("INSERT OR IGNORE INTO DEVICE(device_id) VALUES(?)", (dev,))
            if loc: c.execute("INSERT OR IGNORE INTO LOCATION(location_id,city) VALUES(?,?)", (loc, loc))
            when = (BASE + datetime.timedelta(hours=step)).isoformat(sep=" ")
            cur = c.execute("""INSERT INTO "TRANSACTION"(account_id,merchant_id,dest_account_id,device_id,location_id,
                amount,old_balance,new_balance,transaction_date,transaction_type,step,is_fraud_label)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (acc, merchant, dest_acc, dev, loc, amt, old, new, when, row["type"], step, int(row.get("isFraud") or 0)))
            c.execute("UPDATE ACCOUNT SET balance=? WHERE account_id=?", (new, acc))
            score, hits = engine.evaluate(dict(account=acc, amount=amt, old_balance=old, type=row["type"],
                                               step=step, device=dev, location=loc))
            if score >= ALERT_THRESHOLD:
                c.execute("INSERT INTO FRAUD_ALERT(transaction_id,risk_score,alert_type,alert_date,status) VALUES(?,?,?,?,'Open')",
                          (cur.lastrowid, score, ", ".join(hits), datetime.datetime.now().isoformat(sep=" ", timespec="seconds")))
                progress["alerts"] += 1
            progress["processed"] = i + 1
            if (i + 1) % 25 == 0:
                c.commit()
                if delay:
                    wait_end = time.time() + (delay * 25)
                    while time.time() < wait_end:
                        if stop and stop.is_set():
                            break
                        time.sleep(min(0.05, max(0.0, wait_end - time.time())))
    c.commit(); c.close()
    progress.update(running=False, done=True)

_current_stop = None
_current_thread = None

def stop_stream():
    global _current_stop, _current_thread
    if _current_stop:
        _current_stop.set()
    if _current_thread and _current_thread.is_alive():
        _current_thread.join(timeout=2.0)

def start_thread(db, csv_path, limit, rate):
    global _current_stop, _current_thread
    stop_stream()
    _current_stop = threading.Event()
    _current_thread = threading.Thread(target=run, args=(db, csv_path, limit, rate, _current_stop), daemon=True)
    _current_thread.start()
    return _current_thread
