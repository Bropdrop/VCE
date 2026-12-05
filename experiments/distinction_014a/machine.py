"""Deployed common signature reader, packed and polynomial ISA, target fitter and VM."""
from itertools import combinations

RAW = b"R"


def read_panel(signatures, table, index):
    for x in range(256):
        signatures[x] |= ((table[x // 8] >> (x % 8)) & 1) << index
    return len(set(signatures))


def classify(signatures):
    names = {}
    ids = []
    for signature in signatures:
        ids.append(names.setdefault(signature, len(names)))
    return ids


def pack_quotient(ids):
    packed = 0
    for x, value in enumerate(ids):
        packed |= value << (3 * x)
    return b"L" + packed.to_bytes(96, "little")


def splits():
    return [sum(1 << i for i in group) for group in combinations(range(1, 8), 4)]


def select(candidates, ids):
    # Tie break by sorted class masks. The label assigned to a class is unconstrained.
    best = None
    for triple in combinations(sorted(candidates), 3):
        size = sum(len(candidates[m]) for m in triple)
        if best is not None and (size, triple) >= best:
            continue
        codes = {sum(((m >> c) & 1) << i for i, m in enumerate(triple)) for c in range(8)}
        if len(codes) == 8:
            best = size, triple
    if best is None:
        return pack_quotient(ids)
    out = bytearray(b"P")
    for mask in best[1]:
        terms = candidates[mask]
        out.extend([len(terms), *terms])
    return bytes(out)


def code(artifact, x):
    if artifact[:1] == b"L":
        pos = 3 * x
        word = int.from_bytes(artifact[1 + pos // 8:3 + pos // 8], "little")
        return (word >> (pos % 8)) & 7
    pos = 1
    label = 0
    for bit in range(3):
        length = artifact[pos]
        pos += 1
        for term in artifact[pos:pos + length]:
            label ^= ((x & term) == term) << bit
        pos += length
    return label


def fit(artifact, xs, answers):
    result = 0
    for x, answer in zip(xs, answers, strict=True):
        idx = x if artifact == RAW else code(artifact, x)
        result |= answer << idx
    return result.to_bytes(32 if artifact == RAW else 1, "little")


def predict(artifact, readout, x):
    idx = x if artifact == RAW else code(artifact, x)
    return (readout[idx // 8] >> (idx % 8)) & 1


def service(artifact, readout, job):
    count = (8, 64, 512, 64)[job % 4]
    answers = bytearray()
    for i in range(count):
        answers.append(predict(artifact, readout, (73 * i + 19 * job) % 256))
    return bytes(answers)


def rebuild(panels):
    signatures = [0] * 256
    for i, panel in enumerate(panels):
        read_panel(signatures, panel, i)
    return pack_quotient(classify(signatures))
