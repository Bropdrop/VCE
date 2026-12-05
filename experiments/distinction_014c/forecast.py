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
