"""Rule-based fraud detection engine. Each triggered rule adds points to a risk score;
if the score reaches ALERT_THRESHOLD an alert is raised."""
from collections import defaultdict, deque

ALERT_THRESHOLD = 45
HIGH_AMOUNT = 200_000        # example thresholds - tune for your data
RAPID_COUNT, RAPID_WINDOW_STEPS = 3, 2   # 3 transactions within 2 hours (PaySim: 1 step = 1 hour)
DRAIN_RATIO = 0.90
ODD_HOURS = range(1, 5)      # 1 AM - 4 AM
ODD_HOUR_MIN_AMOUNT = 10_000
RISKY_TYPES = {"TRANSFER", "CASH_OUT"}

RULE_POINTS = {
    "High Amount": 40, "Rapid Transactions": 30, "Balance Drain": 30,
    "Odd Hours": 15, "Risky Type": 15, "New Device": 30, "New Location": 25,
}

class RuleEngine:
    def __init__(self):
        self.history = defaultdict(deque)      # account -> recent steps
        self.devices = defaultdict(set)        # account -> devices seen
        self.locations = defaultdict(set)      # account -> locations seen

    def evaluate(self, tx):
        """tx: dict(account, amount, old_balance, type, step, device, location).
        Returns (score, [rule names])."""
        hits = []
        acc, amt, step = tx["account"], tx["amount"], tx["step"]
        if amt > HIGH_AMOUNT: hits.append("High Amount")

        h = self.history[acc]
        while h and step - h[0] > RAPID_WINDOW_STEPS: h.popleft()
        if len(h) + 1 >= RAPID_COUNT: hits.append("Rapid Transactions")
        h.append(step)

        if tx["old_balance"] and tx["old_balance"] > 0 and amt >= DRAIN_RATIO * tx["old_balance"]:
            hits.append("Balance Drain")
        if step % 24 in ODD_HOURS and amt > ODD_HOUR_MIN_AMOUNT: hits.append("Odd Hours")
        if tx["type"] in RISKY_TYPES: hits.append("Risky Type")

        # These two need device/location data. They stay silent when the dataset has none.
        if tx.get("device"):
            if self.devices[acc] and tx["device"] not in self.devices[acc]: hits.append("New Device")
            self.devices[acc].add(tx["device"])
        if tx.get("location"):
            if self.locations[acc] and tx["location"] not in self.locations[acc]: hits.append("New Location")
            self.locations[acc].add(tx["location"])

        return sum(RULE_POINTS[r] for r in hits), hits
