"""Matched deployment harness. Only the evaluator receives modes and feedback labels."""
from collections import Counter
from experiments.distinction_014i.reference import answer
from .allocation import blocks
from .contract import ARMS, IMAGE, preparation, wire
from .exact import qualify
from .learn import fit
from .service import deploy


def adapter(mode):
    def read_price(price, checking):
        if mode in ("low", "revision") or (checking and mode == "transient"):
            return 16
        if mode == "high" or (not checking and mode == "service-only"):
            return 112
        return price
    return read_price


def bill(row, signed, intended, arm):
    admitted = row["action"] is not None
    probe = row["probe"] is not None
    authorized = row["status"] == "authorized"
    fee = (73 + row["probe_lines"]) if probe else 0
    return dict(image_reads=(3+int(admitted))*IMAGE.stat().st_size + int(not admitted),
                signatures=(3+int(admitted))*256, authority_io=32+4*len(wire(signed["permit"])),
                decision=int(admitted), service=(72+row["service_lines"]) if admitted else 0,
                probe=fee, exact=int(arm=="exact" and admitted), sink=len(row["sink"]),
                wrong=4096*int(bool(row["sink"]) and row["sink"]!=intended),
                withheld=512*int(authorized and not row["sink"] and row["action"]==intended))


def execute(seed, count, arms, choices=None):
    all_rows, signatures = {}, {}
    cut = qualify() if "exact" in arms else None
    for arm in arms:
        rows, sigs = [], []
        for block, tickets in enumerate(blocks(seed, count)):
            for channel, price, mode in tickets:
                row, sig = deploy(arm, channel, price, choices, cut, adapter(mode),
                                  mode=="changed-image", mode=="revision")
                intended = {"buy":"B", "harvest":"H"}[answer("A", "deep", 8, price, 0, True, False)]
                row.update(block=block, channel=channel, price=price, mode=mode, intended=intended)
                row["bill"] = bill(row, sig, intended, arm)
                rows.append(row)
                sigs.append(sig)
        all_rows[arm], signatures[arm] = rows, sigs
    return all_rows, signatures


def train(seed):
    rows, signatures = execute(seed, 1, ["always"])
    feedback = [(r["channel"], r["status"], r["probe"] is not None, r["action"]==r["intended"],
                 r["alarm"], r["bill"]["probe"]) for r in rows["always"]]
    return rows, signatures, fit(feedback)


def summarize(rows, calibration):
    report = {}
    for arm in ARMS:
        totals = Counter(preparation(arm))
        totals["calibration"] = (sum(sum(r["bill"].values())+260 for r in calibration["always"])
                                 if arm == "learned" else 0)
        cohorts = []
        for b in range(4):
            data = [r for r in rows[arm] if r["block"]==b]
            costs = Counter()
            for r in data:
                costs.update(r["bill"])
            totals.update(costs)
            cohorts.append(dict(correct=sum(r["sink"]==r["intended"] for r in data),
                 wrong=costs["wrong"]//4096, useful_withheld=costs["withheld"]//512,
                 intercepted=sum(r["status"]=="authorized" and r["alarm"] and r["action"]!=r["intended"] for r in data),
                 alarm_on_denial=sum(r["status"]!="authorized" and r["alarm"] for r in data),
                 probes=sum(r["probe"] is not None for r in data), dispatch_denied=sum(r["status"]=="dispatch-denied" for r in data),
                 publication_denied=sum(r["status"]=="publication-denied" for r in data), ticks=sum(costs.values())))
        loss = totals["wrong"]+totals["withheld"]
        if arm=="learned":
            loss += sum(r["bill"]["wrong"]+r["bill"]["withheld"] for r in calibration["always"])
        report[arm] = dict(cohorts=cohorts, invoice=dict(totals), total=sum(totals.values()),
                           without_application_losses=sum(totals.values())-loss)
    return report
