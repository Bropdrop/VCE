"""Reconstruct only requested controllers in a clean installation, using the chooser's own receipts."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from time import perf_counter_ns
from experiments.distinction_014f.images import pack
from experiments.distinction_014h.images import build as native
from experiments.distinction_014h.study import measured
from .authority import Gate,Issuer
from .build import revise
from .cashier import invoice
from .contract import HERE,LEASES,NAMES,check,digest,read,wire
from .reference import answer,qualify
from .run import ask,history,save,session


def construct(folder,base_hash,version,tier):
    base,_=pack("direct")
    check(digest(base)==base_hash,"untrusted direct source")
    if tier=="plain":
        original=base
    else:
        original,_,_=native(NAMES[tier])
    output=folder/"candidate.pyz"
    output.write_bytes(original)
    answer.cache_clear()
    initial,_,_=qualify("A",tier,output,base,base_hash)
    proofs=[initial]
    if version=="B":
        output.write_bytes(revise(original,tier))
        answer.cache_clear()
        current,_,_=qualify(version,tier,output,base,base_hash)
        proofs.append(current)
    return proofs


def operate(folder,registry_path,hosts,reg):
    prior,_,_=history()
    issuer=Issuer(registry_path,"update")
    gate=Gate(issuer.root,"update")
    installed=None
    known={}
    clock=0
    slot=folder/"live.pyz"
    builds,periods,choices,grants=[],[],[],[]
    physical=[]
    try:
        for version,span in LEASES:
            request=dict(version=version,length=span,installed=installed,prior=prior,observed=known)
            decision,fees=ask("update",request)
            choices.append(dict(clock=clock,result=decision,fees=fees,input=digest(wire(request))))
            tier=decision["tier"]
            tag=version+"-"+tier
            meta=reg[tag]
            cert=meta["certificate"]
            buy=installed!=tag
            if buy:
                start=perf_counter_ns()
                proofs=construct(folder,reg["A-plain"]["certificate"]["image"],version,tier)
                physical.append(dict(tag=tag,build_and_qualification_ns=perf_counter_ns()-start))
                check(proofs[-1]==cert,"compiled result outside registry")
                builds.append(dict(clock=clock,tag=tag,proofs=proofs))
            for step in range(span):
                gate.advance(clock)
                replace=buy and step==0
                candidate=folder/"candidate.pyz" if replace else slot
                blob=candidate.read_bytes()
                if replace or clock>=permit[0]["end"]:
                    permit=issuer.issue(clock,tier,blob)
                    gate.install(permit,blob,cert)
                    grants.append(permit)
                if replace:
                    candidate.replace(slot)
                check(set(folder.iterdir())=={slot},"dormant installed controller")
                ticket=gate.dispatch(permit,blob,cert)
                host=hosts[clock%4]
                record,usage=session(slot,cert["image"],host)
                edge,_=measured([HERE/"cashier.py"],invoice,[(w["horizon"],w["price"]) for w in host],record,len(blob))
                payload=wire([[e for e in r["events"] if e.get("kind")=="release"] for r in record["fleets"]])
                sink=BytesIO()
                published=gate.publish(ticket,permit,slot.read_bytes(),cert,payload,sink)
                check(sink.getvalue()==payload,"sink")
                periods.append(dict(clock=clock,trace=digest(wire(record)),published=published,edge=edge,serial=gate.serial))
                n,total,_=known.get(tag,[0,0,None])
                known[tag]=[n+1,total+sum(edge.values())+(len(blob)+7)//8,sum(meta["bill"].values())]
                installed=tag
                clock+=1
    finally:
        issuer.close()
    return dict(choices=choices,periods=periods,builds=builds),dict(root=issuer.root.hex(),grants=grants),physical


def verify(result,signed,reg,primary):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    pub=Ed25519PublicKey.from_public_bytes(bytes.fromhex(signed["root"]))
    check(result["choices"]==primary["choices"],"on-demand choice drift")
    actual=result["periods"]
    builds=[]
    grants=iter(signed["grants"])
    generation=0
    version=None
    for row,old in zip(actual,primary["periods"],strict=True):
        check(row=={k:old[k] for k in ("clock","trace","published","edge","serial")},"on-demand service drift")
        v,t=old["version"],old["tier"]
        generation+=int(v!=version)
        version=v
        cert=reg[v+"-"+t]["certificate"]
        if old["event"] in ("build","replace"):
            proofs=[reg["A-"+t]["certificate"]]
            if v=="B":
                proofs.append(cert)
            builds.append(dict(clock=row["clock"],tag=v+"-"+t,proofs=proofs))
        if old["event"]!="reuse":
            grant,sig=next(grants)
            check(grant==dict(type="VCE014I/host",arm="update",generation=generation,model=cert["model"],
                  start=row["clock"],end=row["clock"]+2,serial=row["serial"],tier=t,image=cert["image"],
                  proof=digest(wire(cert))),"on-demand grant")
        pub.verify(bytes.fromhex(sig),wire(grant))
        check(row["clock"]<grant["end"] and row["serial"]==grant["serial"],"expired on-demand service")
    check(next(grants,None) is None and builds==result["builds"],"on-demand build scope")


def execute(records):
    reg=read(records/"registry.json")
    hosts=[h for o in read(records/"openings.json") for h in o["hosts"]]
    with TemporaryDirectory() as tmp:
        result,signed,physical=operate(Path(tmp),records/"registry.json",hosts,reg)
    verify(result,signed,reg,read(records/"transcripts.json")["arms"]["update"])
    return result,signed,physical


if __name__=="__main__":
    out=Path(sys.argv[1]).resolve()
    result,signed,physical=execute(out)
    save(out/"demand.json",result)
    save(out/"demand_signatures.json",signed)
    save(out/"demand_timing.json",physical)
