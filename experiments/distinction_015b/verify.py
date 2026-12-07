"""Verify acquisition provenance, purchase order, evidence type and release conditions."""
from experiments.distinction_015a.common import ATOMS, grammar, hashof, need
from experiments.distinction_015a import reference

OLD = [["compact", 1]]


def bits(doc):
    title, body = doc
    terms = reference.split(title, 48) + reference.split(body, 256)
    return dict(reference.vector("bits", terms, []))


def better(new, old):
    return new["ndcg10"] >= old["ndcg10"] + 0.01 and new["recall100"] >= old["recall100"]


def audit(arm, packet, receipts, proposal, release, lock, bill):
    p = packet["public"]
    need(hashof(proposal) == lock, "invalid proposal pin")
    need(not (p["queries"].keys() & packet["approval"]["queries"].keys()), "overlapping panels")
    initial = proposal.get("initial", {})
    sufficient = initial.get("ndcg10", 0) >= .85 and initial.get("recall100", 0) >= .9
    expected = []
    obs = None
    if arm != "direct-no-buy" and not sufficient:
        for q, ds in sorted(p["offers"].items()):
            a, ag = p["anchor"][q]
            need(ag == packet["bank"][q][a], "anchor provenance")
            for d in sorted(ds):
                bill["verified_offer_comparisons"] += 1
                if bits(p["docs"][d]) != bits(p["docs"][a]):
                    continue
                grade = packet["bank"][q].get(d)
                expected.append(dict(query=q, document=d, query_hash=hashof(p["queries"][q]),
                                     document_hash=hashof(p["docs"][d]), grade=grade))
                if grade is not None and grade != ag:
                    hi, lo = sorted((a, d), key=lambda i: -packet["bank"][q][i])
                    obs = dict(query=q, high=hi, low=lo, grades=[packet["bank"][q][i] for i in (hi, lo)],
                               docs=[hashof(p["docs"][i]) for i in (hi, lo)], bits=bits(p["docs"][a]),
                               query_hash=hashof(p["queries"][q]))
                if obs or len(expected) == 4:
                    break
            if obs or len(expected) == 4:
                break
    need(receipts == expected and obs == proposal["witness"], "invalid observations or witness")
    if sufficient and arm == "dual" or not p["queries"]:
        need(not proposal["attempts"] and proposal["route"] == "retain", "unnecessary search")
    else:
        rows = proposal["attempts"]
        need(rows and rows[0]["expr"] == OLD, "missing incumbent")
        base = rows[0]["quality"]
        route = "retain"
        winner = OLD
        groups = []
        if arm == "dual":
            if obs:
                groups.append(("proof", [OLD + [[a, 8]] for a in ("bm25", "tfidf")]))
            groups.append(("performance", [[[a, 1]] for a in ("bm25", "tfidf")]))
        else:
            groups.append(("direct", grammar()[1:] + [[[a, 1]] for a in ATOMS]))
        pos = 1
        for label, exprs in groups:
            tried = rows[pos:pos + len(exprs)]
            need([r["expr"] for r in tried] == exprs, "incomplete candidate accounting")
            pos += len(tried)
            eligible = [r for r in tried if better(r["quality"], base) and (label != "proof" or r["ordered"])]
            if eligible:
                route = label
                winner = sorted(eligible, key=lambda r: (-r["quality"]["ndcg10"], -r["quality"]["recall100"],
                                                         len(r["expr"]), r["expr"]))[0]["expr"]
                break
        need(pos == len(rows) and (winner, route) == (proposal["expr"], proposal["route"]), "wrong fit selection")
    if proposal["route"] == "proof":
        need(obs and OLD[0] in proposal["expr"], "missing witnessed extension")
        names = [a for a, _ in proposal["expr"]]
        fields = {reference.FIELD[a] for a in names}
        rows = {}
        for did, (title, body) in p["docs"].items():
            t = reference.split(title, 48)
            words = t + reference.split(body, 256)
            vals = {f: dict(reference.vector(f, words, t)) for f in fields}
            rows[did] = {"features": vals}
            bill["witness_verified_occurrences"] += sum(sum(abs(v) for v in f.values()) for f in vals.values())
        hi, lo, q = obs["high"], obs["low"], obs["query"]
        channels = reference.Reader({"rows": rows}, names).channels(q, p["queries"][q])
        _, values = reference.order(channels, proposal["expr"])
        bill["witness_checked_scores"] += 2 * len(values) * len(names)
        bill["retrieval_queries"] += 1
        need(rows[hi] != rows[lo] and values[hi] > values[lo], "unrepaired witness")
    panel = packet["approval"]["queries"]
    if proposal["route"] == "retain" or not panel:
        need("candidate" not in release and release["route"] == "retain" and release["expr"] == OLD,
             "unapproved installation")
    else:
        passed = better(release["candidate"]["quality"], release["base"]["quality"])
        need(release["base"]["expr"] == OLD and release["candidate"]["expr"] == proposal["expr"]
             and release["route"] == (proposal["route"] if passed else "retain")
             and release["expr"] == (proposal["expr"] if passed else OLD), "invalid release")
    bill["verified_decisions"] += 1 + len(proposal["attempts"]) + len(receipts)
