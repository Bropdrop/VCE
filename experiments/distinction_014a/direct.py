"""Interpolate every class indicator in parallel and compile any balanced split."""
from .machine import select, splits


def construct(ids):
    coefficients = [1 << c for c in ids]
    for bit in range(8):
        for mask in range(256):
            if mask & (1 << bit):
                coefficients[mask] ^= coefficients[mask ^ (1 << bit)]
    candidates = {}
    for split in splits():
        terms = [i for i, coefficient in enumerate(coefficients)
                 if (split & coefficient).bit_count() & 1]
        if all(term.bit_count() <= 2 for term in terms):
            candidates[split] = terms
    return select(candidates, ids)
