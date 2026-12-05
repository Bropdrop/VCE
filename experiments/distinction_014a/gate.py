"""Independent deployment checker; only purchased source panels and target receipts."""
from hashlib import sha256


def demand(condition, message):
    if not condition:
        raise ValueError(message)


def decode(blob):
    if blob == b"R":
        return list(range(256))
    if blob.startswith(b"L"):
        demand(len(blob) == 97, "packed length")
        integer = int.from_bytes(blob[1:], "little")
        return [(integer >> (3 * i)) % 8 for i in range(256)]
    demand(blob.startswith(b"P"), "illegal ISA")
    words = [0] * 256
    cursor = 1
    for bit in [1, 2, 4]:
        demand(cursor < len(blob), "truncated polynomial")
        end = cursor + 1 + blob[cursor]
        terms = blob[cursor + 1:end]
        demand(end <= len(blob) and list(terms) == sorted(set(terms)), "term encoding")
        for mask in terms:
            demand(0 < mask < 256 and mask.bit_count() <= 2, "grammar")
            for x in range(256):
                if mask | x == x:
                    words[x] ^= bit
        cursor = end
    demand(cursor == len(blob), "trailing data")
    return words


def source(blob, panels):
    words = decode(blob)
    mapping = {}
    for x, label in enumerate(words):
        sig = tuple((row[x >> 3] >> (x & 7)) % 2 for row in panels)
        demand(mapping.setdefault(label, sig) == sig, "source mismatch")
    demand(len(mapping) == len(set(mapping.values())) == 8, "unproved partition")


    return sha256(blob).digest() + bytes(words.index(i) for i in range(8))


def release(blob, proof, readout, xs, ys, promised):
    demand(promised or blob == b"R", "unrestricted target")
    if blob == b"R":
        representatives = range(256)
    else:
        demand(len(proof) == 40 and proof[:32] == sha256(blob).digest(), "unbound source proof")
        representatives = proof[32:]
    size = 256 if blob == b"R" else 8
    demand(len(readout) * 8 == size and len(xs) == len(ys) == size, "incomplete release")
    demand(set(xs) == set(representatives), "incomplete coverage")
    for x, y in zip(xs, ys):
        i = representatives.index(x)
        demand(y in (0, 1) and ((readout[i >> 3] >> (i % 8)) & 1) == y, "receipt mismatch")
