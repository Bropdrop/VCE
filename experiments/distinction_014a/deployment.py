"""Arm entry points. Staged source-panel and population-response inputs only."""
from . import gate, machine

ARMS = ("learned", "direct", "packed", "rebuild", "raw")


def history(arm, observe_panel):
    panels, signatures = [], [0] * 256
    if arm != "raw":
        for i in range(12):
            panel = observe_panel(i)
            panels.append(panel)
            if machine.read_panel(signatures, panel, i) == 8:
                return panels, machine.classify(signatures)
    return panels, None


def construct(arm, ids, panels):
    if arm == "learned":
        from .learned import construct as synthesize
        return synthesize(ids)
    if arm == "direct":
        from .direct import construct as interpolate
        return interpolate(ids)
    if arm == "rebuild":
        return machine.rebuild(panels)
    return machine.pack_quotient(ids)


def plan(blob, proof):
    return list(range(256)) if blob == machine.RAW else sorted(proof[32:])
