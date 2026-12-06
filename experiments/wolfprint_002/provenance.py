"""Check the archived provider record and optionally the original Actions ZIP and live API."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

from .verify import load, require

REPO = "Bropdrop/VCE"
ROLES = ["source", "witness", "destination", "audit"]
HERE = Path(__file__).resolve().parent


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{path}"]))


def provider(run_id):
    run = api(f"actions/runs/{run_id}")
    attempt = run["run_attempt"]
    jobs = api(f"actions/runs/{run_id}/attempts/{attempt}/jobs")["jobs"]
    artifacts = api(f"actions/runs/{run_id}/artifacts")["artifacts"]
    artifact, = [a for a in artifacts if a["name"] == f"wolfprint-audit-{attempt}"]
    return {
        "run": {k: run[k] for k in ("id", "run_attempt", "event", "head_sha", "path",
                                     "html_url", "conclusion")},
        "jobs": {j["name"]: {k: j[k] for k in ("id", "runner_id", "labels", "started_at",
                                               "completed_at", "html_url", "conclusion")} for j in jobs},
        "artifact": {k: artifact[k] for k in ("id", "name", "size_in_bytes", "digest")},
    }


def verify_record(record, evidence):
    run, jobs = record["run"], record["jobs"]
    session = f"{REPO}/{run['id']}/{run['run_attempt']}/{run['head_sha']}"
    require(load(evidence / "verified.json")["pins"]["run"] == session, "run binding")
    require(run["conclusion"] == "success" and run["path"] == ".github/workflows/wolfprint-002.yml"
            and run["event"] == "push" and set(jobs) == set(ROLES), "workflow scope")
    require(len({j["runner_id"] for j in jobs.values()}) == 4
            and all(j["conclusion"] == "success" and j["labels"] == ["ubuntu-latest"]
                    and j["runner_id"] > 0 for j in jobs.values()), "host allocation")
    for first, second in zip(ROLES, ROLES[1:]):
        require(jobs[first]["completed_at"] <= jobs[second]["started_at"], "stage order")


def archive_bytes(path, record, evidence):
    raw = path.read_bytes()
    meta = record["artifact"]
    require(len(raw) == meta["size_in_bytes"] and "sha256:" + hashlib.sha256(raw).hexdigest()
            == meta["digest"], "artifact checksum")
    with zipfile.ZipFile(path) as z:
        members = [n for n in z.namelist() if not n.endswith("/")]
        expected = {p.relative_to(evidence).as_posix() for p in evidence.rglob("*") if p.is_file()}
        require(len(members) == len(expected) and set(members) == expected, "artifact scope")
        for name in expected:
            require((evidence / name).read_bytes() == z.read(name), "artifact member " + name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--online", action="store_true")
    parser.add_argument("--zip", type=Path)
    args = parser.parse_args()
    evidence = HERE / "evidence"
    record = load(HERE / "provider.json")
    verify_record(record, evidence)
    if args.online:
        require(provider(record["run"]["id"]) == record, "provider metadata changed")
    if args.zip:
        archive_bytes(args.zip, record, evidence)
    print("Verified hosted run identity, four distinct runner allocations and stage order.")


if __name__ == "__main__":
    main()
