"""Root of trust, data minimization and logical work tariff."""
import csv
import gzip
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from zipfile import ZipFile

from experiments.distinction_015a.common import CONTRACT, need, pack

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "distinction_015b"
ARMS = ("bm25", "compact", "direct", "direct-no-buy", "dual")
PINS = {
    "freeze.json": "b3c43ca24c7a565358feb74b415eaf22522d7a26a9642a49cf2a3ce4e17d8dcd",
    "evidence/development.json.gz": "5a7d38be6c9166e6b1017c8c085fe7b837797063844760750a00f24cc241beda",
    "evidence/development-manifest.json.gz": "2c6b3ccc7e3d3c144801f3fc6fdff735e72417c43d8cd4df11dd60413cc08112",
    "evidence/results.json": "042adbd752e3840909c1458bd9da4de52e0448ef77a02d02fa6d9578670bea3b",
    "evidence/invoices.json": "3424e4f92400d5eeba77f73a8fe35206e9d6f1fd71249ccb2ed952ee7f69eda5",
}


class Bill(Counter):
    def total(self):
        return sum(self.values()) + 2047 * self["retrieval_queries"]

    def digest(self, value):
        raw = pack(value)
        self["serialized_hash_bytes"] += len(raw)
        return sha256(raw).hexdigest()

    def state(self, category, value):
        # Logical install and retirement of a transient structure, measured in canonical bytes.
        self[category + "_build_and_retire_bytes"] += 2 * len(pack(value))


def pinned(name, bill):
    raw = (OLD / name).read_bytes()
    bill["pinned_file_bytes_read"] += len(raw)
    need(sha256(raw).hexdigest() == PINS[name], "historical pin: " + name)
    if name.endswith(".gz"):
        raw = gzip.decompress(raw)
    bill["decoded_json_bytes"] += len(raw)
    return json.loads(raw)


def text_key(raw):
    normalized = " ".join(re.findall("[a-z0-9]+", raw.lower()))
    return sha256(("015B-v1\0" + normalized).encode()).hexdigest()


def recover(cache, ds, manifest, expected_pin, bill):
    """Select by authenticated IDs, independently reconstruct grades from all archive splits."""
    raw = (cache / (ds + ".zip")).read_bytes()
    bill["pinned_archive_bytes"] += len(raw)
    need(sha256(raw).hexdigest() == CONTRACT["archives"][ds], "archive revision")
    parts = manifest["parts"]
    fit, gate = manifest["fit"], manifest["approval"]
    need(len(set(fit + gate)) == len(fit + gate) and set(fit + gate) == set(parts["queries"]),
         "ordered panel membership")
    with ZipFile(BytesIO(raw)) as z:
        def decoded(member):
            data = z.read(member)
            bill["decoded_archive_bytes"] += len(data)
            return data.decode()

        def select(kind, filename):
            member, = [m for m in z.namelist() if m.endswith("/" + filename)]
            rows = {}
            for line in decoded(member).splitlines():
                obj = json.loads(line)
                key = str(obj["_id"])
                bill["records_scanned"] += 1
                if key in parts[kind]:
                    need(key not in rows, "duplicate bound ID")
                    value = [obj["title"], obj["text"]] if kind == "docs" else obj["text"]
                    need(bill.digest(value) == parts[kind][key], "content binding")
                    rows[key] = value
            need(rows.keys() == parts[kind].keys(), "incomplete corpus")
            return rows

        docs = select("docs", "corpus.jsonl")
        queries = select("queries", "queries.jsonl")
        evidence = defaultdict(set)
        for member in sorted(m for m in z.namelist() if "/qrels/" in m and m.endswith(".tsv")):
            for row in csv.DictReader(StringIO(decoded(member)), delimiter="\t"):
                q, d = row["query-id"], row["corpus-id"]
                bill["judgment_rows_inspected"] += 1
                if q in queries and d in docs and d != q:
                    evidence[q, d].add(int(row["score"]))
    labels = {q: {} for q in queries}
    for (q, d), grades in evidence.items():
        if len(grades) == 1:
            labels[q][d], = grades
    need(bill.digest(labels) == parts["labels"], "scoped grade binding")
    keys = {d: text_key(body or title) for d, (title, body) in docs.items()}
    normalized = set(keys.values()) | {text_key(text) for text in queries.values()}
    need(sorted(normalized) == manifest["normalized"] and len(docs) == manifest["document_count"]
         and len(queries) == manifest["query_count"], "manifest census")
    anchor = {}
    offers = {}
    for q in fit:
        positives = [d for d, g in labels[q].items() if g > 0]
        did = min(positives, key=lambda d: (keys[d], d))
        anchor[q] = [did, labels[q][did]]
        offers[q] = sorted(labels[q].keys() - {did})
    packet = dict(public=dict(docs=docs, queries={q: queries[q] for q in fit},
                              anchor=anchor, offers=offers), bank={q: labels[q] for q in fit},
                  approval=dict(queries={q: queries[q] for q in gate}, labels={q: labels[q] for q in gate}))
    need(bill.digest(packet) == expected_pin, "development packet binding")
    bill.state("bound_panel", packet)
    return packet
