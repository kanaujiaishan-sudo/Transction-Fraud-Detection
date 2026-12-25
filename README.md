# Real-Time Financial Fraud Detection and Monitoring System
DBMS project - Ishan Kanaujia (E23CSEU1763, Batch 59)

Stores financial transactions in a relational database (SQLite), replays a real transaction
dataset as a live stream, applies rule-based detection with a risk score, raises alerts, and lets an
analyst investigate them from a web dashboard.

## Dataset (download it yourself - not included)
Use the public **PaySim** dataset: Kaggle -> "Synthetic Financial Datasets For Fraud Detection"
(by Edgar Lopez-Rojas). Unzip to get `PS_20174392719_1491204439457_log.csv` (~6.3 million rows).
Note: PaySim is a simulation built from real mobile-money transaction logs, so say "simulated from real
logs" in your viva, not "real bank data". It has no device or location columns.

## Run (Python 3.8+, no packages to install)
    python server.py --data PS_20174392719_1491204439457_log.csv --limit 50000 --rate 200
Open http://localhost:8000. Options: `--limit` rows to replay, `--rate` transactions/second
(0 = as fast as possible), `--port`. Each start recreates `fraud.db`.

## Files
| File | Purpose |
|---|---|
| schema.sql | 8 tables from the ER diagram (+ device_id, location_id in TRANSACTION) |
| rules.py | Detection rules, points and alert threshold - edit thresholds here |
| stream.py | Reads dataset row by row: store -> evaluate -> alert (the "real-time" part) |
| server.py | Web server + JSON API (stats, alerts, transactions, investigate, report) |
| dashboard.html | Live dashboard |
| queries.sql | SQL demo queries for the presentation |

## Rules (risk score, alert at 45 or more)
High Amount (>200,000) 40 | Rapid Transactions (3 in 2 hours) 30 | Balance Drain (90%+ of balance) 30 |
Odd Hours (1-4 AM, >10,000) 15 | Risky Type (TRANSFER / CASH_OUT) 15 |
New Device 30 and New Location 25 (work only if the data has device_id / location_id; silent on PaySim).
"Risky merchant" and "Repeated failures" are not implemented because PaySim has no merchant category
or failure status.

## Evaluation
Each transaction keeps the dataset's `isFraud` label in `is_fraud_label`. The rules never use it; the
dashboard uses it only to show precision and recall. Expect many false alerts: simple rules are crude.

## Mapping to the PPT
Process 1.0 = stream.py inserts | 2.0 = rules.py | 3.0 = FRAUD_ALERT inserts | 4.0 = Investigate buttons + report.
