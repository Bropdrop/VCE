"""Fit only from completed service receipts and purchased correctness feedback."""
def fit(receipts):
    savings = {"local": 0, "relay": 0}
    for channel, status, performed, correct, alarm, fee in receipts:
        savings[channel] -= fee
        if status == "authorized" and performed and alarm:
            savings[channel] += -512 if correct else 4096
    return {"net_calibration_value": savings, "buy": {k: v > 0 for k, v in savings.items()}}
