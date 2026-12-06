"""Verify the archived trial and exercise fresh role keys, workers and link faults."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import tempfile
from cryptography.exceptions import InvalidSignature
from .verify import verify, inspect, kernel_filter

HERE = Path(__file__).resolve().parent


@contextmanager
def change(path, edit):
    original = path.read_bytes()
    try:
        obj = json.loads(original)
        edit(obj)
        path.write_text(json.dumps(obj))
        yield
    finally:
        path.write_bytes(original)


def controls(folder, pins):
    def refuse(label, trust):
        try:
            verify(folder, trust)
        except (ValueError, InvalidSignature):
            return label
        raise RuntimeError("control accepted: " + label)
    report = [refuse("wrong enrollment pin", dict(pins, primary=pins["uncertain"]))]
    with change(folder/"primary/trial.json", lambda d:d["cases"].pop()):
        report.append(refuse("missing rollback test", pins))
    def swap_peer(d):
        sibling = d["cases"][0]["message"]["packet"]["observation"]["data"]
        sibling["peer"] = d["policy"]["sites"]["source"]["peer"]
    with change(folder/"primary/trial.json", swap_peer):
        report.append(refuse("sibling relabeled as enrolled", pins))
    with change(folder/"primary/trial.json", lambda d:d["overlap"].update(revocation_returned=True)):
        report.append(refuse("false early revocation acknowledgement", pins))
    with change(folder/"uncertain/trial.json", lambda d:d["witness"]["data"]["cuts"].pop()):
        report.append(refuse("omitted durable witness advance", pins))
    current, old = folder/"primary/current", folder/"primary/older"
    current.rename(folder/"held")
    try:
        shutil.copytree(old, current)
        report.append(refuse("coordinated archive rollback", pins))
    finally:
        shutil.rmtree(current)
        (folder/"held").rename(current)
    return report


def classify(data):
    return {name:{k:v for k,v in row.items() if k!="worker_uid_separated"} for name,row in data.items()}


def audit():
    pins = json.loads((HERE/"enrollment.json").read_bytes())
    result = verify(HERE/"evidence", pins)
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/"evidence"
        shutil.copytree(HERE/"evidence", copy)
        rejected = controls(copy,pins)
    expected = json.loads((HERE/"results.json").read_bytes())
    if result != expected["archived"] or rejected != expected["rejected_controls"]:
        raise ValueError("archived claims")
    return classify(result), rejected


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--audit-only", action="store_true")
    args=p.parse_args()
    expected, failures = audit()
    expected_kernel = json.loads((HERE/"kernel_results.json").read_bytes())
    archive = HERE/"kernel_evidence"
    kernel_pin = json.loads((HERE/"kernel_enrollment.json").read_bytes())
    if (inspect(archive, "kernel", kernel_pin) != expected_kernel["trial"] or
            kernel_filter(archive/"network.json") != expected_kernel["transport"]):
        raise ValueError("archived kernel supplement")
    if not args.audit_only:
        from .trial import generate
        from .kernel_trial import generate_kernel
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            generate(root/"evidence", root/"enrollment.json")
            pins = json.loads((root/"enrollment.json").read_bytes())
            fresh = verify(root/"evidence", pins)
            isolated = os.environ.get("GITHUB_ACTIONS")=="true"
            if classify(fresh)!=expected or any(row["worker_uid_separated"]!=isolated for row in fresh.values()):
                raise ValueError("fresh trial or expected UID separation")
            if controls(root/"evidence", pins)!=failures:
                raise ValueError("fresh evidence controls")
            generate_kernel(root/"kernel", root/"kernel_pin.json")
            result = inspect(root/"kernel","kernel",json.loads((root/"kernel_pin.json").read_bytes()))
            if classify({"kernel":result}) != classify({"kernel":expected_kernel["trial"]}) or result["worker_uid_separated"]!=isolated:
                raise ValueError("fresh native results under kernel cut")
            print("Fresh kernel cut:",kernel_filter(root/"kernel/network.json"))
            print("Fresh native trial verified. Separate worker UID:", isolated)
    print(json.dumps({"verified":expected,"controls":failures}, sort_keys=True))


if __name__=="__main__":
    main()
