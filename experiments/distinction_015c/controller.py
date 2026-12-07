"""An observation-priced fit panel nominates at most one executable ranker."""
from fractions import Fraction
from statistics import mean

from experiments.distinction_015a.audit import check_metrics
from experiments.distinction_015a.common import ATOMS, grammar, hashof, need, pack
from experiments.distinction_015a.metrics import macro, metric
from experiments.distinction_015a.selection import certify_pair
from experiments.distinction_015b.policy import purchase_service
from experiments.distinction_015b.scoring import BM25, COMPACT, Scores
from .uncertainty import describe

SMALL = [BM25, [["tfidf", 1]], [["char", 1]], [["low", 1]]]
PRICE = 2048 + 32768
DIRECT = ("direct", "direct-no-buy")
PRICED = ("governed", "direct", "ndcg-only")


def gate(candidate, baseline, allow_recall):
    dn = candidate["ndcg10"] - baseline["ndcg10"]
    dr = candidate["recall100"] - baseline["recall100"]
    if dn >= .01 - 1e-12 and dr >= -1e-12:
        return "ndcg"
    if allow_recall and dr >= .05 - 1e-12 and dn >= -1e-12:
        return "recall"
    return None


def utility(row):
    return (row["ndcg10"] + row["recall100"]) / 2


def orders(docs, queries, menu, scope, bill):
    names = {a for expr in menu for a, _ in expr}
    index = Scores(docs, names, scope, bill)
    return [{q: index.rank(expr, q, text)[0] for q, text in sorted(queries.items())} for expr in menu]


def assess_fit(ranks, labels, expr, bill):
    rows = {q: describe(order, len(order), labels[q], bill) for q, order in ranks.items()}
    return dict(expr=expr, quality=macro([r["observed"] for r in rows.values()]), queries=rows)


def shortlist(public, labels, ranks, bill):
    pending = [(q, d) for q, offers in public["offers"].items() for d in offers if d not in labels[q]]
    spread = []
    for q, d in pending:
        positions = [r[q].index(d) + 1 for r in ranks]
        bill["offer_rank_positions"] += sum(positions)
        width = Fraction(1, min(positions)) - Fraction(1, max(positions))
        spread.append((-width, q, d))
    bill["offer_order_decisions"] += len(spread)
    return [(q, d) for _, q, d in sorted(spread)[:8]]


def model_value(matrix):
    # Rows are possible grades; columns are possible next rankers. Utilities are in millionths.
    adaptive = sum(max(row) for row in matrix)
    fixed = max(map(sum, zip(*matrix)))
    return 4 * (adaptive - fixed)  # numerator in ticks; divide by three equally likely grades


def evaluate_offers(offers, labels, ranks, bill):
    def scored(order, judgments):
        row = metric(order, judgments)
        check_metrics(row, order, judgments)
        bill["simulation_metric_positions"] += 4 * min(len(order), 100) + 4 * min(len(order), 10)
        bill["simulation_metric_judgments"] += 4 * len(judgments)
        return utility(row)
    current = [{q: scored(r[q], j) for q, j in labels.items()} for r in ranks]
    records = []
    for q, d in offers:
        matrix = []
        for g in (0, 1, 2):
            panel = {**labels[q], d: g}
            matrix.append([round(10**6 * mean(scored(r[i], panel) if i == q else vals[i] for i in labels))
                           for r, vals in zip(ranks, current)])
        value = model_value(matrix)
        records.append(dict(query=q, doc=d, utility_millionths=matrix, value_ticks_times_three=value))
        bill["simulation_choice_entries"] += 2 * sum(len(row) for row in matrix)
    return records


def acquire(arm, public, buy, ranks, bill, price=PRICE):
    labels = {q: {d: g} for q, (d, g) in public["anchor"].items()}
    log = []
    if arm not in (*PRICED, "always-buy"):
        return labels, log, "no-buy policy"
    unavailable = set()
    for _ in range(4):
        # The broker never repeats unavailable/previously purchased offers.
        offered = dict(public, offers={q: [d for d in ds if (q, d) not in unavailable]
                                      for q, ds in public["offers"].items()})
        choices = shortlist(offered, labels, ranks, bill)
        if not choices:
            return labels, log, "no offers remaining"
        if arm == "always-buy":
            q, d = choices[0]
            step = dict(shortlist=choices, valuations=[], buy=[q, d])
        else:
            records = evaluate_offers(choices, labels, ranks, bill)
            top = min(records, key=lambda r: (-r["value_ticks_times_three"], r["query"], r["doc"]))
            q, d = top["query"], top["doc"]
            step = dict(shortlist=choices, valuations=records, buy=None)
            if top["value_ticks_times_three"] <= 3 * price:
                log.append(step)
                return labels, log, "price meets or exceeds modeled value"
            step["buy"] = [q, d]
        grade = buy(q, d)
        log.append(step)
        unavailable.add((q, d))
        if grade is not None:
            labels[q][d] = grade
    return labels, log, "four-request cap"


def diagnose(public, labels, bill):
    # The diagnosis concerns the historic compact bits. BM25 has a separate release contract.
    from experiments.distinction_015a import engine
    from itertools import combinations
    bits = {}
    records = []
    for q, assessed in labels.items():
        for a, b in combinations(sorted(assessed), 2):
            bill["diagnostic_pair_checks"] += 1
            if assessed[a] == assessed[b]:
                continue
            for i in (a, b):
                if i not in bits:
                    title, body = public["docs"][i]
                    t = engine.tokens(title, 48)
                    seq = t + engine.tokens(body, 256)
                    bits[i] = engine.extract(seq, t, ["bits"])["bits"]
                    bill["diagnostic_token_work"] += len(seq)
            if bits[a] == bits[b]:
                hi, lo = (a, b) if assessed[a] > assessed[b] else (b, a)
                w = dict(query=q, high=hi, low=lo, grades=[assessed[hi], assessed[lo]],
                         old={"bits": bits[a]}, docs=[hashof(public["docs"][i]) for i in (hi, lo)],
                         query_digest=hashof(public["queries"][q]))
                certify_pair(w, dict(public, labels=labels), COMPACT, COMPACT)
                bill["independent_witness_checks"] += 1
                records.append(w)
    return records


def nominate(arm, public, buy, scope, bill):
    queries, docs = public["queries"], public["docs"]
    bill["public_packet_bytes"] += len(pack(public))
    bill["grades_delivered"] += len(public["anchor"])
    menu = list(SMALL)
    if arm in DIRECT:
        menu.extend(e for e in grammar() + [[[a, 1]] for a in ATOMS] if e not in menu)
    ranks = orders(docs, queries, menu, scope, bill)
    labels, decisions, stop = acquire(arm, public, buy, ranks[:len(SMALL)], bill)
    trials = [assess_fit(r, labels, expr, bill) for r, expr in zip(ranks, menu)]
    base = trials[0]["quality"]
    valid = []
    for entry in trials:
        expr = entry["expr"]
        entry["trigger"] = gate(entry["quality"], base, arm != "ndcg-only") if queries else None
        if expr != COMPACT and entry["trigger"]:
            valid.append(entry)
    bill["nomination_tests"] += len(trials)
    best = min(valid, key=lambda r: (-utility(r["quality"]), len(r["expr"]), r["expr"])) if valid else None
    return dict(expr=best["expr"] if best else BM25, trigger=best["trigger"] if best else None,
                decisions=decisions, stop=stop, observed=labels, trials=trials,
                compact_witnesses=diagnose(public, labels, bill))


def approve(arm, proposal, pin, docs, approval, scope, bill):
    need(hashof(proposal) == pin, "changed nomination")
    if not proposal["trigger"] or not approval["queries"]:
        return dict(expr=BM25, reason="no nomination or empty approval")
    menu = [BM25, proposal["expr"]]
    ranks = orders(docs, approval["queries"], menu, scope, bill)
    labels = approval["labels"]
    bill["grades_delivered"] += sum(map(len, labels.values()))
    bill["approval_bytes"] += len(pack(approval))
    trials = [assess_fit(r, labels, e, bill) for r, e in zip(ranks, menu)]
    passed = gate(trials[1]["quality"], trials[0]["quality"], arm != "ndcg-only")
    bill["approval_decisions"] += 1
    return dict(expr=menu[1] if passed else BM25, reason=passed or "approval failed", trials=trials, labels=labels)


def develop(arm, packet, scope, bill):
    from .verify import audit_purchase
    buy, receipts = purchase_service(packet["public"], packet["bank"], bill)
    proposal = nominate(arm, packet["public"], buy, scope + "/fit", bill)
    pin = hashof(proposal)
    audit_purchase(arm, packet, proposal, receipts, bill)
    verdict = approve(arm, proposal, pin, packet["public"]["docs"], packet["approval"], scope + "/approval", bill)
    return dict(proposal=proposal, pin=pin, receipts=receipts, release=verdict)
