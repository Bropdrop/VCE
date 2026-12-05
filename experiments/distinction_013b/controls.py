"""Focused failures and isolation checks. Synthetic policy branches are separate from economics."""
from pathlib import Path
from tempfile import TemporaryDirectory
from vce.contract import key,require
from .allocation import write
from .gate import certify
from .policy import ACTIONS,decide
from .run import freeze,open_jobs
from .verify import first_profitable,read,verify


def controls(folder):
    out={}
    def rejects(name,fn):
        try:
            fn()
        except ValueError as exc:
            out[name]=str(exc)
        else:
            raise AssertionError(name)

    rejects("uninstalled_operator",lambda:certify(["call","0",[0,1,2,3],False,[]],0,{}))
    rejects("incorrect_readout",lambda:certify(["flat",[1]],0,{}))
    rejects("noninjective_binding",lambda:certify(["call","0",[0,0,2,3],False,[]],0,{"0":[3]}))
    rejects("forbidden_operation",lambda:certify(["observe",0],0,{}))
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name in ("sources","history","public","allocation"):
            write(p,name,read(folder,name))
        freeze(p)
        require(read(p,"freeze")==read(folder,"freeze") and not (p/"reserved.json").exists(),"target visibility")
        out["selector_without_reserved_file"]="identical decisions and freeze"
        for f in folder.glob("*.json"):
            (p/f.name).write_bytes(f.read_bytes())
        bad=read(p,"decisions")
        bad[0]["decisions"]["select"]["action"]="2"
        write(p,"decisions",bad)
        rejects("broken_freeze",lambda:open_jobs(p))
        lock=read(p,"freeze")
        lock["hashes"]["decisions"]=key(bad)
        write(p,"freeze",lock)
        rejects("resealed_privileged_choice",lambda:verify(p))
        for n in ("decisions","freeze"):
            write(p,n,read(folder,n))
        x=read(p,"execution")
        x[0]["offers"]["none"]["costs"]["observations"]=0
        write(p,"execution",x)
        rejects("free_observations",lambda:verify(p))
        x=read(folder,"execution")
        x[-1]["executed"]["select"]-=16
        write(p,"execution",x)
        rejects("omitted_sweep",lambda:verify(p))
    # Exercise both decision branches without counting them as real jobs.
    quotes=lambda v:{a:{"1":c} for a,c in zip(ACTIONS,v,strict=True)}
    past=[dict(context="a",quotes=quotes([10,2,30,12])),dict(context="b",quotes=quotes([3,3,3,3]))]
    require(decide("a",1,past,"select",["a","b"])[0]=="0" and
            decide("b",1,past,"select",["a","b"])[0]=="none","policy choice or tie")
    out["synthetic_profitable_and_tie"]="promoted on historical advantage and abstained on tie"
    require(first_profitable([(10,8)],[(25,3)])==4 and first_profitable([(10,2)],[(12,2)]) is None
            and first_profitable([(15,1)],[(1,3)])==1,"strict crossover")
    out["crossover_arithmetic"]="late, impossible and early cases passed"
    return out
