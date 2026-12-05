"""Construct a compact interval program from public semantics, without device observations."""
from experiments.distinction_014c import forecast,planning
from vce.acquisition import PLANNER_BYTES

STATES = [(h,j) for h in (2,8,16) for j in (0,3,4) if j<h]


def flags(h,p,j):
    if not any(j<k<h for k in (3,4)):
        return 0
    shallow,times,_ = forecast.direct(h,p,j,j,j!=0)
    deep,_,scores = planning.decide(h,p,j,j,j!=0)
    if deep == shallow:
        return 0
    if deep != "harvest":
        raise ValueError("unsupported change of action")
    gain = scores[shallow]-scores[deep]
    units = 35*len(times)
    cold = 256+2*PLANNER_BYTES+1+(h-j+1)*((PLANNER_BYTES+7)//8)
    return 1 + 2*(gain > units*cold) + 4*(gain > units*256)


def synthesize():
    # Merge adjacent equal decisions, then share identical intervals across states.
    intervals = {}
    for i,(h,j) in enumerate(STATES):
        previous,lo = 0,16
        for p in range(16,114):
            value = flags(h,p,j) if p<=112 else 0
            if value != previous:
                if previous:
                    key = lo,p-1,previous
                    intervals[key] = intervals.get(key,0) | (1<<i)
                lo,previous = p,value
    code = bytearray(b"VDR1")
    for (lo,hi,f),mask in sorted(intervals.items()):
        code.extend((mask,lo,hi,f))
    return bytes(code)
