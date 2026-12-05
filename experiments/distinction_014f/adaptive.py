"""Process-local, version-scoped interval library; only certified rules can enter."""
from tracefit import ACTIONS, episode, specialize
from proof import certify


class Library:
    def __init__(self, reset=False):
        self.reset = reset
        self.rules = []
        self.recent = []
        self.events = []
        self.remaining = 0

    def begin(self, remaining):
        self.remaining = remaining
        self.events = []
        if self.reset:
            self.rules.clear()

    def size(self):
        return 5*len(self.rules)+3*len(self.recent)

    def answer(self, h, p, j):
        for rule in self.rules:
            rh, rj, lo, hi, act = rule
            if h == rh and j == rj and lo <= p <= hi:
                self.events.append(dict(j=j,kind="hit",rule=rule.hex()))
                break
        else:
            trace = episode(h,p,j)
            rule, choices = specialize(h,p,j,trace)
            _, _, lo, hi, act = rule
            matches = sum(a==h and b==j and lo<=q<=hi for a,b,q in self.recent)
            uses = self.remaining*matches//8
            value = uses*24*len(trace)
            cost = 90*len(trace)+10+5*self.remaining
            if len(self.rules)>=24 or self.remaining*24*len(trace)<=cost:
                kind = "decline"
            elif not matches or value<=cost:
                kind = "defer"
            else:
                self.rules.append(certify(rule,p,choices))
                kind = "install"
            self.events.append(dict(j=j,kind=kind,rule=rule.hex(),trace=trace,
                                    matches=matches,uses=uses,value=value,cost=cost))
        self.recent.append(bytes((h,j,p)))
        if len(self.recent)>8:
            self.recent.pop(0)
        return ACTIONS[act]
