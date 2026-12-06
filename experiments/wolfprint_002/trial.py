"""Run a source, external witness or destination stage. Only public files cross jobs."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from . import verify
from .resource import AUDIENCE, INSTANCE, TTL, Resource, current, database, genesis, recover
from .wire import digest, keygen, pub, read, save, sign

HERE = Path(__file__).resolve().parent


def output(**values):
    if path := os.environ.get("GITHUB_OUTPUT"):
        with open(path, "a") as stream:
            for key, value in values.items():
                print(f"{key}={value}", file=stream)
    print(json.dumps(values, sort_keys=True))


def context():
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return "/".join(os.environ[k] for k in
                        ("GITHUB_REPOSITORY", "GITHUB_RUN_ID", "GITHUB_RUN_ATTEMPT", "GITHUB_SHA"))
    return "local-reproduction"


def machine(run):
    return digest([run, Path("/proc/sys/kernel/random/boot_id").read_text().strip()])


@contextmanager
def launcher(run, folder):
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        os.chmod(tmp, 0o711)
        binary = str(Path(tmp) / "worker")
        subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", str(HERE / "worker.c"),
                        "-lcrypto", "-o", binary], check=True)
        service_uid = os.getuid()
        hosted = run != "local-reproduction"
        command = (["sudo", "-n", "--"] if hosted else []) + [
            sys.executable, "-m", "experiments.wolfprint_002.attest", binary, machine(run),
            str(folder.resolve()), str(service_uid), "isolated" if hosted else "local"]
        with subprocess.Popen(command,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                              env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"}) as child:
            try:
                registration = json.loads(child.stdout.readline())
                def respond(who, req):
                    print(json.dumps({"worker": who, "request": req}), file=child.stdin, flush=True)
                    return json.loads(child.stdout.readline())
                yield registration, respond
            finally:
                child.stdin.close()
                if child.wait(timeout=15):
                    raise RuntimeError("attestor exited unsuccessfully")


def run_stage(role, folder, run, tip, origin=None):
    issuer, resource_key = keygen(), keygen()
    resource_dir = folder / "live"
    resource_dir.chmod(0o700)
    with launcher(run, resource_dir) as (registration, respond):
        trust = dict(registration, issuer=pub(issuer), resource=pub(resource_key))
        resource = Resource(folder / "live", run, role, trust, resource_key, tip,
                            origin["trust"]["issuer"] if origin else None)
        decisions = []
        def grant(scope, audience=AUDIENCE, offset=0):
            issued = int(time.time()) + offset
            return sign(issuer, "grant", {"run": run, "instance": INSTANCE, "host": trust["host"],
                                          "epoch": 1 if role == "source" else 2, "holder": trust["holder"],
                                          "audience": audience, "scope": scope, "issued": issued,
                                          "expires": issued + TTL})
        def try_request(who, token, action):
            req = resource.challenge(token, action)
            proof = respond(who, req)
            decisions.append(resource.decide(token, req, proof))
            return req, proof
        publish = grant(["publish"])
        if role == "source":
            try_request("sibling", publish, "publish")
            first, proof = try_request("enrolled", publish, "publish")
            shutil.copytree(resource.folder, folder / "older")
            decisions.append(resource.decide(publish, first, proof))
            try_request("enrolled", publish, "handoff")
            try_request("enrolled", grant(["handoff"], audience="other-resource"), "handoff")
            try_request("enrolled", grant(["handoff"], offset=-TTL), "handoff")
            try_request("enrolled", grant(["handoff"]), "handoff")
            try_request("enrolled", publish, "publish")
        else:
            old = origin["decisions"][1]["data"]
            decisions.append(resource.decide(old["grant"], old["request"],
                                             {k: old[k] for k in ("attestation", "proof")}))
            try_request("enrolled", grant(["activate"]), "activate")
            try_request("sibling", publish, "publish")
            try_request("enrolled", publish, "publish")
        result = {"run": run, "role": role, "trust": trust, "decisions": decisions}
        save(folder / "stage.json", result)
        return result


def run_source(out):
    run = context()
    live = out / "live"
    live.mkdir(parents=True)
    tip = genesis(run)
    with database(live, create=True) as db:
        db.execute("INSERT INTO local.head VALUES(1,?,?)", tuple(tip))
    report = run_stage("source", out, run, tip)
    origin = digest(report["trust"])
    verify.source(out, run, origin)
    output(origin=origin)


def run_witness(out, src, origin):
    run = context()
    out.mkdir(parents=True)
    head, old = verify.source(src, run, origin)
    witness = keygen()
    def seal(tip):
        return sign(witness, "checkpoint", {"run": run, "source": origin,
                                            "destination": "destination", "head": tip})
    earlier, final = seal(old), seal(head)
    record = {"checkpoint": final, "earlier": earlier, "host": machine(run), "key": pub(witness)}
    save(out / "witness.json", record)
    output(witness_key=pub(witness), pin=digest(final))


def files(folder):
    return {name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
            for name in ("journal.db", "head.db")}


def run_destination(out, src, wit, origin, pin, witness_key):
    run = context()
    source_report = read(src / "stage.json")
    if digest(source_report["trust"]) != origin:
        raise ValueError("source anchor")
    record = read(wit / "witness.json")
    if run != "local-reproduction" and len({machine(run), record["host"], source_report["trust"]["host"]}) != 3:
        raise ValueError("distinct VM boots required")
    out.mkdir(parents=True)
    live = out / "live"
    attempts = []
    def attempt(cp, expected):
        snapshot = files(live)
        try:
            tip = recover(live, run, cp, pin, witness_key, origin)
            outcome = "resumed"
        except ValueError as exc:
            outcome = str(exc)
            tip = None
        if files(live) != snapshot or outcome != expected:
            raise RuntimeError(f"recovery {outcome}, expected {expected}, or recovery mutated storage")
        attempts.append({"files": snapshot, "outcome": outcome})
        return tip
    shutil.copytree(src / "older", live)
    with database(live) as db:
        old_tip = current(db, run)
    attempt(record["checkpoint"], "checkpoint history")
    attempt(record["earlier"], "checkpoint pin")
    shutil.rmtree(live)
    shutil.copytree(src / "live", live)
    attempt(None, "missing checkpoint")
    tip = attempt(record["checkpoint"], "resumed")
    save(out / "recovery.json", {"attempts": attempts, "older_local_tip": old_tip})
    run_stage("destination", out, run, tip, source_report)
    output(report=verify.all_stages(src, wit, out, run, origin, pin, witness_key))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=("source", "witness", "destination"))
    for flag in ("out", "src", "wit"):
        parser.add_argument("--" + flag, type=Path, required=flag == "out")
    for flag in ("origin", "pin", "witness-key"):
        parser.add_argument("--" + flag)
    args = parser.parse_args()
    if args.role == "source":
        run_source(args.out)
    elif args.role == "witness":
        run_witness(args.out, args.src, args.origin)
    else:
        run_destination(args.out, args.src, args.wit, args.origin, args.pin, args.witness_key)


if __name__ == "__main__":
    main()
