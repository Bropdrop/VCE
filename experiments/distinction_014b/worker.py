"""Individual investigator protocol. Start state, requests and responses use JSON lines."""
import hashlib
import json
import sys
from collections import Counter
from . import policy
from .instrument import finish_bill, measured, size, unwire, wire


def jobs(mode, start):
    init = Counter()
    worker = measured(init, policy.Worker, mode, unwire(start))
    for j in range(17):
        bill = init if j == 0 else Counter()
        artifact, xs = measured(bill, worker.request, j)
        ys = yield dict(job=j, artifact=wire(artifact), xs=xs)
        prior, prev_pending = worker.active, len(worker.pending)
        result, answers = measured(bill, worker.complete, j, artifact, xs, ys)
        installed = size(worker.active) if worker.active != prior else 0
        finish_bill(bill, mode, len(xs), j, installed, len(worker.pending), prev_pending,
                    len(result), worker.active)
        yield dict(result=result.hex(), service=hashlib.sha256(answers).hexdigest(), served=len(answers),
                   active_after=wire(worker.active), history_bytes=len(worker.pending), bill=dict(bill))


def main():
    mode, initial = json.loads(input())
    protocol = jobs(mode, initial)
    for request in protocol:
        print(json.dumps(request), flush=True)
        outcome = protocol.send(json.loads(input()))
        print(json.dumps(outcome), flush=True)


if __name__ == "__main__":
    main()
