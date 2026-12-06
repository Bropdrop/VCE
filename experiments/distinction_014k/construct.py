"""Construct public forecast bands and determine reusable verifier coverage."""
from itertools import groupby
from experiments.distinction_014i.reference import answer
from experiments.distinction_014j.exact import refuses

LETTERS = {"wait":"W", "harvest":"H", "buy":"B"}


def forecast(version, horizon, price):
    return LETTERS[answer(version, "deep", horizon, price, 0, True, False)]


def threshold(version):
    values = [forecast(version,8,p) for p in range(16,113)]
    cut = 16 + values.index("H")
    if any(refuses(cut,p,a) for p,a in enumerate(values,16)):
        raise ValueError("threshold is unsound")
    return cut


def bands(actions):
    end = 15
    result = []
    for action, group in groupby(actions):
        end += sum(1 for _ in group)
        result.append((end, action))
    return result


def propose(arm, version, horizons, cut):
    rows, certificates = {}, {}
    for h in horizons:
        target = [forecast(version,h,p) for p in range(16,113)]
        if arm == "direct":
            rows[h] = bands(target)
            continue
        recovered = []
        first = None
        hits = 0
        for p,y in enumerate(target,16):
            allowed = [a for a in "BHW" if not refuses(cut,p,a)]
            if allowed == [y]:
                hits += 1
            elif first is None:
                first = [h,p,allowed,y]
            recovered.append(allowed)
        certificates[h] = dict(matches=hits, first=first)
        if first is None:
            rows[h] = bands([a for a, in recovered])
    return rows, certificates
