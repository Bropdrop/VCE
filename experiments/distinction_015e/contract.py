"""Frozen wire format, action set and tariff."""
from pathlib import Path
from experiments.distinction_015a.common import ATOMS, grammar, hashof, need, pack, read, write

HERE = Path(__file__).resolve().parent
ARMS = ("bm25", "contrast", "no-buy", "eager", "direct", "wide-direct")
PRICE = 34816
HURDLE = 40000
DISCOUNT = (1000000, 630930, 500000, 430677, 386853, 356207, 333333, 315465, 301030, 289065)


def menu(arm):
    need(arm in ARMS, "unknown alternative")
    base = [[["bm25", 1]]]
    if arm != "bm25":
        base.append([["tfidf", 1]])
    if arm == "wide-direct":
        for expr in grammar()[1:] + [[[a, 1]] for a in ATOMS]:
            if expr not in base:
                base.append(expr)
    return base


def public_panel(ds, packet):
    labels = packet["labels"]
    ordered = sorted(labels, key=lambda q: (hashof(["015E-offer", ds, q]), q))
    offers = []
    for q in ordered:
        if labels[q]:
            d = min(labels[q], key=lambda d: (hashof(["015E-offer", ds, q, d]), d))
            offers.append([q, d])
        if len(offers) == 4:
            break
    hidden = set(map(tuple, offers))
    visible = {q: {d: g for d, g in rows.items() if (q, d) not in hidden} for q, rows in labels.items()}
    return dict(corpus=ds, docs=packet["docs"], queries=packet["queries"], labels=visible,
                offers=sorted(offers))


class Broker:
    def __init__(self, public, labels, bill):
        self.allowed = {tuple(pair): labels[pair[0]][pair[1]] for pair in public["offers"]}
        self.scope = hashof(public)
        self.bill = bill
        self.receipts = []

    def buy(self, pair):
        key = tuple(pair)
        need(key in self.allowed and not self.receipts, "outside offer scope or one-request cap")
        grade = self.allowed[key]
        need(type(grade) is int and 0 <= grade <= 2, "unsupported grade")
        self.bill["assessor_requests"] += 1
        self.bill["grades_delivered"] += 1
        receipt = dict(scope=self.scope, pair=pair, grade=grade)
        self.bill["receipt_bytes"] += len(pack(receipt))
        self.receipts.append(receipt)
        return grade
