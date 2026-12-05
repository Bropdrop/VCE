"""Trusted offline supplier. One target worker process per fleet/recipe."""
import argparse
import hashlib
import json
import secrets
import subprocess
import sys
from pathlib import Path
from experiments.distinction_014a.allocation import allocate, raw_bit
from experiments.distinction_014a.stages import read, write
from experiments.distinction_014a.trial import encode
from .instrument import cold
from .policy import MODES


def prepare(sources):
    return [{mode: cold(mode, panels) for mode in MODES} for panels in sources]


def converse(mode, artifact, targets, journal):
    events = []
    with subprocess.Popen([sys.executable, "-m", "experiments.distinction_014b.worker"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as child:
        try:
            def send(value):
                child.stdin.write(json.dumps(value) + "\n")
                child.stdin.flush()

            send([mode, artifact])
            for j, target in enumerate(targets):
                request = json.loads(child.stdout.readline())
                xs = request["xs"]
                if request["job"] != j or len(xs) > 256 or any(type(x) != int or not 0 <= x < 256 for x in xs):
                    raise ValueError("out-of-scope request")
                # Persist the requested indices before disclosing any answer to this worker.
                journal.write(encode(request))
                journal.flush()
                answers = [raw_bit(target, x) for x in xs]
                send(answers)
                submission = json.loads(child.stdout.readline())
                events.append(dict(request=request, answers=answers, submission=submission))
            child.stdin.close()
            if child.stdout.read() or child.wait() != 0:
                raise ValueError("worker failed")
        finally:
            if child.poll() is None:
                child.kill()
    return events


def run(starts, private, log):
    return [{mode: converse(mode, start[mode]["active"], fleet["target"], log) for mode in MODES}
            for start, fleet in zip(starts, private, strict=True)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=("allocate","prepare","submit"))
    parser.add_argument("public", type=Path)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    if args.phase == "allocate":
        seed = secrets.token_hex(32)
        private, commitments = allocate(seed)
        args.input.mkdir(mode=0o700, exist_ok=False)
        write(args.input, "opening", dict(seed=seed, fleets=private))
        write(args.input, "sources", [p["source"] for p in private])
        write(args.public, "commitments", commitments)
    elif args.phase == "prepare":
        write(args.public, "starts", prepare(read(args.input, "sources")))
    else:
        with (args.input/"request-journal.jsonl").open("xb") as log:
            runs = run(read(args.public, "starts"), read(args.input, "opening")["fleets"], log)
        write(args.public, "runs", runs)
        write(args.public, "journal_digest", hashlib.sha256((args.input/"request-journal.jsonl").read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
