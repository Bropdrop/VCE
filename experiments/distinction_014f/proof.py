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
