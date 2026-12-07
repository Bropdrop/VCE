"""Derive expected records from observations. No calls into the 015B producer or verifier."""
from statistics import mean

from experiments.distinction_015a import reference
from experiments.distinction_015a.audit import quality
from experiments.distinction_015a.common import ATOMS, grammar, need, pack

COMPACT = [["compact", 1]]


class Unscorable(ValueError):
    """An authorized panel has no grade with positive gain."""


def compare(actual, expected, name, bill):
    # Canonical encoding rejects bool/int substitutions, nonfinite numbers and extra fields.
    a, b = pack(actual), pack(expected)
    bill["comparison_bytes"] += len(a) + len(b)
    need(a == b, "mismatch in " + name)


class Panel:
    def __init__(self, docs, atoms, bill):
        self.bill = bill
        rows = {}
        fields = sorted({reference.FIELD[a] for a in atoms})
        for d, (title, body) in docs.items():
            head = reference.split(title, 48)
            tokens = head + reference.split(body, 256)
            features = {f: dict(reference.vector(f, tokens, head)) for f in fields}
            rows[d] = {"features": features}
            for field in features.values():
                bill["constructed_occurrences"] += sum(abs(n) for n in field.values())
        self.rows = rows
        self.reader = reference.Reader({"rows": rows}, atoms)
        bill.state("feature_rows", rows)
        # Rows are already charged above. Reader statistics include lengths, DF and norms.
        for _, df, lengths, total, norm in self.reader.data.values():
            bill.state("reader_statistics", [df, lengths, total, norm])
        self.cache = {}

    def evaluate(self, expr, queries, labels, witness, trace):
        per_query = {}
        ordered = False
        for q, text in sorted(queries.items()):
            if q not in self.cache:
                channels = self.reader.channels(q, text)
                self.cache[q] = channels
                self.bill["channel_scores"] += sum(map(len, channels.values()))
                self.bill.state("channel_cache", channels)
            ids, values = reference.order(self.cache[q], expr)
            self.bill["retrieval_queries"] += 1
            self.bill["fused_scores"] += len(ids) * len(expr)
            self.bill["rank_positions_checked"] += len(ids)
            self.bill["judgment_rows_inspected"] += len(labels[q])
            if not any(g > 0 for g in labels[q].values()):
                raise Unscorable("unscorable query: " + q)
            scores = quality(ids, labels[q])
            full = [[doc, values[doc]] for doc in ids]
            per_query[q] = dict(full_order=self.bill.digest(full), count=len(ids), metrics=scores)
            if witness and witness["query"] == q:
                hi, lo = witness["high"], witness["low"]
                ordered = values[hi] > values[lo]
                if ordered:
                    need(any(self.rows[hi]["features"][reference.FIELD[a]] !=
                             self.rows[lo]["features"][reference.FIELD[a]] for a, _ in expr),
                         "score separated without a feature difference")
        aggregates = {k: mean(row["metrics"][k] for row in per_query.values())
                      for k in next(iter(per_query.values()))["metrics"]}
        trace.append(dict(expr=expr, per_query=per_query, ordered=ordered, quality=aggregates))
        return dict(expr=expr, ordered=ordered, quality=aggregates)


def collect(public, bank, bits, labels, bill):
    receipts = []
    for q, offers in sorted(public["offers"].items()):
        a, ag = public["anchor"][q]
        for d in sorted(offers):
            bill["offer_comparisons"] += 1
            if bits[a]["features"] != bits[d]["features"]:
                continue
            grade = bank[q].get(d)
            receipts.append(dict(query=q, document=d, query_hash=bill.digest(public["queries"][q]),
                                 document_hash=bill.digest(public["docs"][d]), grade=grade))
            bill["historical_responses_checked"] += 1
            if grade is not None:
                labels[q][d] = grade
                if grade != ag:
                    hi, lo = (a, d) if ag > grade else (d, a)
                    return receipts, dict(query=q, high=hi, low=lo, grades=[labels[q][hi], labels[q][lo]],
                                          query_hash=receipts[-1]["query_hash"],
                                          docs=[bill.digest(public["docs"][i]) for i in (hi, lo)],
                                          bits=bits[a]["features"]["bits"])
            if len(receipts) == 4:
                return receipts, None
    return receipts, None


def improves(row, base):
    a, b = row["quality"], base["quality"]
    return a["ndcg10"] >= b["ndcg10"] + .01 and a["recall100"] >= b["recall100"]


def fit(arm, public, bank, bill, trace):
    docs, qs = public["docs"], public["queries"]
    need(qs.keys() == public["anchor"].keys() == public["offers"].keys() == bank.keys(), "fit scope")
    labels = {}
    for q, (a, grade) in public["anchor"].items():
        need(a != q and a in docs and type(grade) is int and grade > 0 and bank[q].get(a) == grade,
             "unbound anchor")
        labels[q] = {a: grade}
        bill["anchors_checked"] += 1
    receipts = []
    proposal = dict(route="retain", expr=COMPACT, witness=None, reason="empty fit panel", attempts=[])
    trace["anchor_labels"] = bill.digest(labels)
    if not qs:
        return proposal, receipts
    if arm != "direct-no-buy":
        first = Panel(docs, ["compact"], bill)
        initial = first.evaluate(COMPACT, qs, labels, None, trace["initial"])["quality"]
        proposal["initial"] = initial
        sufficient = initial["ndcg10"] >= .85 and initial["recall100"] >= .90
        bill["threshold_decisions"] += 1
        if sufficient and arm == "dual":
            proposal["reason"] = "incumbent meets retention thresholds"
            return proposal, receipts
        if not sufficient:
            receipts, proposal["witness"] = collect(public, bank, first.rows, labels, bill)
        del first
    trace["fit_labels"] = bill.digest(labels)
    groups = []
    obs = proposal["witness"]
    if arm == "dual":
        if obs:
            groups.append(("proof", [COMPACT + [[a, 8]] for a in ("bm25", "tfidf")]))
        groups.append(("performance", [[[a, 1]] for a in ("bm25", "tfidf")]))
    else:
        groups.append(("direct", grammar()[1:] + [[[a, 1]] for a in ATOMS]))
    atoms = {"compact"} | {a for _, exprs in groups for expr in exprs for a, _ in expr}
    panel = Panel(docs, sorted(atoms), bill)
    base = panel.evaluate(COMPACT, qs, labels, None, trace["fit"])
    proposal["attempts"].append(base)
    for route, group in groups:
        viable = []
        for expr in group:
            row = panel.evaluate(expr, qs, labels, obs, trace["fit"])
            proposal["attempts"].append(row)
            bill["candidate_decisions"] += 1
            if improves(row, base) and (route != "proof" or row["ordered"]):
                viable.append(row)
        if viable:
            def priority(row):
                return (-row["quality"]["ndcg10"], -row["quality"]["recall100"], len(row["expr"]), row["expr"])
            proposal.update(route=route, expr=min(viable, key=priority)["expr"], reason="fit passed")
            return proposal, receipts
    proposal["reason"] = "no passing fit proposal"
    return proposal, receipts


def adjudicate(arm, ds, record, definition, packet, packet_pin, stages, mark=lambda stage: None):
    """The caller supplies the externally rooted corpus/arm pins, never pins from the submission."""
    binding = stages["binding"]
    trace = dict(version="015B-R1/v1", corpus=ds, arm=arm, packet_pin=packet_pin, initial=[], fit=[], approval=[])
    if arm in ("bm25", "compact"):
        fixed = [[arm, 1]]
        compare(record, {"release": {"route": "fixed", "expr": fixed}}, "fixed record", binding)
        compare(definition, fixed, "fixed frozen definition", binding)
        trace["release"] = record["release"]
        mark("binding")
        return trace
    need(arm in ("dual", "direct", "direct-no-buy"), "unknown arm")
    need(binding.digest(packet) == packet_pin, "wrong development packet")
    public = packet["public"]
    approval = packet["approval"]
    need(not public["queries"].keys() & approval["queries"].keys(), "overlapping panels")
    trace["fit_context"] = binding.digest([arm, ds, "fit", public])
    mark("binding")
    bill = stages["fit"]
    prop, receipts = fit(arm, public, packet["bank"], bill, trace)
    compare(record["proposal"], prop, "fit proposal / attempted candidates", bill)
    compare(record["receipts"], receipts, "purchase receipts", bill)
    locked = bill.digest(prop)
    compare(record["fit_pin"], locked, "fit lock", bill)
    mark("fit")
    bill = stages["approval"]
    trace["fit_pin"] = locked
    trace["approval_context"] = bill.digest([arm, ds, "approval", packet_pin, locked, approval])
    release = dict(route="retain", expr=COMPACT, reason=prop["reason"])
    disclosed = {}
    if prop["route"] != "retain":
        if approval["queries"]:
            need(approval["queries"].keys() == approval["labels"].keys(), "approval coverage")
            expr = prop["expr"]
            panel = Panel(public["docs"], sorted({"compact", *(a for a, _ in expr)}), bill)
            args = (approval["queries"], approval["labels"], None, trace["approval"])
            base = panel.evaluate(COMPACT, *args)
            candidate = panel.evaluate(expr, *args)
            passed = improves(candidate, base)
            bill["threshold_decisions"] += 1
            release = dict(route=prop["route"] if passed else "retain", expr=expr if passed else COMPACT,
                           reason="approval passed" if passed else "approval failed", base=base, candidate=candidate)
            disclosed = approval["labels"]
        else:
            release["reason"] = "empty approval panel"
    compare(record["release"], release, "approval record", bill)
    compare(definition, release["expr"], "frozen deployment definition", bill)
    compare(record["judgments"], dict(initial=public["anchor"], purchases=receipts, approval=disclosed),
            "judgment ledger", bill)
    need(set(record) == {"proposal", "fit_pin", "receipts", "release", "judgments"}, "record schema")
    trace.update(release=release, fit_route=prop["route"], fit_reason=prop["reason"],
                 receipts=receipts, witness=prop["witness"])
    mark("approval")
    return trace
