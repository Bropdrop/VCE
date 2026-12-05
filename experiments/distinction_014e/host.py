"""Standalone fleet controller. Run the image with HORIZON PRICE [--first]."""
import argparse
from hashlib import sha256
import json
from selected import create
from experiments.distinction_014b.policy import RAW


def controller(horizon, price):
    if type(horizon) is not int or horizon not in (2, 8, 16):
        raise ValueError("unsupported horizon")
    if type(price) is not int or not 16 <= price <= 112:
        raise ValueError("unsupported price")
    return create(horizon, price)


def emit(message):
    print(json.dumps(message, separators=(",", ":")), flush=True)


def observe(**request):
    emit(request)
    return json.loads(input())


def run(horizon, price, first=False):
    agent = controller(horizon, price)
    sources = 0
    for job in range(horizon + 1):
        decision = agent.decide(job)
        action = decision["action"] if decision else None
        if first:
            emit({"action": action})
            return
        if action == "buy":
            while agent.active == RAW:
                if sources >= 3:
                    raise ValueError("source observation cap")
                panel = observe(kind="source", job=job, index=sources, action=action)
                agent.acquire(bytes.fromhex(panel))
                sources += 1
        artifact, xs = agent.request(job)
        answers = observe(kind="target", job=job, action=action, xs=xs,
                          artifact=[part.hex() for part in artifact])
        readout, served = agent.release(job, artifact, xs, answers)
        emit(dict(kind="release", job=job, readout=readout.hex(), served=len(served),
                  service=sha256(served).hexdigest(), pending=len(agent.pending),
                  active=[part.hex() for part in agent.active]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("horizon", type=int)
    parser.add_argument("price", type=int)
    parser.add_argument("--first", action="store_true", help="print the initial action and exit")
    args = parser.parse_args()
    run(args.horizon, args.price, args.first)
