"""Private process per arm/fleet. No allocator imports. Interactions are JSON lines."""
from collections import Counter
from hashlib import sha256
import json
from experiments.distinction_014b.instrument import size,wire
from .engine import Engine,RAW
from .meter import image_bytes,measured,transition


def turns(mode,h,price):
    init = Counter()
    agent = measured(init,Engine,mode,h,price)
    image = image_bytes(mode)
    init.update(image_install=image,image_delivery=image)
    sources = 0
    for j in range(h+1):
        bill = init if j==0 else Counter()
        decision = measured(bill,agent.decide,j)
        if decision:
            bill["decision_read"] += len(agent.pending)
        if decision and decision["action"]=="buy":
            while agent.active == RAW:
                if sources>=3:
                    raise ValueError("source cap")
                old = len(agent.pending)
                request = dict(kind="source", job=j, index=sources,decision=decision)
                panel = bytes.fromhex((yield request))
                measured(bill,agent.acquire,panel)
                transition(bill,old,len(agent.pending),size(agent.active))
                sources += 1
                bill.update(source_labels=256*price, source_input=len(panel))
        artifact,xs = measured(bill,agent.request,j)
        answers = yield dict(kind="target",job=j,xs=xs,artifact=wire(artifact),decision=decision)
        old,previous = len(agent.pending),agent.active
        result,served = measured(bill,agent.release,j,artifact,xs,answers)
        if artifact==RAW and agent.action=="harvest" and j<h:
            transition(bill,old,len(agent.pending),size(agent.active) if agent.active!=previous else 0)
        live = image+size(agent.active)+len(agent.pending)+len(result)
        bill.update(target_labels=43*len(xs),target_input=(len(xs)+7)//8,
                    readout_install=len(result),readout_delivery=len(result),rent=(live+7)//8,
                    retire=1+(1+int(agent.active!=RAW)+int(bool(agent.pending)))*(j==h))
        yield dict(kind="release",job=j,readout=result.hex(),service=sha256(served).hexdigest(),
                   served=len(served),pending=len(agent.pending),active=wire(agent.active),bill=dict(bill))


def main():
    params=json.loads(input())
    worker=turns(*params)
    record=next(worker)
    while True:
        print(json.dumps(record),flush=True)
        try:
            record=next(worker) if record["kind"]=="release" else worker.send(json.loads(input()))
        except StopIteration:
            break


if __name__=="__main__":
    main()
