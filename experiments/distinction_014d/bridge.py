"""Connect the actual decision API to the existing certified purchase/serving engine."""
from experiments.distinction_014b.policy import History,RAW
from experiments.distinction_014c.engine import Engine
from vce.acquisition import Advisor


class Guided(Engine):
    def __init__(self,mode,h,p,code,budget):
        super().__init__("direct",h,p)
        self.advisor=Advisor(mode,h,p,budget,code)

    def decide(self,j):
        if self.active!=RAW or j==self.h or j not in (0,3,4):
            return None
        history=History.restore(self.pending)
        sizes=[g.bit_count() for g in history.groups]
        action,reason,quote=self.advisor.decide(j,len(history.panels),sizes)
        self.action=action
        return dict(action=action,reason=reason,quote=quote,retained=len(history.panels),sizes=sizes)
