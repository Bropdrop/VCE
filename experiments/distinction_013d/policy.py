"""Decisions have access to paid samples and present cache state only."""
from .pricing import quote


def capacity(arm):
    if arm in ("learn_rebuild_locked","direct_rebuild","never"):
        return 0
    if arm=="hand":
        return 12
    return 6 if arm=="direct_roomy" else 2


def seeded(arm):
    return arm in ("learn_keep","learn_rebuild_locked","direct_locked","direct_seed")


def decide(arm,entry,job,src,missing,forced=None):
    nib,guard=entry
    if arm=="never":
        return dict(buy=False,work=1,samples=0)
    if arm=="hand":
        return dict(buy=255 in guard,work=16,samples=0)
    # A locked shadow replays the matched investigator's admission price; it still
    # computes and pays for its own traffic estimate. It never sees future outcomes.
    threshold=quote(src,missing,arm.startswith("learn")) if forced is None else forced["threshold"]
    u4=u8=0
    for b in job["history"]:
        if guard[b%16]==255:
            u4+=1
            states={nib[nib[16*s+b//16]*16+b%16] for s in range(4)}
            u8+=len(states)>1
    benefit=job["n"]*256*(6*u4-2*u8)
    return dict(buy=benefit>16*threshold,threshold=threshold,benefit_numerator=benefit,
                samples=16,work=40+9*u4)
