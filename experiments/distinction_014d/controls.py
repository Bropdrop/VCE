"""Exercise the production CLI, hard call-budget intervention and independent rejections."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from .certificate import certify
from .meter import PROGRAM
from .stages import session
from .verify import audit_session,require


def cli(args,data=None,ok=True):
    p=subprocess.run([sys.executable,"-m","vce.deliberation",*args],input=data,capture_output=True,text=True)
    require((p.returncode==0)==ok,"unexpected CLI status")
    return [json.loads(line) for line in p.stdout.splitlines()] if ok else p.stderr.strip()


def controls(worlds,runs):
    out={}
    def rejects(key,message,fn):
        try:
            fn()
        except ValueError as exc:
            require(str(exc)==message,"unexpected rejection")
            out[key]=message
        else:
            raise AssertionError("unexpected acceptance "+key)

    args=["decide","--horizon","16","--price"]
    called=cli(args+["90"])[0]
    denied=cli(args+["90","--budget","0"])[0]
    small=cli(args+["80"])[0]
    inline=cli(args+["90","--mode","inline","--budget","0"])[0]
    require(called["planner_loaded"] and called["deep_calls"]==1 and called["action"]=="harvest","no real call")
    require(denied["reason"]=="budget_exhausted" and denied["action"]=="buy" and not denied["planner_loaded"],
            "budget bypass")
    require(not small["planner_loaded"] and small["reason"]=="skip_by_program" and small["action"]=="buy",
            "uneconomic call")
    require(inline["action"]==called["action"] and inline["deep_calls"]==0 and not inline["planner_loaded"],
            "inline invoked planner")
    out["fresh_cli_processes"]=dict(approved=called,zero_budget=denied,positive_but_insufficient=small,inline=inline)
    stream=cli(["serve","--horizon","16","--price","90","--budget","1"],
               '{"completed":0,"retained":0,"groups":[256]}\n'
               '{"completed":3,"retained":3,"groups":[64,64,32,32,32,32]}\n')
    require(stream[-1]["deep_calls"]==1 and stream[-1]["reason"]=="budget_exhausted","persistent cap")
    out["resident_budget"]=stream[-1]
    out["outside_forecast"]=cli(args+["90","--completed","3","--retained","3","--groups","256"])[0]
    require(out["outside_forecast"]["action"]=="wait" and not out["outside_forecast"]["planner_loaded"],
            "unsupported forecast")
    with TemporaryDirectory() as tmp:
        target=Path(tmp)/"compiled.vdr"
        cli(["build","--output",str(target)])
        require(target.read_bytes()==PROGRAM.read_bytes(),"public compiler drift")
        broken=bytearray(target.read_bytes())
        broken[-1]=1
        target.write_bytes(broken)
        rejects("altered_semantics","cost guard",lambda:certify(bytes(broken)))
        out["altered_external_file"]=cli(args+["90","--guard",str(target)],ok=False)
        require(out["altered_external_file"]=="unapproved guard digest","wrong file rejection")
    out["outside_price_domain"]=cli(args+["113"],ok=False)
    i=next(i for i,w in enumerate(worlds) if (w["horizon"],w["price"],w["time"])==(16,90,11))
    w=worlds[i]
    no_budget=session("guard",w,BytesIO(),budget=0)
    audit_session(w,"guard",no_budget,limit=0)
    require(all(not s["release"]["loaded_after"] for s in no_budget),"hidden planner load")
    out["budget_counterfactual"]={"fleet":i,"default_first":runs[i]["guard"][0]["events"][0]["request"]["kind"],
                                  "zero_first":no_budget[0]["events"][0]["request"]["kind"],
                                  "fully_checked":len(no_budget)*256}
    require(out["budget_counterfactual"]["zero_first"]=="source" and
            out["budget_counterfactual"]["default_first"]=="target","missing intervention")
    fake=deepcopy(runs[i]["guard"])
    fake[0]["release"]["deep_calls"]=0
    rejects("fake_skip","false planner trace",lambda:audit_session(w,"guard",fake))
    fake=deepcopy(runs[i]["guard"])
    fake[0]["release"]["bill"]["planner_delivery"]=0
    rejects("free_module","material invoice",lambda:audit_session(w,"guard",fake))
    fake=deepcopy(runs[i]["inline"])
    fake[-1]["events"][-1]["request"]["xs"]=list(range(8))
    rejects("unrestricted_shortcut","target decision or labels",lambda:audit_session(w,"inline",fake))
    return out
