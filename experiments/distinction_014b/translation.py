"""Independent checked transport of a trusted source binding to the packed code."""
from hashlib import sha256
from experiments.distinction_014a.gate import decode, demand


def transport(program, source_proof, packed):
    demand(program[:1] == b"P" and packed[:1] == b"L", "translation encoding")
    left = decode(program)
    right = decode(packed)
    first = [left.index(i) for i in range(8)]
    demand(source_proof == sha256(program).digest() + bytes(first), "unbound input proof")
    ordered = sorted(range(8), key=first.__getitem__)
    rename = {code: canonical for canonical, code in enumerate(ordered)}
    demand(all(rename[a] == b for a, b in zip(left, right, strict=True)), "invalid translation")
    return sha256(packed).digest() + bytes(sorted(first))
