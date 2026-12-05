"""Capacity-matched point cache. No interval constructor or verifier in this image."""
from experiments.distinction_014c.planning import decide


class PointCache:
    def __init__(self):
        self.rules = {}
        self.events = []

    def begin(self, remaining):
        self.events = []

    def size(self):
        return 4*len(self.rules)

    def answer(self, h, p, j):
        key = bytes((h,j,p))
        if key in self.rules:
            kind = "hit"
        else:
            if len(self.rules)==24:
                del self.rules[next(iter(self.rules))]
            self.rules[key] = decide(h,p,j,j,bool(j))[0]
            kind = "install"
        self.events.append(dict(j=j,kind=kind))
        return self.rules[key]
