"""Audit original signatures, published decisions, paid feedback, protected readouts and costs."""
from collections import Counter
from fractions import Fraction
from functools import lru_cache
import json
import lzma
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from experiments.distinction_014f.verify import verify_worlds
from .contract import ARMS,G,H,HERE,LEASES,NAMES,TIERS,check,digest,read,spec,wire
from .hostaudit import audit
from .reference import answer


def verify_charges(submitted,expected):
    check(submitted==expected,"governance invoice")


def score(folder,reg,openings,commitments,log,signed):
    public=[read(H/"evidence"/(s+"_assessment.json"))["arms"] for s in ("014g_fresh","new")]
    prev={t:dict(sum=sum(a[NAMES[t]]["deployment"]+2*((a[NAMES[t]]["image_bytes"]+7)//8) for a in public),
                 prep=public[0][NAMES[t]]["preparation"]) for t in TIERS}
    source_cost=sum(a[NAMES[t]]["total"] for a in public for t in TIERS)
    source_bytes=sum((H/"evidence"/(s+"_assessment.json")).stat().st_size for s in ("014g_fresh","new"))
    cohorts=[read(p/"evidence/opening.json") for p in (G,H)]+openings
    for opening,seals in zip(cohorts,[read(p/"evidence/commitments.json") for p in (G,H)]+commitments,strict=True):
        verify_worlds(opening,seals)
    @lru_cache(maxsize=None)
    def replay(key,d,i,v,tier):
        check(len(key)==64 and all(c in "0123456789abcdef" for c in key),"trace identifier")
        raw=lzma.decompress((folder/(key+".xz")).read_bytes())
        check(digest(raw)==key,"trace commitment")
        rec=json.loads(raw)
        edge=audit(cohorts[d]["hosts"][i],rec,reg[v+"-"+tier],v,tier)
        releases=[[event for event in f["events"] if event.get("kind")=="release"] for f in rec["fleets"]]
        payload=wire(releases)
        return edge,digest(payload),len(payload),sum(map(len,releases))
    report={}
    for idx,(label,n) in enumerate((("original",2),("new014h",3))):
        rows=iter(log["repeated"][label])
        totals={tier:prev[tier]["prep"] for tier in ("shallow","deep")}
        cumulative=[]
        for round_id in range(n):
            for tier in totals:
                edges=0
                for host in (0,1):
                    row=next(rows)
                    check((row["repeat"],row["tier"],row["host"])==(round_id,tier,host),"repeat scope")
                    edge,*_=replay(row["trace"],idx,host,"A",tier)
                    check(edge==row["edge"],"repeat invoice")
                    edges+=sum(edge.values())
                check(edges==public[idx][NAMES[tier]]["deployment"],"original operating price")
                totals[tier]+=edges
            cumulative.append(dict(**totals,deep_saving=totals["shallow"]-totals["deep"]))
        check(next(rows,None) is None,"extra repetition")
        report[label]=dict(cumulative=cumulative,first_strict_win=next((i+1 for i,e in enumerate(cumulative)
                    if e["deep_saving"]>0),None),host_processes=n*4)
    prices={}
    counts=Counter()
    check(set(signed)==set(log["arms"])==set(ARMS) and len({x["root"] for x in signed.values()})==len(ARMS),
          "authority sessions or arms")
    common=sum((HERE/n).stat().st_size for n in ("authority.py","contract.py","tariff.py","cashier.py","run.py"))
    opt=sum((HERE/n).stat().st_size for n in ("governor.py","client.py"))
    for arm in ARMS:
        row=log["arms"][arm]
        signature=signed[arm]
        key=Ed25519PublicKey.from_public_bytes(bytes.fromhex(signature["root"]))
        grants=iter(signature["grants"])
        choices=iter(row["choices"])
        periods=iter(row["periods"])
        picker=arm not in TIERS
        initial=dict(governance_tooling=2*common,key_generation=4096,key_registry=64,authority_boot=256,
                     certified_registry_io=2*len(wire(reg)))
        if picker:
            initial.update(selector_tooling=2*opt,source_invoice_reads=source_bytes)
        check(row["start"]==initial and row["retirement"]==2,"commissioning or retirement")
        fees=Counter(initial)
        fees["retirement"]+=2
        edge_total=0
        installed=None
        permit=None
        clock=serial=generation=0
        last=None
        known={}
        plan=[]
        events=Counter()
        job_rent=0
        checked=0
        for v,length in LEASES:
            generation+=int(v!=last)
            last=v
            choice=next(choices)
            policy=choice["result"]["tier"]
            check(choice["clock"]==clock,"decision scope")
            if picker:
                sums={}
                for tier in TIERS:
                    tag=v+"-"+tier
                    n,total,paid=known.get(tag,[0,0,None])
                    prep=paid if paid is not None else prev[tier]["prep"]*(1+(v=="B"))
                    est=length*Fraction(prev[tier]["sum"]+total,4+n)+(prep if tag!=installed else 0)
                    sums[tier]=est
                request=dict(version=v,length=length,installed=installed,prior=prev,observed=known)
                check(choice["input"]==digest(wire(request)) and policy==min(TIERS,key=sums.get)
                      and choice["result"]["estimated"]=={k:[f.numerator,f.denominator] for k,f in sums.items()},
                      "economic selection or leaked receipt")
                steps=choice["fees"]["decision_work"]
                check(type(steps) is int and steps>0 and choice["fees"]==dict(decision_work=steps,
                      decision_boot=256,decision_wire=len(wire(request))+len(wire([choice["result"],steps]))),
                      "selector invoice")
            else:
                check(choice["result"]==dict(tier=arm) and choice["fees"]==dict(fixed_choice=1)
                      and choice["input"] is None,"fixed policy")
            plan.append(policy)
            fees.update(choice["fees"])
            tag=v+"-"+policy
            meta=reg[tag]
            cert=meta["certificate"]
            price=sum(meta["bill"].values())
            size=meta["bytes"]
            for _ in range(length):
                item=next(periods)
                replace=installed!=tag
                issue=replace or clock>=permit["end"]
                event=("build" if installed is None else "replace") if replace else ("renew" if issue else "reuse")
                check((item["clock"],item["version"],item["tier"],item["event"])==(clock,v,policy,event),"lifecycle")
                if issue:
                    permit,sig=next(grants)
                    serial+=1
                    check(permit==dict(type="VCE014I/host",arm=arm,generation=generation,model=spec(v),start=clock,
                          end=clock+2,serial=serial,tier=policy,image=cert["image"],proof=digest(wire(cert))),
                          "wrong signed grant")
                key.verify(bytes.fromhex(sig),wire(permit))
                check(permit["start"]<=clock<permit["end"] and permit["generation"]==generation
                      and item["serial"]==serial,"stale publication")
                edge,payload,length_bytes,jobs=replay(item["trace"],2+clock%4//2,clock%2,v,policy)
                check(item["edge"]==edge and item["published"]==payload and item["bundle_bytes"]==length_bytes,
                      "material bill or staged publication")
                edge_total+=sum(edge.values())
                checked+=256*jobs
                fees_master=(size+7)//8
                job_rent+=(jobs-1)*fees_master
                before=len(wire(known))
                op=sum(edge.values())+fees_master
                if arm=="update":
                    n,total,_=known.get(tag,[0,0,None])
                    known[tag]=[n+1,total+op,price]
                state=len(wire(prev)) if picker else 0
                receipt=0
                if arm=="update":
                    state+=len(wire(known))
                    receipt=before+len(wire(known))+len(wire(op))
                envlen=len(wire([permit,sig]))
                certlen=len(wire(cert))
                checks=2+int(issue)
                work=item["work"]
                check(type(work) is int and work>0,"cashier coverage")
                expected=dict(control_code_rent=(common+opt*picker+7)//8,master_rent=fees_master,
                    master_install=size*replace,retire_old=int(replace and installed is not None),
                    certification_delivery=certlen*replace,key_and_registry_rent=(32+len(wire(reg))+7)//8,
                    approval_rent=(envlen+certlen+7)//8,signature_issue=4096*issue,signature_checks=4096*checks,
                    grant_io=envlen*(checks+2*issue),binding_reads=checks*(size+certlen),
                    issuance_reads=issue*(size+certlen+len(wire(permit))),admin_transitions=8+4*issue,
                    accounting_work=work,private_bundle_hash=length_bytes,bundle_stage_publish=2*length_bytes,
                    bundle_transient_rent=(length_bytes+7)//8,learner_state_rent=(state+7)//8,learner_receipt_io=receipt)
                if replace:
                    expected["prepare"]=price
                verify_charges(item["overlay"],expected)
                fees.update(expected)
                installed=tag
                events[event]+=1
                clock+=1
        check(all(next(it,None) is None for it in (grants,choices,periods)),"excess events")
        total=edge_total+sum(fees.values())
        prices[arm]=dict(total=total,edge=edge_total,additional=fees,plan=plan,events=events,
            grants=serial,checked_outcomes=checked,total_if_master_rented_per_job=total+job_rent,
            greenfield_total=total+source_cost*picker)
        counts[arm]=total
    deltas={k:counts[k]-counts["update"] for k in ARMS if k!="update"}
    witnesses={}
    for tier in TIERS:
        changes=[(h,j,p) for h in (2,8,16) for j in (0,3,4) if j<h for p in range(16,113)
                 if answer("A",tier,h,p,j,True,bool(j))!=answer("B",tier,h,p,j,True,bool(j))]
        witnesses[tier]=dict(changes=len(changes),first=changes[0] if changes else None)
    return dict(repetition=report,arms=prices,update_savings=deltas,update_wins=all(x>0 for x in deltas.values()),
                source_acquisition=source_cost,unique_audited_host_contexts=replay.cache_info().currsize,
                change_witnesses=witnesses)
