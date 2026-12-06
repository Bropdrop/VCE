"""Construct and qualify the compact output validator from the published contract."""
from experiments.distinction_014i.reference import answer


def qualify():
    actions = [answer("A", "deep", 8, p, 0, True, False) for p in range(16, 113)]
    cut = 16 + actions.index("harvest")
    for price, action in enumerate(actions, 16):
        if action != ("buy" if price < cut else "harvest"):
            raise ValueError("single interval outside language")
    return cut


def refuses(cut, price, action):
    return action != ("B" if price < cut else "H")
