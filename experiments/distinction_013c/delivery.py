"""Cold operational path; calibration and reserved customer transactions have separate inputs."""
from . import fixed
from .market import common, decision_bill, extra, running
from .vm import baseline, serve
from .wire import LENGTH, require


def choose(arm,n,nib,last,history):
    if arm in ("always","never","hand"):
        return fixed.decide(arm,last)
    from .policy import decide
    return decide(arm,n,nib,last,history)


def deliver(table,n,arm,history,batch,expected):
    nib,last=baseline(table)
    d=choose(arm,n,nib,last,history)
    require(d==expected,"decision changed after freeze")
    return execute(table,n,nib,last,d["mode"],batch), decision_bill(arm,d)


def execute(table,n,nib,last,mode,batch):
    block,guard=nib,last
    acquisition={}
    model=None
    if mode=="learned":
        from .learned import install
        block,model,acquisition=install(table)
    elif mode=="direct":
        from .direct import install
        block,guard=install(table,nib)
    costs=common(table)|extra(mode)|{"learning_"+k:v for k,v in acquisition.items()}
    answers,scans=serve(batch,block,guard,mode)
    require(len(answers)==n,"partial service")
    costs["execution"]=running(n,scans,LENGTH,mode)
    return dict(block=block.hex(),guard=guard.hex(),model=model,answers=answers.hex(),scans=scans,costs=costs)
