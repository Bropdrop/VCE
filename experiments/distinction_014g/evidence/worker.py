"""Shared prior and direct open-loop forecasts, in 1/35 tick units summed over scenarios."""
TIMES = (3, 4, 11)


def scenarios(j, retained):
    return [t for t in TIMES if retained != j or t > j]


def quotes(h, price, j, retained, six, times):
    count = len(times)
    wait = 35 * 12000 * (h-j) * count
    panels35 = 67 if six else 105
    buy = count * (35*5000 + panels35*(256*price+32))
    if retained != j:
        harvest = wait + 35*700*(h-j)*count
    else:
        harvest = 35 * sum(12700*(min(t,h)-j) + 5000*(t<=h) for t in times)
    return {"wait":wait, "harvest":harvest, "buy":buy}


def choose(scores):
    return min(("wait","harvest","buy"), key=scores.__getitem__)


def direct(h,price,j,retained,six):
    times = scenarios(j,retained)
    scores = quotes(h,price,j,retained,six,times)
    return choose(scores), times, scores

"""Record a real paid point forecast; specialize the trace using integer inequalities."""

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

"""Independent installation checker. No learner, quote or planner imports."""
def choices_at(h, j, price):
    checkpoints = [s for s in (0,3,4) if j <= s < h]
    later, value = h, 0
    choices = []
    for s in reversed(checkpoints):
        compatible = [t for t in (3,4,11) if t > s]
        raw = len(compatible)*420000*(h-s)
        buy = len(compatible)*(175000+(67 if s else 105)*(256*price+32))
        harvest = value
        for t in compatible:
            harvest += 444500*(min(t,later)-s)
            if t <= later:
                harvest += 175000
        scores = (raw,harvest,buy)
        value = min(scores)
        choices.append(scores.index(value))
        later = s
    return choices


def certify(rule, anchor, choices):
    if type(rule) is not bytes or len(rule) != 5:
        raise ValueError("rule encoding")
    h, j, lo, hi, action = rule
    if (h not in (2,8,16) or j not in (0,3,4) or j >= h or type(anchor) is not int
            or not 16 <= lo <= anchor <= hi <= 112 or not choices or action != choices[-1]):
        raise ValueError("rule scope")
    for price in (lo, hi):
        if choices_at(h,j,price) != choices:
            raise ValueError("endpoint proof")
    return rule

def solve(h,p,j):
    trace = episode(h,p,j)
    rule,choices = specialize(h,p,j,trace)
    return certify(rule,p,choices)


def main():
    import sys
    lines = 0
    def count(frame,event,arg):
        nonlocal lines
        if event=="call" and frame.f_code.co_filename!=__file__:
            return None
        if event=="line":
            lines += 1
        return count
    h,p,j = map(int,sys.argv[1:])
    sys.settrace(count)
    try:
        result = solve(h,p,j)
    finally:
        sys.settrace(None)
    sys.stdout.buffer.write(result+lines.to_bytes(4,"big"))


if __name__=="__main__":
    main()
