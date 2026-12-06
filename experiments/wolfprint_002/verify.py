"""Independent reader. Never imports launcher, resource policy or shared wire helpers."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

SOURCE = ["workload", "allowed", "spent challenge", "scope", "audience", "expired", "allowed", "state"]
DEST = ["retired epoch", "allowed", "workload", "allowed"]


def require(condition, field):
    if not condition:
        raise ValueError(field)


def load(path):
    return json.loads(Path(path).read_bytes())


def hashobj(obj):
    data = json.dumps(obj, ensure_ascii=True, separators=(",", ":"), sort_keys=True, allow_nan=False)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def signature(key, signature_hex, message):
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
        bytes.fromhex(signature_hex), bytes.fromhex(message))


def signed(key, domain, obj):
    require(set(obj) == {"data", "signature"}, "wire")
    signature(key, obj["signature"], hashobj([domain, obj["data"]]))
    return obj["data"]


def storage(folder, entries, run):
    tip = [0, hashobj(["genesis", run])]
    for index, entry in enumerate(entries, start=1):
        require(entry["data"]["previous"] == tip, "broken journal")
        tip = [index, hashobj(entry)]
    def rows(name, sql):
        path = (folder / name).resolve().as_uri()
        with closing(sqlite3.connect(path + "?mode=ro&immutable=1", uri=True)) as db:
            require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "sqlite integrity")
            return db.execute(sql).fetchall()
    records = rows("journal.db", "SELECT seq,entry FROM events ORDER BY seq")
    require([(i, json.loads(raw)) for i, raw in records] == list(enumerate(entries, 1)), "journal effects")
    require(rows("head.db", "SELECT id,seq,hash FROM head") == [(1, *tip)], "stored head")
    return tip


def audit_stage(stage, run, role, entries, predecessor=None):
    trust = stage["trust"]
    require(stage["run"] == run and stage["role"] == role, "stage identity")
    if run != "local-reproduction":
        require(trust["uid"] != trust["service_uid"] and trust["uid"] != 0 and
                trust["storage_probe"] == ["EACCES"] * 4, "worker principal isolation")
    else:
        require(trust["uid"] == trust["service_uid"] and
                trust["storage_probe"] == ["accessible"] * 4, "local permission control")
    expected = SOURCE if role == "source" else DEST
    require(len(stage["decisions"]) == len(expected), "missing requests")
    tip = [len(entries), hashobj(entries[-1]) if entries else hashobj(["genesis", run])]
    nonces = set()
    for i, (record, verdict) in enumerate(zip(stage["decisions"], expected)):
        d = signed(trust["resource"], "decision", record)
        require(d["reason"] == verdict and d["before"] == tip, "decision")
        retired = verdict == "retired epoch"
        t = predecessor["trust"] if retired else trust
        if retired or verdict == "spent challenge":
            old = (predecessor if retired else stage)["decisions"][1]["data"]
            require(all(d[k] == old[k] for k in ("request", "grant", "attestation", "proof")), "reused proof")
        req = d["request"]
        grant = signed(t["issuer"], "grant", d["grant"])
        peer = signed(t["attestor"], "peer", d["attestation"])
        msg = hashobj(["request", req])
        signature(t["holder"], d["proof"], msg)
        require(req["grant"] == hashobj(d["grant"]) and grant["holder"] == t["holder"] and
                peer["request"] == msg and peer["proof"] == d["proof"], "request binding")
        require(grant["run"] == req["run"] == run and grant["instance"] == "urn:wolfprint:fixture:alpha",
                "run or principal")
        require(grant["host"] == peer["host"] == t["host"] and peer["image"] == t["image"]
                and peer["uid"] == t["uid"], "measurement")
        require((peer["pid"] != t["enrolled_pid"]) == (verdict == "workload"), "live enrollment")
        require(grant["epoch"] == (1 if role == "source" or retired else 2), "epoch")
        require((grant["audience"] != "wolfprint/publications") == (verdict == "audience"), "audience")
        require(grant["expires"] - grant["issued"] == 60, "ttl")
        if not retired:
            require((grant["issued"] <= d["time"] < grant["expires"]) == (verdict != "expired"), "clock")
        require((req["action"] not in grant["scope"]) == (verdict == "scope"), "scope")
        if not retired and verdict != "spent challenge":
            require(req["previous"] == tip and len(bytes.fromhex(req["nonce"])) == 32
                    and req["nonce"] not in nonces, "challenge freshness")
            nonces.add(req["nonce"])
        if verdict == "state":
            require(role == "source" and entries[-1]["data"]["effect"] == "sealed:destination"
                    and req["action"] == "publish", "post-fence publication control")
        if verdict == "retired epoch":
            require(entries[-1]["data"]["effect"] == "sealed:destination"
                    and req["action"] == "publish", "generation advance")
        if verdict == "allowed":
            operation, effect = [
                ("publish", "published:B"), ("handoff", "sealed:destination"),
                ("activate", "active:destination"), ("publish", "published:H")][len(entries)]
            require(req["action"] == operation, "transition")
            event = signed(t["resource"], "event", d["entry"])
            require(event == {"previous": tip, "request": hashobj(req), "time": d["time"],
                              "run": run, "effect": effect}, "protected effect")
            entries.append(d["entry"])
            tip = [len(entries), hashobj(d["entry"])]
        else:
            require(d["entry"] is None, "unapproved effect")
        require(d["after"] == tip, "head after decision")
    sibling, owner = (0, 1) if role == "source" else (2, 3)
    a, b = (stage["decisions"][index]["data"] for index in (sibling, owner))
    require(a["grant"] == b["grant"] and a["request"]["action"] == b["request"]["action"] == "publish"
            and a["before"] == b["before"], "matched credential control")
    return tip


def source(folder, run, origin):
    s = load(folder / "stage.json")
    require(hashobj(s["trust"]) == origin, "source trust pin")
    entries = []
    head = audit_stage(s, run, "source", entries)
    require(storage(folder / "live", entries, run) == head, "source terminal")
    return head, storage(folder / "older", entries[:1], run)


def all_stages(src, wit, dest, run, origin, pin, key):
    head, old = source(src, run, origin)
    s, d = (load(f / "stage.json") for f in (src, dest))
    w = load(wit / "witness.json")
    require(key == w["key"] and hashobj(w["checkpoint"]) == pin, "witness trust pin")
    for cut, tip in (("earlier", old), ("checkpoint", head)):
        require(signed(key, "checkpoint", w[cut]) ==
                {"run": run, "source": origin, "head": tip, "destination": "destination"}, "witness cut")
    keys = [t["trust"][k] for t in (s, d) for k in ("resource", "attestor", "issuer", "holder")]
    require(len(set([key, *keys])) == 9, "role or host key reuse")
    boots = {s["trust"]["host"], w["host"], d["trust"]["host"]}
    if run != "local-reproduction":
        require(len(boots) == 3, "distinct hosted boots")
    entries = [item["data"]["entry"] for item in s["decisions"] if item["data"]["entry"]]
    final = audit_stage(d, run, "destination", entries, s)
    require(storage(dest / "live", entries, run) == final, "destination terminal")
    recovery = load(dest / "recovery.json")
    require(recovery["older_local_tip"] == old and len(recovery["attempts"]) == 4, "recovery scope")
    for attempt, version, why in zip(recovery["attempts"], ("older", "older", "live", "live"),
            ("checkpoint history", "checkpoint pin", "missing checkpoint", "resumed")):
        files = {n: hashlib.sha256((src / version / n).read_bytes()).hexdigest()
                 for n in ("journal.db", "head.db")}
        require(attempt == {"files": files, "outcome": why}, "snapshot or recovery")
    return {"workloads_launched": 4, "decisions": 12, "denied": 8, "committed": len(entries),
            "publications": 2, "recovery_denials": 3, "witnessed_cuts": 2, "distinct_boots": len(boots)}


def main():
    p = argparse.ArgumentParser()
    for arg in ("src", "wit", "dest"):
        p.add_argument("--" + arg, type=Path, required=True)
    for arg in ("run", "origin", "pin", "key"):
        p.add_argument("--" + arg, required=True)
    a = p.parse_args()
    print(json.dumps(all_stages(a.src, a.wit, a.dest, a.run, a.origin, a.pin, a.key), sort_keys=True))


if __name__ == "__main__":
    main()
