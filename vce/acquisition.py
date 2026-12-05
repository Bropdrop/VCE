"""Stateful acquisition advisor. Each instance belongs to one immutable fleet contract."""
from experiments.distinction_014c.forecast import direct

PLANNER_BYTES = 779
MODES = ("hand","guard","inline")


class Advisor:
    def __init__(self, mode, horizon, price, budget=3, code=None):
        if mode not in MODES or type(horizon) is not int or horizon not in (2,8,16):
            raise ValueError("unsupported policy or horizon")
        if type(price) is not int or not 16 <= price <= 112 or type(budget) is not int or not 0 <= budget <= 3:
            raise ValueError("invalid price or call budget")
        self.mode, self.h, self.p = mode,horizon,price
        self.budget, self.calls, self.last = budget,0,-1
        self.guard = None
        if mode in ("guard","inline"):
            from .guard_vm import Guard
            self.guard = Guard(code)

    def decide(self, j, retained, sizes):
        if type(j) is not int or j not in (0,3,4) or not self.last < j < self.h:
            raise ValueError("invalid or repeated decision epoch")
        if type(retained) is not int or not 0 <= retained <= j or not 1 <= len(sizes) < 8:
            raise ValueError("invalid unresolved history")
        if any(type(n) is not int or n <= 0 for n in sizes) or sum(sizes) != 256:
            raise ValueError("invalid group sizes")
        if (retained == 0 and sizes != [256]) or len(sizes) > 2**retained:
            raise ValueError("inconsistent history")
        self.last = j
        if retained == j and j and sorted(sizes) != [32]*4+[64]*2:
            return "wait","outside_forecast",0
        a,times,scores = direct(self.h,self.p,j,retained,len(sizes)==6)
        if retained != j:
            return a,"missing_prefix",0
        quote = 256 if self.calls else 256+2*PLANNER_BYTES+1+(self.h-j+1)*((PLANNER_BYTES+7)//8)
        if self.mode in ("guard","inline"):
            flags = self.guard.flags(self.h,self.p,j)
            if self.mode=="inline":
                return ("harvest" if flags & 1 else a),"inline",quote
            if not flags & (4 if self.calls else 2):
                return a,"skip_by_program",quote
        else:
            end = next((k for k in (3,4) if j < k < self.h),self.h)
            floor = 35*sum(12700*(min(t,end)-j)+5000*(t<=end) for t in times)
            if end==self.h or a=="harvest" or scores[a]-floor <= 35*len(times)*quote:
                return a,"skip_by_bound",quote
        if self.calls >= self.budget:
            return a,"budget_exhausted",quote
        from experiments.distinction_014c.planning import decide
        self.calls += 1
        return decide(self.h,self.p,j,retained,len(sizes)==6)[0],"invoked",quote
