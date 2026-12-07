"""Partition pinned public data; only the steward can open the archive in the trial."""
import csv
import gzip
import io
import json
import re
from collections import defaultdict
from hashlib import sha256
from zipfile import ZipFile

from experiments.distinction_015a.common import CORPORA, HERE as PREVIOUS, binding, hashof, need
from experiments.distinction_015a.steward import archive


def text_key(text):
    normalized = " ".join(re.findall("[a-z0-9]+", text.lower()))
    return sha256(("015B-v1\0" + normalized).encode()).hexdigest()


def read_inputs(cache):
    old = json.loads(gzip.decompress((PREVIOUS / "evidence/manifests.json.gz").read_bytes()))
    banned = set()
    datasets = {}
    cost = defaultdict(int)
    for ds in CORPORA:
        path = archive(cache, ds)
        cost["pinned_archive_bytes"] += path.stat().st_size
        with ZipFile(path) as z:
            def records(filename):
                name, = [name for name in z.namelist() if name.endswith("/" + filename)]
                cost["steward_decoded_bytes"] += z.getinfo(name).file_size
                return [json.loads(line) for line in z.read(name).splitlines()]
            docs = {str(r["_id"]): (text_key(r["text"] or r["title"]), [r["title"], r["text"]])
                    for r in records("corpus.jsonl")}
            queries = {str(r["_id"]): (text_key(r["text"]), r["text"]) for r in records("queries.jsonl")}
            for stage in old.values():
                for part, data in (("docs", docs), ("queries", queries)):
                    banned.update(data[i][0] for i in stage[ds]["parts"][part]["records"])
            grades = defaultdict(lambda: defaultdict(set))
            for name in sorted(z.namelist()):
                if "/qrels/" in name and name.endswith(".tsv"):
                    cost["steward_decoded_bytes"] += z.getinfo(name).file_size
                    for r in csv.DictReader(io.StringIO(z.read(name).decode()), delimiter="\t"):
                        grades[r["query-id"]][r["corpus-id"]].add(int(r["score"]))
                        cost["steward_judgment_rows"] += 1
            labels = {q: {i: next(iter(g)) for i, g in pairs.items() if len(g) == 1 and q != i}
                      for q, pairs in grades.items()}
            datasets[ds] = docs, queries, labels
    return datasets, banned, cost


def ordered(data, banned, parity):
    seen = set()
    items = []
    for i in sorted(data, key=lambda i: (data[i][0], i)):
        h = data[i][0]
        if h not in banned and int(h, 16) % 2 == parity and h not in seen:
            items.append(i)
            seen.add(h)
    return items


def partition(raw, banned, development):
    docs, queries, labels = raw
    candidates = ordered(docs, banned, int(not development))
    active = candidates if development else candidates[:512]
    allowed = set(active)
    qids = []
    pool = set()
    anchors = {}
    for q in ordered(queries, banned, int(not development)):
        assessed = sorted(labels.get(q, {}).keys() & allowed, key=lambda d: (docs[d][0], d))
        positives = [d for d in assessed if labels[q][d] > 0]
        if not positives:
            continue
        qids.append(q)
        if development:
            anchors[q] = positives[0]
            cohort = assessed[:12]
            if positives[0] not in cohort:
                cohort[-1] = positives[0]
            pool.update(cohort)
        if len(qids) == 16:
            break
    if development:
        for d in active:
            if len(pool) >= 384:
                break
            pool.add(d)
        active = [d for d in active if d in pool]
    allowed = set(active)
    selected = {i: docs[i][1] for i in active}
    qs = {q: queries[q][1] for q in qids}
    scoped = {q: {d: g for d, g in labels[q].items() if d in allowed} for q in qids}
    keys = {docs[i][0] for i in active} | {queries[q][0] for q in qids}
    need(not keys & banned, "historical overlap")
    parts = {"docs": binding(selected), "queries": binding(qs), "labels": hashof(scoped)}
    manifest = dict(parts=parts, normalized=sorted(keys), document_count=len(selected), query_count=len(qs))
    if not development:
        return dict(docs=selected, queries=qs, labels=scoped), manifest
    fit, gate = qids[::2], qids[1::2]
    manifest.update(fit=fit, approval=gate)
    public = dict(docs=selected, queries={q: qs[q] for q in fit},
                  anchor={q: [anchors[q], scoped[q][anchors[q]]] for q in fit},
                  offers={q: sorted(scoped[q].keys() - {anchors[q]}) for q in fit})
    return dict(public=public, bank={q: scoped[q] for q in fit},
                approval=dict(queries={q: qs[q] for q in gate}, labels={q: scoped[q] for q in gate})), manifest


def prepare(cache, development):
    datasets, banned, cost = read_inputs(cache)
    packets, manifests = {}, {}
    for ds in CORPORA:
        packets[ds], manifests[ds] = partition(datasets[ds], banned, development)
    return packets, manifests, dict(cost)
