"""Charged index construction, independently checked query service and evaluation."""
from collections import Counter

from experiments.distinction_015a import engine, reference
from experiments.distinction_015a.audit import check_metrics
from experiments.distinction_015a.common import hashof, pack, need
from experiments.distinction_015a.metrics import macro, metric
from experiments.distinction_015a.retrieval import restore, seal

COMPACT = [["compact", 1]]
BM25 = [["bm25", 1]]
TFIDF = [["tfidf", 1]]


class Invoice(Counter):
    def receipt(self):
        prices = {"assessor_requests": 2048, "grades_delivered": 32768, "retrieval_queries": 2048}
        return {"units": dict(self), "prices": prices,
                "total": sum(n * prices.get(k, 1) for k, n in self.items())}


class Scores:
    def __init__(self, docs, atoms, scope, bill):
        self.bill = bill
        self.atoms = sorted(set(atoms))
        self.obj, work = engine.build(docs, self.atoms, scope)
        bill["constructed_occurrences"] += work["emitted"]
        bill["verified_occurrences"] += reference.certify(docs, self.obj, self.atoms, scope)
        bill["postings_setup_entries"] += 2 * sum(len(f) for row in self.obj["rows"].values()
                                                 for f in row["features"].values())
        self.engine = engine.Index(self.obj, self.atoms)
        self.reader = reference.Reader(self.obj, self.atoms)
        self.cache = {}

    def rank(self, expr, q, text):
        if (q, text) not in self.cache:
            lhs = self.engine.channels(q, text)
            rhs = self.reader.channels(q, text)
            need(lhs == rhs, "channel scores")
            self.cache[q, text] = lhs
            self.bill["checked_channel_scores"] += 2 * sum(map(len, lhs.values()))
        channels = self.cache[q, text]
        order, scores = engine.rank(channels, expr)
        reference.certify_ranking(channels, expr, order, scores)
        self.bill["checked_fused_scores"] += 2 * len(order) * len(expr)
        self.bill["retrieval_queries"] += 1
        return order, scores

    def evaluate(self, expr, queries, labels, witness=None):
        samples = []
        ordered = False
        for q, text in sorted(queries.items()):
            ids, scores = self.rank(expr, q, text)
            samples.append(assess(ids, labels[q], self.bill))
            if witness and q == witness["query"]:
                ordered = scores[witness["high"]] > scores[witness["low"]]
        return dict(expr=expr, quality=macro(samples), ordered=ordered)


def assess(ids, labels, bill):
    row = metric(ids, labels)
    check_metrics(row, ids, labels)
    bill["checked_judgment_rows"] += 2 * len(labels)
    return row


def installed(docs, expr, scope, bill):
    atoms = [a for a, _ in expr]
    obj, work = engine.build(docs, atoms, scope)
    record, checked = seal(docs, obj, expr, scope)
    bill["constructed_occurrences"] += work["emitted"]
    bill["verified_occurrences"] += checked
    bill["index_installed_bytes"] += len(pack(obj)) + 1
    return obj, record


def serve(docs, expr, scope, obj, record, pin, queries, bill):
    engine_index = restore(obj, record, pin, docs, scope, expr)
    independent = reference.Reader(obj, [a for a, _ in expr])
    bill["load_and_retire_index_bytes"] += 2 * (len(pack(obj)) + 1)
    bill["postings_setup_entries"] += 2 * sum(len(f) for row in obj["rows"].values()
                                             for f in row["features"].values())
    runs = {}
    for q, text in sorted(queries.items()):
        primary = engine_index.channels(q, text)
        check = independent.channels(q, text)
        need(primary == check, "served channels")
        ids, values = engine.rank(primary, expr)
        reference.certify_ranking(check, expr, ids, values)
        full = [[d, values[d]] for d in ids]
        runs[q] = dict(top100=full[:100], full_hash=hashof(full), count=len(full))
        bill["checked_channel_scores"] += 2 * len(ids) * len(expr)
        bill["checked_fused_scores"] += 2 * len(ids) * len(expr)
        bill["retrieval_queries"] += 1
    return runs


def improves(candidate, incumbent):
    return (candidate["ndcg10"] >= incumbent["ndcg10"] + 0.01
            and candidate["recall100"] >= incumbent["recall100"])


def priority(r):
    return -r["quality"]["ndcg10"], -r["quality"]["recall100"], len(r["expr"]), r["expr"]
