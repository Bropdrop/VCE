"""One-step sample information from public ranks and observed grades only."""
from itertools import product

from experiments.distinction_015b.scoring import Scores
from .contract import DISCOUNT, HURDLE, PRICE, hashof, menu, pack


def payoffs(public, prefixes, exhaustive, bill, consider=True):
    """Integer numerators over 3*n. Subtracting the same baseline preserves decisions."""
    offers = public["offers"]
    n = len(public["queries"])
    before, replies = [], [[] for _ in offers]
    if not n:
        return [0] * len(prefixes), []
    for index, ranks in enumerate(prefixes):
        features = {(q, d): weight for q, top in ranks.items() for d, weight in zip(top, DISCOUNT)}
        bill["rank_discount_entries"] += len(features)
        visible = 0
        for q, row in public["labels"].items():
            for d, g in row.items():
                visible += features.get((q, d), 0) * ((1 << g) - 1)
                bill["visible_grade_terms"] += 1
        coeff = [features.get(tuple(pair), 0) for pair in offers]
        fixed = 4 * visible - n * HURDLE * int(index != 0)
        if exhaustive:
            total = 0
            groups = [[0, 0, 0] for _ in offers]
            for world in product(range(3), repeat=len(offers)):
                score = fixed + 4 * sum(w * ((1 << g) - 1) for w, g in zip(coeff, world))
                total += score
                for j, g in enumerate(world):
                    groups[j][g] += score
                bill["world_and_conditional_terms"] += 1 + 2 * len(world)
            before.append(3 * total // 3**len(offers))
            for j, group in enumerate(groups):
                replies[j].append([3 * v // 3**(len(offers)-1) for v in group])
        else:
            expected = 3 * fixed + 16 * sum(coeff)
            before.append(expected)
            if consider:
                for j, w in enumerate(coeff):
                    replies[j].append([expected + 4*w*(3*((1 << g)-1)-4) for g in range(3)])
            bill["linear_terms"] += len(coeff) * (4 if consider else 1) + 1
    return before, replies


def decide(arm, public, prefixes, buy, bill, price=PRICE):
    offers = public["offers"]
    n = max(1, len(public["queries"]))
    before, replies = payoffs(public, prefixes, arm in ("direct", "wide-direct"), bill, arm != "no-buy")
    def winner(values):
        bill["choice_entries"] += len(values)
        return max(range(len(values)), key=values.__getitem__)
    start = winner(before)
    entries = []
    if arm != "no-buy":
        for offer, models in zip(offers, replies):
            values = list(zip(*models))
            choices = [winner(row) for row in values]
            numerator = sum(row[i] for row, i in zip(values, choices)) - 3 * before[start]
            entries.append(dict(pair=offer, actions=choices, value_numerator=numerator,
                                value_denominator=9*n))
    best = min(entries, key=lambda e: (-e["value_numerator"], e["pair"]), default=None)
    bill["value_comparisons"] += len(entries)
    purchase = best and (arm == "eager" or best["value_numerator"] > price*best["value_denominator"])
    chosen = start
    if purchase:
        grade = buy(best["pair"])
        chosen = best["actions"][grade]
    return dict(no_buy_action=start, chosen=chosen, values=entries, queried=best["pair"] if purchase else None,
                before_numerators=before, before_denominator=3*n)


def select(arm, public, broker, bill):
    definitions = menu(arm)
    scope = "015E/fit/" + public["corpus"]
    scores = Scores(public["docs"], {a for e in definitions for a, _ in e}, scope, bill)
    bill["transient_index_install_retire_bytes"] += 2 * len(pack(scores.obj))
    prefixes = [{q: scores.rank(expr, q, text)[0][:10] for q, text in sorted(public["queries"].items())}
                for expr in definitions]
    bill["grades_delivered"] += sum(map(len, public["labels"].values()))
    rec = decide(arm, public, prefixes, broker.buy, bill)
    rec.update(scope=hashof(public), menu=definitions, prefixes=prefixes, receipts=broker.receipts,
               definition=definitions[rec["chosen"]])
    return rec
