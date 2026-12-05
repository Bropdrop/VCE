"""Ex ante accounting for fleet-level overhead and controller decisions."""
from vce.contract import encode
from .service import image

HISTORICAL = ("select","pooled","rotate")


def fleet_fee(arm, training):
    base = image(["experiments/distinction_013b/policy.py"])
    return base + (sum(training.values()) if arm in HISTORICAL else 0)


def decision_fee(job, choice):
    return choice["work"] + len(encode(choice)) + len(encode(job))
