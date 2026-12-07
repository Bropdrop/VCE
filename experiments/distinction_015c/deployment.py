"""Authorize the verified BM25 generation first, then a separately bound challenger."""
from experiments.distinction_015a.common import binding, hashof, need, read, write
from experiments.distinction_015b.scoring import BM25, installed, serve


def build(directory, docs, expr, scope, bill):
    records = {}
    for name, definition in (("baseline", BM25), ("candidate", expr)):
        if name == "candidate" and expr == BM25:
            continue
        obj, receipt = installed(docs, definition, scope, bill)
        write(directory / (name + ".index"), obj)
        records[name] = receipt
    return records


def load_checked(directory, name, receipt, docs, scope, expr, bill):
    path = directory / (name + ".index")
    bill["activation_bytes_checked"] += path.stat().st_size
    obj = read(path)
    need(receipt["scope"] == scope and receipt["expr"] == expr and receipt["index"] == hashof(obj)
         and receipt["documents"] == obj["binding"] == hashof(binding(docs)), "unauthorized index")
    return obj


def dispatch(directory, manifest, pin, docs, queries, expr, scope, bill):
    need(hashof(manifest) == pin, "invalid deployment commitment")
    base = manifest["baseline"]
    active = load_checked(directory, "baseline", base, docs, scope, BM25, bill)
    actual, record, state = BM25, base, "verified baseline"
    if expr != BM25:
        try:
            candidate = manifest["candidate"]
            alternative = load_checked(directory, "candidate", candidate, docs, scope, expr, bill)
        except (ValueError, KeyError, FileNotFoundError) as exc:
            state = "verified fallback: " + type(exc).__name__
        else:
            actual, active, record, state = expr, alternative, candidate, "verified replacement"
    ranked = serve(docs, actual, scope, active, record, hashof(record), queries, bill)
    # serve charges one read and retirement for the active index. Standby retirement is additional.
    for path in directory.glob("*.index"):
        if path.stem != ("baseline" if actual == BM25 else "candidate"):
            bill["standby_retirement_bytes"] += path.stat().st_size
        path.unlink()
    return dict(actual=actual, status=state, queries=ranked)
