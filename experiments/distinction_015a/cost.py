from collections import Counter
from contextlib import contextmanager
from pathlib import Path
import resource
import time

from .common import pack


class Bill:
    def __init__(self):
        self.start=time.perf_counter_ns(),time.process_time_ns()
        self.ticks=Counter()
        self.times={}
        self.latencies=[]
        self.bytes={}

    def fee(self,k,n):
        self.ticks[k]+=n

    @contextmanager
    def phase(self,name):
        start=time.perf_counter_ns(),time.process_time_ns()
        try:
            yield
        finally:
            times=self.times.setdefault(name,[0,0])
            times[0]+=time.perf_counter_ns()-start[0]
            times[1]+=time.process_time_ns()-start[1]

    def logical(self):
        return dict(charges=dict(self.ticks),total=sum(self.ticks.values()),storage=self.bytes,
                    experimental_model_calls=0,paid_calls=0,gpu_ns=0)

    def measured(self):
        return dict(worker_wall_ns=time.perf_counter_ns()-self.start[0],worker_cpu_ns=time.process_time_ns()-self.start[1],
                    phase_wall_cpu_ns=self.times,query_wall_ns=self.latencies,
                    peak_process_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
