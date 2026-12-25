-- Financial Fraud Detection System: schema (matches the ER diagram)
PRAGMA foreign_keys = ON;

CREATE TABLE CUSTOMER (
  customer_id TEXT PRIMARY KEY, name TEXT, email TEXT, phone TEXT, address TEXT);

CREATE TABLE ACCOUNT (
  account_id TEXT PRIMARY KEY,
  customer_id TEXT NOT NULL REFERENCES CUSTOMER(customer_id),
  account_type TEXT, balance REAL, status TEXT DEFAULT 'Active');

CREATE TABLE MERCHANT (
  merchant_id TEXT PRIMARY KEY, name TEXT, category TEXT, location TEXT);

CREATE TABLE DEVICE (
  device_id TEXT PRIMARY KEY, device_type TEXT, device_info TEXT);

CREATE TABLE LOCATION (
  location_id TEXT PRIMARY KEY, city TEXT, state TEXT, country TEXT);

-- device_id / location_id added to TRANSACTION so the "uses" and "takes place in"
-- relationships in the ER diagram are real foreign keys.
CREATE TABLE "TRANSACTION" (
  transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
  account_id TEXT NOT NULL REFERENCES ACCOUNT(account_id),
  merchant_id TEXT REFERENCES MERCHANT(merchant_id),
  dest_account_id TEXT REFERENCES ACCOUNT(account_id),
  device_id TEXT REFERENCES DEVICE(device_id),
  location_id TEXT REFERENCES LOCATION(location_id),
  amount REAL NOT NULL,
  old_balance REAL, new_balance REAL,
  transaction_date TEXT, transaction_type TEXT,
  status TEXT DEFAULT 'Completed',
  step INTEGER,
  is_fraud_label INTEGER);   -- ground truth from dataset, used ONLY for evaluation

CREATE TABLE FRAUD_ALERT (
  alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
  transaction_id INTEGER NOT NULL REFERENCES "TRANSACTION"(transaction_id),
  risk_score INTEGER, alert_type TEXT, alert_date TEXT, status TEXT DEFAULT 'Open');

CREATE TABLE INVESTIGATION (
  investigation_id INTEGER PRIMARY KEY AUTOINCREMENT,
  alert_id INTEGER NOT NULL REFERENCES FRAUD_ALERT(alert_id),
  investigator TEXT, investigation_date TEXT, outcome TEXT, remarks TEXT);

CREATE INDEX idx_tx_account ON "TRANSACTION"(account_id);
CREATE INDEX idx_alert_status ON FRAUD_ALERT(status);
