"""Check committed evidence, then repeat the campaign with new keys and processes."""
import argparse
import gzip
import json
import os
from pathlib import Path
import shutil
import tempfile

from cryptography.exceptions import InvalidSignature
from .model import check
from .verify import verify

HERE = Path(__file__).resolve().parent


def controls(evidence, pin):
    rejected = []
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)/"records"
        shutil.copytree(evidence, work)
        path = work/"transcript.json.gz"
        original = path.read_bytes()

        def refuse(name, enrollment):
            try:
                verify(work, enrollment)
            except (ValueError, InvalidSignature):
                rejected.append(name)
            else:
                raise RuntimeError("checker accepted changed evidence: " + name)

        refuse("different enrollment root", dict(pin, policy="00"*32))

        def change(name, mutate):
            data = json.loads(gzip.decompress(original))
            mutate(data)
            path.write_bytes(gzip.compress(json.dumps(data).encode(), mtime=0))
            refuse(name, pin)
            path.write_bytes(original)

        def case(data, label):
            return next(row for row in data["cases"] if row["label"] == label)

        change("omitted rollback case", lambda d: d["cases"].remove(case(d,"sealed-rollback")))
        change("cancelled publication relabeled", lambda d:
               case(d,"cancel-late-prepare")["result"]["diagnostic"]["data"]["result"].update(outcome="PUBLISHED"))
        change("duplicate terminal record", lambda d:
               d["history"]["data"]["decisions"].append(d["history"]["data"]["decisions"][0]))
        change("changed protected output", lambda d:
               case(d,"recover-published-receipt")["result"]["diagnostic"]["data"]["result"]["publication"].update(value="H"))
        change("substituted private checkpoint", lambda d:
               case(d,"terminal")["native"].update(signature=d["cases"][0]["native"]["signature"]))
        change("different delayed request", lambda d:
               d["delayed"].update({"late-finish": d["delayed"]["old-prepare"]}))
        change("lost reply erased", lambda d:
               case(d,"terminal-reply-lost")["calls"][-1].update(mode="normal"))
        change("stale response replaced by an unrelated receipt", lambda d:
               case(d,"stale-status")["calls"][-1].update(delivered=d["history"]))
        shutil.rmtree(work/"current")
        shutil.copytree(work/"older", work/"current")
        refuse("coordinated rollback of both native archive files", pin)
    return rejected


def report(evidence, pin):
    return dict(archive=verify(evidence, pin), model=check(), rejected_controls=controls(evidence, pin))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    archived = report(HERE/"evidence", json.loads((HERE/"enrollment.json").read_bytes()))
    if archived != json.loads((HERE/"results.json").read_bytes()):
        raise ValueError("committed results disagree with independent replay")
    if not args.audit_only:
        from .trial import run
        with tempfile.TemporaryDirectory() as private:
            root = Path(private)
            run(root/"records", root/"pin.json")
            fresh = report(root/"records", json.loads((root/"pin.json").read_bytes()))
            separate = os.environ.get("GITHUB_ACTIONS") == "true"
            expected = dict(archived, archive=dict(archived["archive"], worker_uid_separated=separate))
            if fresh != expected:
                raise ValueError(f"fresh results differ: {fresh}")
            print("Fresh trial verified. Worker and resource have separate UIDs:", separate)
    print(json.dumps(archived, sort_keys=True))


if __name__ == "__main__":
    main()
