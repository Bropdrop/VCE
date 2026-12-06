"""Paired publication outcomes and the predeclared cold-worker cost sensitivity."""
from collections import Counter
from .contract import IMAGE


def score(rows, training, report):
    result = {}
    size = IMAGE.stat().st_size
    for arm, items in rows.items():
        transitions = Counter()
        modes = {}
        n_calls = 0
        for r, base in zip(items, rows["gate"], strict=True):
            mode = modes.setdefault(r["mode"], Counter())
            original = base["sink"]
            released = r["sink"]
            valid = r["status"]=="authorized"
            correct = r["intended"]
            label = ("prevented_wrong" if valid and original!=correct and not released else
                     "withheld_correct" if valid and original==correct and not released else
                     "published_wrong" if released and released!=correct else
                     "published_correct" if released else r["status"])
            transitions[label] += 1
            mode[label] += 1
            n_calls += int(r["action"] is not None) + int(r["probe"] is not None)
        if arm == "learned":
            n_calls += sum((r["action"] is not None)+(r["probe"] is not None) for r in training["always"])
        result[arm] = dict(paired=dict(transitions), by_fixture=modes, child_digest_reads=n_calls,
                           cold_ticks=report[arm]["total"]+size*n_calls)
    return result
