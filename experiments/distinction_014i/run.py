"""Actual, serial deployments. The economic subprocess receives no oracle or authority connection."""
from collections import Counter
import json
import lzma
from pathlib import Path
import secrets
import subprocess
import sys
from tempfile import TemporaryFile
from time import perf_counter_ns
from experiments.distinction_014f.study import seal
from experiments.distinction_014f.supplier import workloads
from experiments.distinction_014g.study import session
from experiments.distinction_014h.study import measured
from .authority import Gate,Issuer
from .build import prepare
from .cashier import invoice
from .contract import ARMS,G,H,HERE,LEASES,NAMES,TIERS,check,digest,read,wire
from .tariff import host_fees,startup


def history():
    sources=[H/"evidence"/(label+"_assessment.json") for label in ("014g_fresh","new")]
    priors={}
    acquisition=0
    for path in sources:
        arms=read(path)["arms"]
        for tier in TIERS:
            row=arms[NAMES[tier]]
            item=priors.setdefault(tier,dict(sum=0,prep=row["preparation"]))
            item["sum"]+=row["deployment"]+2*((row["image_bytes"]+7)//8)
            acquisition+=row["total"]
    return priors,sum(p.stat().st_size for p in sources),acquisition


def ask(arm,request):
    if arm in TIERS:
        return dict(tier=arm),dict(fixed_choice=1)
    data=wire(request)
    proc=subprocess.run([sys.executable,"-I","-S",str(HERE/"client.py")],input=data,capture_output=True,check=True)
    result,lines=json.loads(proc.stdout)
    return result,dict(decision_work=lines,decision_wire=len(data)+len(proc.stdout),decision_boot=256)


def execute(folder,tag,host,registry,physical):
    meta=registry[tag]
    path=folder/(tag+".pyz")
    record,usage=session(path,meta["certificate"]["image"],host)
    physical.append({k:usage[k] for k in ("wall_ns","cpu_including_children_seconds","max_rss_kib")})
    raw=wire(record)
    key=digest(raw)
    path=folder/(key+".xz")
    if not path.exists():
        path.write_bytes(lzma.compress(raw,preset=2))
    prices=[(w["horizon"],w["price"]) for w in host]
    (edge,work)=measured([HERE/"cashier.py"],invoice,prices,record,meta["bytes"])
    bundle=wire([[event for event in row["events"] if event.get("kind")=="release"] for row in record["fleets"]])
    return key,edge,sum(work.values()),bundle


def repeat(folder,registry,physical):
    out={}
    for label,src,count in (("original",G,2),("new014h",H,3)):
        hosts=read(src/"evidence/opening.json")["hosts"]
        rows=[]
        for rep in range(count):
            for tier in ("shallow","deep"):
                for i,host in enumerate(hosts):
                    key,edge,_,_=execute(folder,"A-"+tier,host,registry,physical)
                    rows.append(dict(repeat=rep,host=i,tier=tier,trace=key,edge=edge))
        out[label]=rows
    return out


def trial(folder,arm,hosts,registry,physical):
    learned=arm=="update"
    selector=arm not in TIERS
    prior,source_bytes,_=history() if selector else ({},0,0)
    start=startup(selector,registry,source_bytes)
    grants=[]
    issuer=Issuer(folder/"registry.json",arm)
    gate=Gate(issuer.root,arm)
    installed=None
    observed={}
    clock=0
    periods=[]
    choices=[]
    permit=None
    try:
        for v,length in LEASES:
            request=dict(version=v,length=length,installed=installed,prior=prior,observed=observed.copy() if learned else {})
            result,fees=ask(arm,request)
            tier=result["tier"]
            tag=v+"-"+tier
            meta=registry[tag]
            cert=meta["certificate"]
            price=sum(meta["bill"].values())
            choices.append(dict(clock=clock,result=result,fees=fees,input=digest(wire(request)) if selector else None))
            for _ in range(length):
                gate.advance(clock)
                blob=(folder/(tag+".pyz")).read_bytes()
                replace=installed!=tag
                issue=replace or clock>=permit[0]["end"]
                if issue:
                    permit=issuer.issue(clock,tier,blob)
                    gate.install(permit,blob,cert)
                    grants.append(permit)
                ticket=gate.dispatch(permit,blob,cert)
                key,edge,work,bundle=execute(folder,tag,hosts[clock%len(hosts)],registry,physical)
                with TemporaryFile() as sink:
                    output=gate.publish(ticket,permit,(folder/(tag+".pyz")).read_bytes(),cert,bundle,sink)
                    sink.seek(0)
                    check(digest(sink.read())==output,"publication sink")
                op=sum(edge.values())+(meta["bytes"]+7)//8
                before=wire(observed)
                if learned:
                    n,total,_=observed.get(tag,[0,0,None])
                    observed[tag]=[n+1,total+op,price]
                after=wire(observed)
                account=host_fees(len(blob),cert,permit[0],int(issue),replace,installed is not None,work,
                                  len(bundle),(len(wire(prior)) if selector else 0)+(len(after) if learned else 0),
                                  len(before)+len(after)+len(wire(op)) if learned else 0,len(wire(registry)),selector)
                if replace:
                    account["prepare"]=price
                periods.append(dict(clock=clock,version=v,tier=tier,event="replace" if replace and installed else
                    "build" if replace else "renew" if issue else "reuse",serial=gate.serial,trace=key,published=output,
                    edge=edge,overlay=account,work=work,bundle_bytes=len(bundle)))
                clock+=1
                installed=tag
    finally:
        issuer.close()
    return dict(start=start,choices=choices,periods=periods,retirement=2),dict(root=issuer.root.hex(),grants=grants)


def save(path,data):
    path.write_bytes(wire(data))


def main():
    phase,dirname=sys.argv[1:]
    folder=Path(dirname).resolve()
    folder.mkdir(exist_ok=True)
    if phase=="prepare":
        save(folder/"registry.json",prepare(folder))
    elif phase=="allocate":
        check(not (folder/"openings.json").exists(),"already allocated")
        openings=[]
        for _ in range(2):
            seed=secrets.token_hex(32)
            openings.append(dict(seed=seed,hosts=workloads(seed)))
        save(folder/"openings.json",openings)
        save(folder/"commitments.json",[seal(o["seed"],o["hosts"]) for o in openings])
    elif phase=="deploy":
        run(folder)
    else:
        raise ValueError("unknown phase")


def run(folder):
    registry=read(folder/"registry.json")
    hosts=[h for o in read(folder/"openings.json") for h in o["hosts"]]
    physical={}
    start=perf_counter_ns()
    results={"repeated":repeat(folder,registry,physical.setdefault("repeated",[])),"arms":{}}
    signed={}
    for arm in ARMS:
        results["arms"][arm],signed[arm]=trial(folder,arm,hosts,registry,physical.setdefault(arm,[]))
    save(folder/"transcripts.json",results)
    save(folder/"signatures.json",signed)
    save(folder/"runtime.json",dict(wall_ns=perf_counter_ns()-start,hosts=physical))


if __name__=="__main__":
    main()
