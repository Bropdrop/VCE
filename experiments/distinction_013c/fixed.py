"""Source-independent fixed policies and the hand-coded universally decisive shortcut."""


def decide(arm,last):
    if arm=="hand":
        return dict(mode="base" if 255 not in last else "direct",work=16,samples=0)
    if arm in ("always","never"):
        return dict(mode="learned" if arm=="always" else "base",work=1,samples=0)
    raise ValueError("not a fixed policy")
