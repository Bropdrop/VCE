"""Independent ranking and decision replay from raw text and authorized assessor records."""
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import product
from math import log2

from experiments.distinction_015a import reference
from experiments.distinction_015a.audit import quality
from .contract import PRICE, hashof, menu, need, pack


def checked_mask(ds, packet, public):
    keys = sorted(packet["queries"], key=lambda q: (hashof(["015E-offer", ds, q]), q))
    offers = []
    for q in keys:
        row = packet["labels"][q]
        if row and len(offers) < 4:
            offers.append([q, min(row, key=lambda d: (hashof(["015E-offer", ds, q, d]), d))])
    visible = {q: {d: g for d, g in row.items() if [q, d] not in offers} for q, row in packet["labels"].items()}
    need(public == dict(corpus=ds, docs=packet["docs"], queries=packet["queries"], labels=visible,
                        offers=sorted(offers)), "panel or mask binding")


def rerank(public, exprs, bill):
    atoms = sorted({a for expr in exprs for a, _ in expr})
    rows = {}
    for d, (title, body) in public["docs"].items():
        head = reference.split(title, 48)
        tokens = head + reference.split(body, 256)
        fields = {reference.FIELD[a] for a in atoms}
        features = {f: dict(reference.vector(f, tokens, head)) for f in fields}
        rows[d] = dict(features=features)
        bill["independent_feature_occurrences"] += sum(abs(v) for f in features.values() for v in f.values())
    reader = reference.Reader({"rows": rows}, atoms)
    bill["independent_index_build_retire_bytes"] += 2 * len(pack(rows))
    prefixes = [{} for _ in exprs]
    for q, text in sorted(public["queries"].items()):
        channels = reader.channels(q, text)
        bill["independent_channel_scores"] += sum(map(len, channels.values()))
        for i, expr in enumerate(exprs):
            ids, _ = reference.order(channels, expr)
            prefixes[i][q] = ids[:10]
            bill["retrieval_queries"] += 1
            bill["independent_fusion_terms"] += len(ids)*len(expr)
    return prefixes


def reference_plan(public, prefixes, bill, consider=True):
    # Enumerate the finite joint support. Aggregate identical conditionals with exact rational means.
    offers = list(map(tuple, public["offers"]))
    if not public["queries"]:
        return 0, [], [0] * len(prefixes)
    n = len(public["queries"])
    with localcontext() as ctx:
        ctx.prec = 48
        discounts = [round(Decimal(1000000)*Decimal(2).ln()/Decimal(k+1).ln()) for k in range(1, 11)]
    by_model = []
    for i, orders in enumerate(prefixes):
        certain = -40000*n*bool(i)
        weights = [0] * len(offers)
        for q, ids in orders.items():
            for d, weight in zip(ids, discounts):
                if (q, d) in offers:
                    weights[offers.index((q, d))] = weight
                elif d in public["labels"][q]:
                    certain += 4 * weight * (2**public["labels"][q][d]-1)
                bill["certificate_discount_visits"] += 1
        by_model.append((certain, weights))
    count = 3**len(offers)
    sums = [0] * len(prefixes)
    conditional = [[[0]*len(prefixes) for _ in range(3)] for _ in offers]
    for world in product((0, 1, 2), repeat=len(offers)):
        for i, (fixed, weights) in enumerate(by_model):
            val = fixed + sum(w * (4*(2**g-1)) for w, g in zip(weights, world))
            sums[i] += val
            if consider:
                for j, grade in enumerate(world):
                    conditional[j][grade][i] += val
            bill["certificate_world_terms"] += 1 + len(world)*(2 if consider else 1)
    winner = sums.index(max(sums))
    values = []
    if consider:
        for pair, table in zip(public["offers"], conditional):
            difference = Fraction(sum(max(row) for row in table) - max(sums), n*count)
            numerator = difference * (9*n)
            need(numerator.denominator == 1, "nonintegral certificate")
            values.append(dict(pair=pair, actions=[r.index(max(r)) for r in table],
                               value_numerator=int(numerator), value_denominator=9*n))
    return winner, values, [int(Fraction(3*s, count)) for s in sums]


def check_selection(ds, arm, packet, public, record, bill):
    checked_mask(ds, packet, public)
    exprs = menu(arm)
    need(record["menu"] == exprs and hashof(public) == record["scope"], "wrong release context")
    ranks = rerank(public, exprs, bill)
    need(ranks == record["prefixes"], "incorrect fit ranking")
    start, values, numerators = reference_plan(public, ranks, bill, arm != "no-buy")
    need(record["values"] == values and record["before_numerators"] == numerators and
         record["before_denominator"] == 3*max(1, len(packet["queries"])) and record["no_buy_action"] == start,
         "conditional values or pre-purchase decision")
    best = min(values, key=lambda r: (-Fraction(r["value_numerator"], r["value_denominator"]), r["pair"]),
               default=None)
    expected, selected = [], start
    chosen_offer = None
    if best and (arm == "eager" or Fraction(best["value_numerator"], best["value_denominator"]) > PRICE):
        chosen_offer = best["pair"]
        q, d = chosen_offer
        grade = packet["labels"][q][d]
        expected.append(dict(scope=hashof(public), pair=chosen_offer, grade=grade))
        selected = best["actions"][grade]
    need(record["queried"] == chosen_offer and record["receipts"] == expected, "unbound or excess purchase")
    need(record["chosen"] == selected and record["definition"] == exprs[selected], "unauthorized deployment")
    bill["certificate_input_and_comparison_bytes"] += len(pack(packet)) + len(pack(record))


def score_check(ids, labels, recorded):
    scores = quality(ids, labels)
    scores["dcg10"] = sum((2**labels[d]-1)/log2(k+2) for k, d in enumerate(ids[:10]) if d in labels)
    need(scores.keys() == recorded.keys() and all(abs(scores[k]-recorded[k]) < 1e-12 for k in scores),
         "held-out metric disagrees")
