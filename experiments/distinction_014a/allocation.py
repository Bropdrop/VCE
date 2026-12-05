"""Evaluator-only allocation. Never imported by the deployment algorithms."""
import hashlib
import json


def draw(seed, address, size):
    return hashlib.shake_256(bytes.fromhex(seed) + b"/" + address.encode()).digest(size)


def seal(seed, address, vector):
    salt = draw(seed, "salt/" + address, 32)
    return hashlib.sha256(salt + bytes.fromhex(vector)).hexdigest()


def allocate(seed):
    private, commitments = [], []
    for fleet in range(4):
        key = str(fleet) + "/"
        ops = draw(seed, key + "mix", 144)
        classes = []
        for x in range(256):
            bits = [(x >> i) & 1 for i in range(8)]
            for i in range(0, len(ops), 3):
                a, b = ops[i] % 8, ops[i + 1] % 7
                b += b >= a
                if ops[i + 2] & 1:
                    bits[a] ^= bits[b]
                else:
                    bits[a], bits[b] = bits[b], bits[a]
            if fleet % 2:
                bits[0] ^= bits[3] & bits[4]
            classes.append(bits[0] + 2 * bits[1] + 4 * bits[2])
        order = sorted(range(1, 255), key=lambda m: (draw(seed, key + str(m), 32), m))
        maps = []
        for m in order:
            if 255 - m not in maps:
                maps.append(m)
            if len(maps) == 28:
                break
        tables = [sum(((m >> c) & 1) << x for x, c in enumerate(classes)) for m in maps]
        nonrep = next(x for x, c in enumerate(classes) if classes.index(c) != x)
        tables.append(tables[12] ^ (1 << nonrep))
        vectors = [v.to_bytes(32, "little").hex() for v in tables]
        private.append(dict(source=vectors[:12], target=vectors[12:]))
        commitments.append([seal(seed, key + str(j), v) for j, v in enumerate(vectors)])
    return private, commitments


def disclose(plans, private):
    """Trusted oracle. Run outside the investigator process after plan freeze."""
    return [{arm: [[raw_bit(private[f]["target"][j], x) for x in plan["xs"]]
                   for j, plan in enumerate(state["plans"])]
             for arm, state in fleet.items()} for f, fleet in enumerate(plans)]


def raw_bit(hexvector, x):
    return (bytes.fromhex(hexvector)[x // 8] >> (x % 8)) & 1
