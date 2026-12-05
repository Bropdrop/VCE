"""Synthesize invariant polynomial bits by eliminating within-fibre differences."""
from .machine import select


def construct(ids):
    terms = [m for m in range(256) if m.bit_count() <= 2]
    pivots, first = {}, {}
    for x, c in enumerate(ids):
        row = sum(int(x & m == m) << j for j, m in enumerate(terms))
        if c not in first:
            first[c] = row
        delta = row ^ first[c]
        while delta:
            j = delta.bit_length() - 1
            if j not in pivots:
                pivots[j] = delta
                break
            delta ^= pivots[j]
    # At most eight independent solutions: their values on eight fibres determine them.
    free = [j for j in range(len(terms)) if j not in pivots]
    if len(free) > 8:
        raise ValueError("invalid class dimension")
    candidates = {}
    for bits in range(1 << len(free)):
        solution = sum(((bits >> i) & 1) << j for i, j in enumerate(free))
        for j in sorted(pivots):
            solution |= ((solution & pivots[j]).bit_count() % 2) << j
        mask = sum(((solution & row).bit_count() % 2) << c for c, row in first.items())
        if mask % 2 == 0 and mask.bit_count() == 4:
            candidates[mask] = [m for j, m in enumerate(terms) if solution & (1 << j)]
    return select(candidates, ids)
