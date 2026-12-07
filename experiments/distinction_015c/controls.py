"""Constructed mechanism checks. These are excluded from public-data outcomes."""
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from experiments.distinction_015a.common import hashof, need, read, write
from experiments.distinction_015a.metrics import metric
from experiments.distinction_015b.policy import purchase_service
from experiments.distinction_015b.scoring import BM25, Invoice
from .controller import acquire, approve, assess_fit, gate
from .deployment import build, dispatch
from .uncertainty import describe


def run():
    bill = Invoice()
    ids = [str(i) for i in range(120)]
    other = [ids[-1], *ids[1:-1], ids[0]]
    ranks = [{"query": x} for x in (ids, other, ids, other)]
    public = dict(queries={"query": "amber"}, docs={i: ["", i] for i in ids},
                  anchor={"query": [ids[0], 1]}, offers={"query": [ids[-1]]})
    # Under grade 0 the incumbent wins; a grade 2 reverses the choice.
    def test_price(price):
        b = Invoice()
        buy, receipts = purchase_service(public, {"query": {ids[-1]: 2}}, b)
        _, log, stop = acquire("governed", public, buy, ranks, b, price=price)
        return log, stop, len(receipts)
    accepted, _, n = test_price(34816)
    value = accepted[0]["valuations"][0]["value_ticks_times_three"]
    need(n == 1 and value > 3 * 34816, "positive-value offer")
    refused, _, n = test_price((value+2)//3)
    need(n == 0 and refused[0]["buy"] is None, "overpriced offer")
    q = {"query": {ids[104]: 1}}
    challenger = list(ids)
    challenger[49], challenger[104] = challenger[104], challenger[49]
    old, new = (assess_fit({"query": order}, q, BM25, bill)["quality"] for order in (ids, challenger))
    need(gate(new, old, True) == "recall" and gate(new, old, False) is None, "recall-only escalation")
    proposal = dict(trigger="recall", expr=[["tfidf", 1]])
    panel = dict(queries={"approval": "no terms in corpus"}, labels={"approval": {"0": 1}})
    release = approve("governed", proposal, hashof(proposal), public["docs"], panel, "control", bill)
    need(release["reason"] == "approval failed" and release["expr"] == BM25, "separate approval required")
    rejected = []
    def reject(name, fn):
        try:
            fn()
        except ValueError:
            rejected.append(name)
        else:
            raise AssertionError(name)
    reject("changed fit pin", lambda: approve("governed", proposal, "bad", public["docs"], panel, "ctrl", bill))
    p = dict(public, offers={"query": ids[1:6]})
    shop, _ = purchase_service(p, {}, bill)
    for i in ids[1:5]:
        need(shop("query", i) is None, "unassessed reply")
    reject("fifth request", lambda: shop("query", ids[5]))
    reject("repeated order", lambda: shop("query", ids[1]))
    reject("out-of-scope purchase", lambda: shop("reserved", ids[3]))
    tested = 0
    unknown = [1, 7, 62, 111]
    labels = {d: int(i in (0, 21, 117)) for i, d in enumerate(ids) if i not in unknown}
    bounds = describe(ids, len(ids), labels, bill)["coverage"]
    possible = []
    for missing in product(range(3), repeat=len(unknown)):
        full = {**labels, **{ids[i]: v for i, v in zip(unknown, missing)}}
        m = metric(ids, full)
        lo, hi = bounds["ndcg10_bounds"]
        need(lo-1e-12 <= m["ndcg10"] <= hi+1e-12, "graded completion outside bounds")
        possible.append(m)
        tested += 1
    for k in (10, 100):
        values = [m[f"recall{k}"] for m in possible]
        need(bounds[str(k)]["recall_bounds"] == [min(values), max(values)], "recall extrema")
    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        docs = public["docs"]
        for target in ("candidate", "baseline"):
            expr = [["tfidf", 1]]
            manifest = build(base, docs, expr, "fixture", bill)
            path = base / (target + ".index")
            write(path, dict(read(path), scope="foreign"))
            action = lambda: dispatch(base, manifest, hashof(manifest), docs, {"q": "99"}, expr, "fixture", bill)
            if target == "candidate":
                res = action()
                need(res["actual"] == BM25 and "fallback" in res["status"], "candidate fault did not fall back")
            else:
                reject("corrupt baseline blocks service", action)
    return dict(recall_only="admitted then separately refused", accepted_value_numerator=value,
                price_denominator=3, completions_checked=tested, invalid_candidate="served verified BM25",
                rejected=rejected)
