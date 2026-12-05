"""Record a real paid point forecast; specialize the trace using integer inequalities."""
from experiments.distinction_014c.forecast import quotes

ACTIONS = ("wait", "harvest", "buy")


def episode(h, p, j):
    trace = []

    def visit(pos, times):
        costs = quotes(h, p, pos, pos, bool(pos), times)
        stop = next((k for k in (3, 4) if pos < k < h), h)
        if stop < h:
            block = sum(12700*(min(t, stop)-pos) + 5000*(t <= stop) for t in times)
            costs["harvest"] = 35*block + visit(stop, [t for t in times if t > stop])
        values = [costs[a] for a in ACTIONS]
        trace.append((pos, len(times), values))
        return min(values)

    visit(j, [t for t in (3, 4, 11) if t > j])
    return trace


def specialize(h, p, j, trace):
    lo, hi, continuation = 16, 112, 0
    choices = []
    for pos, count, values in trace:
        slopes = (0, continuation, count*256*(67 if pos else 105))
        winner = values.index(min(values))
        for rival, cost in enumerate(values):
            gap = cost-values[winner]-int(rival < winner)
            gradient = slopes[rival]-slopes[winner]
            if gradient > 0:
                lo = max(lo, p-gap//gradient)
            elif gradient < 0:
                hi = min(hi, p+gap//(-gradient))
        choices.append(winner)
        continuation = slopes[winner]
    if not lo <= p <= hi:
        raise ValueError("observed price lost")
    return bytes((h, j, lo, hi, choices[-1])), choices
