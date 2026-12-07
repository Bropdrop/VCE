"""Selection receives public fit inputs and a bounded purchase capability."""
from experiments.distinction_015a.common import ATOMS, grammar, hashof, need, pack
from .scoring import BM25, COMPACT, TFIDF, Scores, improves, priority

MAX_REQUESTS = 4


def purchase_service(public, bank, bill):
    offers = {(q, d) for q, ids in public["offers"].items() for d in ids}
    used = set()
    receipts = []

    def buy(q, d):
        need((q, d) in offers and (q, d) not in used and len(used) < MAX_REQUESTS,
             "unauthorized, duplicate or over-budget purchase")
        used.add((q, d))
        bill["assessor_requests"] += 1
        grade = bank.get(q, {}).get(d)
        if grade is not None:
            need(type(grade) is int and grade >= 0, "invalid grade")
            bill["grades_delivered"] += 1
        response = dict(query=q, document=d, query_hash=hashof(public["queries"][q]),
                        document_hash=hashof(public["docs"][d]), grade=grade)
        receipts.append(response)
        bill["purchase_receipt_bytes"] += len(pack(response))
        return grade

    return buy, receipts


def seek(public, compact, labels, buy, bill):
    count = 0
    for q, offers in sorted(public["offers"].items()):
        anchor, anchor_grade = public["anchor"][q]
        rows = compact.obj["rows"]
        for d in sorted(offers):
            bill["collision_comparisons"] += 1
            if rows[anchor]["features"] != rows[d]["features"]:
                continue
            grade = buy(q, d)
            count += 1
            if grade is not None:
                labels[q][d] = grade
                if grade != anchor_grade:
                    hi, lo = (d, anchor) if grade > anchor_grade else (anchor, d)
                    return dict(query=q, high=hi, low=lo, grades=[labels[q][hi], labels[q][lo]],
                                query_hash=hashof(public["queries"][q]),
                                docs=[rows[hi]["doc"], rows[lo]["doc"]],
                                bits=rows[hi]["features"]["bits"])
            if count == MAX_REQUESTS:
                return None
    return None


def propose(arm, public, buy, bill, scope):
    need(arm in ("dual", "direct", "direct-no-buy"), "unknown selector")
    queries = public["queries"]
    labels = {q: {d: grade} for q, (d, grade) in public["anchor"].items()}
    bill["fit_input_bytes"] += len(pack(public))
    bill["grades_delivered"] += len(labels)
    record = dict(route="retain", reason="empty fit panel", expr=COMPACT, witness=None, attempts=[])
    if not queries:
        return record
    witness = None
    if arm != "direct-no-buy":
        compact = Scores(public["docs"], ["compact"], scope, bill)
        start = compact.evaluate(COMPACT, queries, labels)["quality"]
        record["initial"] = start
        satisfactory = start["ndcg10"] >= 0.85 and start["recall100"] >= 0.90
        bill["routing_decisions"] += 1
        if satisfactory and arm == "dual":
            record["reason"] = "incumbent meets retention thresholds"
            return record
        if not satisfactory:
            witness = seek(public, compact, labels, buy, bill)
    record["witness"] = witness
    groups = []
    if arm == "dual":
        if witness:
            groups.append(("proof", [COMPACT + [["bm25", 8]], COMPACT + [["tfidf", 8]]]))
        groups.append(("performance", [BM25, TFIDF]))
    else:
        groups.append(("direct", grammar()[1:] + [[[a, 1]] for a in ATOMS]))
    names = {"compact"} | {a for _, group in groups for expr in group for a, _ in expr}
    scores = Scores(public["docs"], names, scope, bill)
    base = scores.evaluate(COMPACT, queries, labels)
    record["attempts"].append(base)
    for route, group in groups:
        attempts = [scores.evaluate(expr, queries, labels, witness) for expr in group]
        record["attempts"].extend(attempts)
        viable = [r for r in attempts if improves(r["quality"], base["quality"])
                  and (route != "proof" or r["ordered"])]
        bill["candidate_decisions"] += len(attempts)
        if viable:
            record.update(expr=min(viable, key=priority)["expr"], route=route, reason="fit passed")
            return record
    record["reason"] = "no passing fit proposal"
    return record


def approve(proposal, locked, docs, panel, scope, bill):
    need(hashof(proposal) == locked, "changed fit proposal")
    if proposal["route"] == "retain":
        return dict(route="retain", expr=COMPACT, reason=proposal["reason"])
    if not panel["queries"]:
        return dict(route="retain", expr=COMPACT, reason="empty approval panel")
    expr = proposal["expr"]
    bill["approval_input_bytes"] += len(pack(panel))
    bill["grades_delivered"] += sum(len(v) for v in panel["labels"].values())
    scores = Scores(docs, {"compact", *(a for a, _ in expr)}, scope, bill)
    base = scores.evaluate(COMPACT, **panel)
    candidate = scores.evaluate(expr, **panel)
    bill["approval_decisions"] += 1
    released = improves(candidate["quality"], base["quality"])
    return dict(route=proposal["route"] if released else "retain", expr=expr if released else COMPACT,
                reason="approval passed" if released else "approval failed", base=base, candidate=candidate)
