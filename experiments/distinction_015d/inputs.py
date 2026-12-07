"""Read only content-pinned 015C outputs. No retriever, corpus download or assessor."""
import gzip
import json
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "distinction_015c"
ARMS = ("governed", "bm25")
MANIFEST_SHA = "9a5807bfde62b36a0faa8269b8d1cecc7edfa93c57f4bd8659b41c809088e655"


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def encode(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode()


def digest(value):
    return sha256(encode(value)).hexdigest()


def load(work, prior=PRIOR):
    manifest = (prior / "EVIDENCE.sha256").read_bytes()
    require(sha256(manifest).hexdigest() == MANIFEST_SHA, "untrusted 015C manifest")
    work["input_bytes"] += len(manifest)
    pins = {Path(name).name: pin for pin, name in (s.split() for s in manifest.decode().splitlines())}
    def read(name):
        raw = (prior / "evidence" / name).read_bytes()
        work["input_bytes"] += len(raw)
        require(sha256(raw).hexdigest() == pins[name], "altered frozen input: " + name)
        decoded = gzip.decompress(raw) if name.endswith(".gz") else raw
        work["json_bytes_decoded"] += len(decoded)
        return json.loads(decoded)
    ranks = read("rank.json.gz")
    judgments = read("final-labels.json.gz")
    scopes = read("labels-manifest.json.gz")
    chain = read("release-chain.json")["stages"]
    historic = read("results.json")["arms"]
    invoices = read("invoices.json")["arms"]
    require([r["stage"] for r in chain] == ["index", "rank", "score"], "incorrect release order")
    for arm in ARMS:
        require(digest(ranks[arm]) == chain[1]["output"][arm], "unsealed order")
        require(invoices[arm]["total"] == historic[arm]["ticks"], "cost reconciliation")
    cases = []
    require(set(scopes) == set(judgments) == {"arguana", "nfcorpus", "scifact"}, "corpus scope")
    for ds, scope in sorted(scopes.items()):
        parts = scope["parts"]
        require(digest(judgments[ds]) == parts["labels"] == chain[2]["delivery"][ds], "unbound labels")
        qs = set(parts["queries"])
        require(0 < len(qs) == scope["query_count"] and len(parts["docs"]) == scope["document_count"]
                and qs == set(judgments[ds]), "panel coverage")
        for arm in ARMS:
            require(qs == set(ranks[arm][ds]["queries"]), "rank panel")
        for q in sorted(qs):
            docs = sorted(set(parts["docs"]) - {q})
            labels = judgments[ds][q]
            require(labels.keys() <= set(docs) and all(type(g) is int and 0 <= g <= 2 for g in labels.values())
                    and any(labels.values()), "invalid grades or empty ideal")
            orders = []
            for arm in ARMS:
                record = ranks[arm][ds]["queries"][q]
                ids = [i for i, _ in record["top100"]]
                require(record["count"] == len(docs) and len(ids) == min(100, len(docs))
                        and len(set(ids)) == len(ids) and set(ids) <= set(docs), "rank scope")
                orders.append(ids)
            cases.append((ds, q, docs, labels, *orders))
            work["eligible_pairs_bound"] += len(docs)
            work["rank_positions_bound"] += sum(map(len, orders))
            work["historic_grade_rows_bound"] += len(labels)
    return cases, {a: {k: historic[a][k] for k in ("quality", "ticks")} for a in ARMS}
