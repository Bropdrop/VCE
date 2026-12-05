"""The only learned state in the serving process is a sequence of certified records."""
from backend import obtain

KEEP = True
rules = bytearray()
ACTIONS = ("wait","harvest","buy")


def dispatch(h,p,j,action,times,scores):
    stop = next((s for s in (3,4) if j<s<h),h)
    if stop==h or action=="harvest":
        reason = "direct"
        return action
    floor = 35*sum(12700*(min(t,stop)-j)+5000*(t<=stop) for t in times)
    if scores[action]<floor or (scores[action]==floor and action=="wait"):
        reason = "bound"
        return action
    for i in range(0,len(rules),5):
        rh,rj,lo,hi,a = rules[i:i+5]
        if (rh,rj)==(h,j) and lo<=p<=hi:
            reason = "hit"
            return ACTIONS[a]
    raw, child_work = obtain(h,p,j)
    if len(raw)!=5 or raw[:2]!=bytes((h,j)) or not 16<=raw[2]<=p<=raw[3]<=112 or raw[4]>=3:
        reason = "fallback"
        return action
    reason = "transient"
    if KEEP and len(rules)<120:
        rules.extend(raw)
        reason = "install"
    return ACTIONS[raw[4]]
