"""Billing instrument for the deployed modules (CPython 3.12 source-line events)."""
import sys
from pathlib import Path
from experiments.distinction_014a import gate, machine
from experiments.distinction_014b import policy
from . import engine,forecast,planning

COMMON = (gate,machine,policy,engine)
FILES = {m.__file__ for m in (*COMMON,forecast,planning)}
CODES = {fn.__code__:p for fn,p in (
    (engine.Engine.decide,"decision"), (engine.Engine.acquire,"refinement"),
    (policy.History.restore.__func__,"snapshot"), (policy.History.snapshot,"snapshot"),
    (policy.make_artifact,"build"), (gate.source,"partition_check"),
    (machine.fit,"fit"),(gate.release,"release_check"),(machine.service,"service"),
    (forecast.direct,"forecast"),(planning.decide,"forecast"))}


def image_bytes(mode, universal=False):
    modules = list(COMMON)
    if universal or mode in ("direct","planner"):
        modules.append(forecast)
    if universal or mode=="planner":
        modules.append(planning)
    return 6+sum(Path(m.__file__).stat().st_size for m in modules)


def measured(bill,fn,*args):
    stack = {}
    def trace(f,event,arg):
        if event=="call":
            if f.f_code.co_filename not in FILES:
                return None
            stack[f] = CODES.get(f.f_code,stack.get(f.f_back,"policy"))
        elif event=="line":
            bill[stack[f]] += 1
        elif event=="return":
            stack.pop(f,None)
        return trace
    old=sys.gettrace()
    sys.settrace(trace)
    try:
        return fn(*args)
    finally:
        sys.settrace(old)


def transition(bill,old,new,installed):
    bill.update(history_read=old,history_write=new,history_retire=int(bool(old)),
                asset_install=installed,asset_delivery=installed)
