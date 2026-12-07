"""Common steward on pinned archives. Calibration and scoring workers have separate inputs."""
import gzip
import json
from hashlib import sha256
from experiments.distinction_015b.steward import read_inputs
from .wire import CORPORA, HERE, hashof, need, pack, write


def stage(cache, root, bill, include_fit=True):
    raw, banned, metered = read_inputs(cache)
    bill.update(metered)
    prior = HERE.parent
    bill["015a_manifest_bytes"] += (prior/"distinction_015a/evidence/manifests.json.gz").stat().st_size

    def load_manifest(milestone, name):
        compressed = (prior/milestone/"evidence"/(name+".json.gz")).read_bytes()
        plain = gzip.decompress(compressed)
        bill["archived_manifest_bytes"] += len(compressed) + len(plain)
        return json.loads(plain)

    for m in ("distinction_015b","distinction_015c"):
        for phase in ("development-manifest","labels-manifest"):
            manifest = load_manifest(m,phase)
            for ds, row in manifest.items():
                for role, source in zip(("docs","queries"),raw[ds][:2]):
                    for i in row["parts"][role]:
                        banned.add(source[i][0])
                        bill["history_ids_checked"] += 1
            if (m,phase) == ("distinction_015c","labels-manifest"):
                libraries = manifest
    for phase in ("fit-manifest","evaluation-manifest"):
        for row in load_manifest("distinction_015e",phase).values():
            banned.update(row["normalized"])
            bill["historical_keys_checked"] += len(row["normalized"])

    manifests, quotes = {}, {}
    def put(path, value):
        write(path, value)
        bill["delivery_bytes"] += path.stat().st_size
        return sha256(pack(value)+b"\n").hexdigest()

    for ds in CORPORA:
        docs, queries, grades = raw[ds]
        pins = libraries[ds]["parts"]["docs"]
        library = {d: docs[d][1] for d in pins}
        need(len(library)==512 and all(hashof(v)==pins[d] for d,v in library.items()), "015C library binding")
        bill["document_bindings"] += len(library)
        allocation = {"fit":[], "evaluation":[]}
        eligible = [(sha256(("015F-v1\0"+key).encode()).hexdigest(),q,key)
                    for q,(key,_) in queries.items() if key not in banned]
        bill["query_scope_checks"] += len(queries)
        seen = set()
        for digest, q, key in sorted(eligible):
            phase = "evaluation" if int(digest,16)%2 else "fit"
            if (phase=="fit" and not include_fit) or len(allocation[phase]) == 8 or key in seen:
                continue
            seen.add(key)
            scoped = {d:g for d,g in grades.get(q,{}).items() if d in library and d!=q}
            bill["grade_eligibility_checks"] += len(grades.get(q,{}))
            if any(g>0 for g in scoped.values()):
                need(all(type(g) is int and 0<=g<=2 for g in scoped.values()),"unsupported grade")
                allocation[phase].append((q,key,scoped))
        manifests[ds] = {}
        for phase, items in allocation.items():
            if phase=="fit" and not include_fit:
                continue
            qs = {q:queries[q][1] for q,_,_ in items}
            labels = {q:row for q,_,row in items}
            packet = dict(docs=library, queries=qs, labels=labels)
            folder = root/"steward"/ds
            if phase=="fit":
                path = folder/"fit.json"
                pin = put(path,packet)
                quote = dict(version="015F-v1", corpus=ds, phase=phase, packet_sha256=pin,
                             bytes=path.stat().st_size, queries=len(qs), grades=sum(map(len,labels.values())))
                # Issuer checks its attested counts and prices the second pass even on skipped contracts.
                raw_packet = path.read_bytes()
                rebuilt = json.loads(raw_packet)
                need(sha256(raw_packet).hexdigest()==pin and len(raw_packet)==quote["bytes"] and
                     rebuilt["queries"].keys()==rebuilt["labels"].keys() and len(rebuilt["queries"])==quote["queries"]
                     and sum(map(len,rebuilt["labels"].values()))==quote["grades"], "issuer census")
                bill["issuer_readback_bytes"] += len(raw_packet)
                quotes[ds] = put(folder/"quote.json",quote)
                parts = {"packet":pin,"quote":quotes[ds]}
            else:
                parts = {k:put(folder/(k+".json"),v) for k,v in packet.items()}
            manifests[ds][phase] = dict(parts=parts, documents=len(library), queries=list(qs),
                 normalized=[key for _,key,_ in items], grades=sum(map(len,labels.values())))
    a,b = (set().union(*(set(m[p]["normalized"]) for m in manifests.values() if p in m)) for p in ("fit","evaluation"))
    need(not a & b and not (a|b) & banned, "historical or evaluation overlap")
    return manifests, quotes
