"""Generates a realistic PaySim-compatible dataset (PS_20174392719_1491204439457_log.csv)
for the Real-Time Financial Fraud Detection system when the 6M-row Kaggle file is not present.
"""
import csv
import random
import os

def generate_paysim_csv(output_path, num_rows=10000):
    random.seed(42)
    print(f"Generating {num_rows} PaySim-compatible transactions at: {output_path}")

    # Accounts and merchants pool
    accounts = [f"C{1000000 + i}" for i in range(400)]
    merchants = [f"M{2000000 + i}" for i in range(100)]
    devices = [f"DEV_{i:03d}" for i in range(1, 30)]
    locations = [f"LOC_{i:03d}" for i in range(1, 20)]

    balances = {acc: round(random.uniform(5000, 500000), 2) for acc in accounts}
    dest_balances = {acc: round(random.uniform(1000, 200000), 2) for acc in accounts}
    dest_balances.update({m: 0.0 for m in merchants})

    headers = [
        "step", "type", "amount", "nameOrig", "oldbalanceOrg", "newbalanceOrig",
        "nameDest", "oldbalanceDest", "newbalanceDest", "isFraud", "isFlaggedFraud",
        "device_id", "location_id"
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        current_step = 1
        rows_per_step = max(1, num_rows // 72)  # spread across ~72 hours (3 days)

        for i in range(num_rows):
            if i > 0 and i % rows_per_step == 0:
                current_step += 1

            # Decide transaction scenario
            is_fraud = 0
            is_flagged = 0
            orig = random.choice(accounts)
            dev = random.choice(devices)
            loc = random.choice(locations)
            old_bal = balances.get(orig, 10000.0)

            # 3% chance of engineered fraud scenario to test all detection rules
            scenario = random.choices(
                ["normal", "high_amount_fraud", "drain_fraud", "rapid_fraud", "odd_hours_fraud", "legit_high_amount", "stealth_fraud"],
                weights=[84, 4, 4, 3, 2, 2, 1],
                k=1
            )[0]

            if scenario == "high_amount_fraud":
                tx_type = random.choice(["TRANSFER", "CASH_OUT"])
                amount = round(random.uniform(210000, 750000), 2)
                old_bal = max(amount + 5000, old_bal)
                new_bal = round(old_bal - amount, 2)
                dest = random.choice(accounts)
                is_fraud = 1
                is_flagged = 1 if amount > 200000 else 0

            elif scenario == "drain_fraud":
                tx_type = random.choice(["TRANSFER", "CASH_OUT"])
                old_bal = max(50000.0, old_bal)
                amount = round(old_bal * random.uniform(0.92, 1.0), 2)
                new_bal = round(max(0.0, old_bal - amount), 2)
                dest = random.choice(accounts)
                is_fraud = 1

            elif scenario == "rapid_fraud":
                tx_type = "CASH_OUT"
                amount = round(random.uniform(15000, 60000), 2)
                if old_bal < amount:
                    old_bal = amount + 20000
                new_bal = round(old_bal - amount, 2)
                dest = random.choice(accounts)
                is_fraud = 1

            elif scenario == "odd_hours_fraud":
                tx_type = random.choice(["TRANSFER", "CASH_OUT"])
                # Step modulo 24 in range 1-4 (1 AM - 4 AM)
                hour_offset = random.choice([1, 2, 3, 4])
                current_step = ((current_step // 24) * 24) + hour_offset
                amount = round(random.uniform(220000, 450000), 2)
                old_bal = max(amount + 10000, old_bal)
                new_bal = round(old_bal - amount, 2)
                dest = random.choice(accounts)
                is_fraud = 1

            elif scenario == "legit_high_amount":
                # High amount but legitimate transfer -> creates a realistic False Positive to evaluate precision!
                tx_type = "TRANSFER"
                amount = round(random.uniform(220000, 500000), 2)
                old_bal = max(amount + 100000, old_bal)
                new_bal = round(old_bal - amount, 2)
                dest = random.choice(accounts)
                is_fraud = 0

            elif scenario == "stealth_fraud":
                # Real fraud, but low amount below threshold -> creates a realistic False Negative to evaluate recall!
                tx_type = "PAYMENT"
                amount = round(random.uniform(500, 4000), 2)
                new_bal = round(max(0.0, old_bal - amount), 2)
                dest = random.choice(merchants)
                is_fraud = 1

            else:
                # Normal everyday transactions
                tx_type = random.choices(
                    ["PAYMENT", "CASH_OUT", "TRANSFER", "CASH_IN", "DEBIT"],
                    weights=[45, 25, 15, 12, 3],
                    k=1
                )[0]

                if tx_type == "PAYMENT":
                    amount = round(random.uniform(10, 3500), 2)
                    dest = random.choice(merchants)
                    new_bal = round(max(0.0, old_bal - amount), 2)
                elif tx_type == "CASH_IN":
                    amount = round(random.uniform(500, 45000), 2)
                    dest = orig
                    new_bal = round(old_bal + amount, 2)
                elif tx_type == "DEBIT":
                    amount = round(random.uniform(50, 5000), 2)
                    dest = random.choice(accounts)
                    new_bal = round(max(0.0, old_bal - amount), 2)
                else:  # Normal CASH_OUT / TRANSFER
                    amount = round(random.uniform(200, 35000), 2)
                    dest = random.choice(accounts)
                    new_bal = round(max(0.0, old_bal - amount), 2)

            balances[orig] = new_bal
            old_dest_bal = dest_balances.get(dest, 5000.0)
            new_dest_bal = round(old_dest_bal + amount, 2) if not dest.startswith("M") else 0.0
            dest_balances[dest] = new_dest_bal

            writer.writerow([
                current_step,
                tx_type,
                f"{amount:.2f}",
                orig,
                f"{old_bal:.2f}",
                f"{new_bal:.2f}",
                dest,
                f"{old_dest_bal:.2f}",
                f"{new_dest_bal:.2f}",
                is_fraud,
                is_flagged,
                dev,
                loc
            ])

    print(f"Generated {num_rows} transactions successfully: {output_path}")

if __name__ == "__main__":
    out = os.path.join(os.path.dirname(__file__), "PS_20174392719_1491204439457_log.csv")
    generate_paysim_csv(out, num_rows=10000)
