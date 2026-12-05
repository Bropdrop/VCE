"""Enumerate bounded candidate programs after the arm's vocabulary has been fixed."""
from itertools import permutations
from vce.contract import encode
from .machine import word_ticks


def anf(table):
    bits = [table>>i&1 for i in range(16)]
    for b in (1,2,4,8):
        for x in range(16):
            if x&b:
                bits[x] ^= bits[x^b]
    return [x for x in range(16) if bits[x]]


def options(table, bodies, raw_only=False):
    yield ["raw",table]
    if raw_only:
        return
    terms = anf(table)
    yield ["flat",terms]
    for i in range(4):
        bit = 1<<i
        yield ["split",i,[t for t in terms if not t&bit],[t^bit for t in terms if t&bit]]
    for src, body in bodies.items():
        for wires in permutations(range(4)):
            mapped = [sum(1<<wires[i] for i in range(3) if m>>i&1) for m in body]
            for gated in (False,True):
                gate = 1<<wires[3] if gated else 0
                rest = sorted(set(terms).symmetric_difference(t|gate for t in mapped))
                yield ["call",src,list(wires),gated,rest]


def compile_meter(table, bodies, horizons, raw_only=False):
    """Quote every candidate at all requested horizons in a single traversal."""
    winners = {}
    count = work = 0
    for p in options(table,bodies,raw_only):
        size = len(encode(p))
        tick = word_ticks(p,bodies)
        count += 1
        work += 16+size+len(horizons)*4
        for h in horizons:
            price = size+18*tick+2*h*tick
            if h not in winners or price<winners[h][0]:
                winners[h] = (price,p,tick,size)
    return count,work,winners
