"""CPython 3.12 scientific-source line tariff without preloading the optional planner."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ARCHIVE=HERE.with_name("distinction_014c")
ROOT=HERE.parents[1]
VCE=ROOT/"vce"
A=ARCHIVE.with_name("distinction_014a")
B=ARCHIVE.with_name("distinction_014b")
COMMON=(A/"gate.py",A/"machine.py",B/"policy.py",ARCHIVE/"engine.py",ARCHIVE/"forecast.py")
OPTION=ARCHIVE/"planning.py"
GUIDED=(VCE/"acquisition.py",HERE/"bridge.py")
VM=(VCE/"guard_vm.py",VCE/"guard_version.py")
PROGRAM=VCE/"acquisition.vdr"
PREP=(HERE/"synthesis.py",HERE/"certificate.py",HERE/"build.py",ARCHIVE/"verify.py",A/"audit.py")
FILES={str(p) for p in (*COMMON,OPTION,*GUIDED,*VM,*PREP,HERE/"shortcut.py")}


def image(mode):
    files=list(COMMON)
    if mode in ("hand","guard","inline"):
        files.extend(GUIDED)
    if mode in ("guard","inline"):
        files.extend((*VM,PROGRAM))
    if mode=="history":
        files.append(HERE/"shortcut.py")
    return 6+sum(f.stat().st_size for f in files)


def measure(bill,phase,fn,*args,counters=None):
    frames={}
    def trace(f,event,arg):
        if event=="call":
            name=f.f_code.co_filename
            if name not in FILES:
                return None
            tag=frames.get(f.f_back,phase)
            if name==str(OPTION):
                tag="deep_work"
                if counters is not None and f.f_code.co_name=="decide":
                    counters["calls"]+=1
            frames[f]=tag
        elif event=="line":
            bill[frames[f]]+=1
        elif event=="return":
            frames.pop(f,None)
        return trace
    previous=sys.gettrace()
    sys.settrace(trace)
    try:
        return fn(*args)
    finally:
        sys.settrace(previous)
