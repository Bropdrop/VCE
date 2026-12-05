"""Price the option of another decision after the next block of certified work."""
from .forecast import choose, quotes, scenarios


def tree(h,price,j,retained,six,times):
    scores = quotes(h,price,j,retained,six,times)
    stop = next((k for k in (3,4) if j < k < h), h)
    if stop < h and retained == j:
        unresolved = [t for t in times if t > stop]
        probe = 35 * sum(12700*(min(t,stop)-j) + 5000*(t<=stop) for t in times)
        if unresolved:
            later = tree(h,price,stop,stop,True,unresolved)
            probe += min(later.values())
        scores["harvest"] = probe
    return scores


def decide(h,price,j,retained,six):
    times = scenarios(j,retained)
    scores = tree(h,price,j,retained,six,times)
    return choose(scores), times, scores
