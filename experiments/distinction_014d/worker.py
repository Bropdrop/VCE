"""One worker per policy and fleet. No allocator or optional planner at startup."""
from collections import Counter
from hashlib import sha256
import json
import sys
from experiments.distinction_014c.engine import Engine,RAW
from .meter import measure,image,OPTION,PROGRAM

MODES=("direct","deep","hand","guard","inline","history")
OPTION_NAME="experiments.distinction_014c.planning"


def wire(artifact):
    return [part.hex() for part in artifact]


def size(artifact):
    return 0 if artifact==RAW else sum(map(len,artifact))


def start(mode,h,p,budget):
    if mode=="history":
        from .shortcut import create
        return create(h,p)
    if mode in ("direct","deep"):
        return Engine("direct" if mode=="direct" else "planner",h,p)
    from .bridge import Guided
    code=PROGRAM.read_bytes() if mode in ("guard","inline") else None
    return Guided(mode,h,p,code,budget)


def transition(bill,previous,current,installed):
    bill.update(history_read=previous,history_write=current,history_retire=int(bool(previous)),
                asset_install=installed,asset_delivery=installed)


def turns(mode,h,p,budget):
    if mode not in MODES or h not in (2,8,16) or not 16<=p<=112 or OPTION_NAME in sys.modules:
        raise ValueError("invalid worker startup")
    init=Counter()
    agent=measure(init,"startup",start,mode,h,p,budget)
    base=image(mode)
    init.update(image_delivery=base,image_install=base)
    if mode in ("guard","inline"):
        init["artifact_check_read"]=PROGRAM.stat().st_size
    source_count=0
    for job in range(h+1):
        bill=init if job==0 else Counter()
        before=OPTION_NAME in sys.modules
        counter=Counter()
        decision=measure(bill,"decision",agent.decide,job,counters=counter)
        after=OPTION_NAME in sys.modules
        optional=OPTION.stat().st_size if after else 0
        if after and not before:
            bill.update(planner_delivery=optional,planner_install=optional)
        if decision is not None:
            bill["decision_read"]+=len(agent.pending)
        if decision and decision["action"]=="buy":
            while agent.active==RAW:
                if source_count>=3:
                    raise ValueError("source limit")
                previous=len(agent.pending)
                answer=yield dict(kind="source",job=job,index=source_count,decision=decision)
                panel=bytes.fromhex(answer)
                measure(bill,"refinement",agent.acquire,panel)
                transition(bill,previous,len(agent.pending),size(agent.active))
                bill.update(source_labels=256*p,source_input=len(panel))
                source_count+=1
        artifact,xs=measure(bill,"schedule",agent.request,job)
        answers=yield dict(kind="target",job=job,xs=xs,artifact=wire(artifact),decision=decision)
        previous=len(agent.pending)
        result,served=measure(bill,"execution",agent.release,job,artifact,xs,answers)
        if artifact==RAW and agent.action=="harvest" and job<h:
            transition(bill,previous,len(agent.pending),size(agent.active))
        live=base+optional+size(agent.active)+len(agent.pending)+len(result)
        bill.update(target_labels=43*len(xs),target_input=len(xs)//8,readout_install=len(result),
                    readout_delivery=len(result),rent=(live+7)//8,
                    retire=1+(1+int(agent.active!=RAW)+int(bool(agent.pending))+int(after))*(job==h))
        yield dict(kind="release",job=job,readout=result.hex(),served=len(served),
                   service=sha256(served).hexdigest(),pending=len(agent.pending),active=wire(agent.active),
                   loaded_before=before,loaded_after=after,deep_calls=counter["calls"],bill=dict(bill))


def main():
    worker=turns(*json.loads(input()))
    record=next(worker)
    while True:
        print(json.dumps(record),flush=True)
        try:
            record=next(worker) if record["kind"]=="release" else worker.send(json.loads(input()))
        except StopIteration:
            break


if __name__=="__main__":
    main()
