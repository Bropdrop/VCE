"""Evaluator's development tickets. Prices and order use separate domains."""
from hashlib import sha256

MIX = {"local": (9, 1, 1, 1, 1, 2, 1), "relay": (3, 6, 2, 1, 1, 2, 1)}
MODES = ("nominal", "low", "high", "transient", "service-only", "changed-image", "revision")


def blocks(seed, count):
    raw = bytes.fromhex(seed)
    for block in range(count):
        tickets = []
        for channel, weights in MIX.items():
            names = [name for name, weight in zip(MODES, weights, strict=True) for _ in range(weight)]
            for i, mode in enumerate(names):
                tag = f"{block}/{channel}/{i}".encode()
                price = 16 + int.from_bytes(sha256(raw+b"price/"+tag).digest(), "big") % 97
                tickets.append((sha256(raw+b"order/"+tag).digest(), (channel, price, mode)))
        yield [row for _, row in sorted(tickets)]
