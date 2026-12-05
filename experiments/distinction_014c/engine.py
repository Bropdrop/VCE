"""Role-free deployment. Unresolved targets require complete raw release certification."""
from experiments.distinction_014a import gate, machine
from experiments.distinction_014b.policy import History, RAW, make_artifact

MODES = ("advance","bootstrap","raw","switch3","switch4","direct","planner")


class Engine:
    def __init__(self,mode,horizon,price):
        gate.demand(mode in MODES, "mode")
        self.mode, self.h, self.price = mode,horizon,price
        self.active, self.pending = RAW,b""
        self.action = "wait"

    def decide(self,j):
        if self.active != RAW or j == self.h or j not in (0,3,4):
            return None
        hist = History.restore(self.pending)
        retained, groups = len(hist.panels), len(hist.groups)
        status = "fixed"
        if self.mode in ("planner","direct"):
            status = "prefix" if retained == j else "missing_prefix"
        if status == "prefix" and j and sorted(g.bit_count() for g in hist.groups) != [32]*4+[64]*2:
            status,action,times,scores = "outside_forecast","wait",[],{}
        elif self.mode == "planner":
            from .planning import decide
            action,times,scores = decide(self.h,self.price,j,retained,groups==6)
        elif self.mode == "direct":
            from .forecast import direct
            action,times,scores = direct(self.h,self.price,j,retained,groups==6)
        else:
            times,scores = [],{}
            if self.mode == "raw":
                action = "wait"
            elif self.mode == "advance" or (self.mode in ("switch3","switch4") and j>=int(self.mode[-1])):
                action = "buy"
            else:
                action = "harvest"
        self.action = action
        return dict(status=status,action=action,retained=retained,groups=groups,times=times,scores=scores)

    def acquire(self,panel):
        hist = History.restore(self.pending)
        if hist.append(panel):
            self.active,_ = make_artifact("direct",hist)
            self.pending = b""
        else:
            self.pending = hist.snapshot()

    def request(self,j):
        artifact = self.active if j < self.h else RAW
        xs = list(range(256)) if artifact == RAW else sorted(artifact[1][32:])
        return artifact,xs

    def release(self,j,artifact,xs,answers):
        blob,proof = artifact
        result = machine.fit(blob,xs,answers)
        gate.release(blob,proof,result,xs,answers,j<self.h)
        served = machine.service(blob,result,j)
        if j < self.h and artifact == RAW and self.action == "harvest":
            self.acquire(result)
        return result,served
