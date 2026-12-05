"""Host-specific supplementary measurements; all eight operational paths run in each repeat."""
import platform
import resource
import sys
import time
from .wire import EVID,HERE,save
from .run import score


def measure():
    start=time.perf_counter()
    times=[score(EVID,clock=True) for _ in range(3)]
    save(HERE,"runtime",dict(python=sys.version.split()[0],system=platform.system(),architecture=platform.machine(),
         operational_fleet_nanoseconds=times,elapsed_seconds=round(time.perf_counter()-start,3),
         peak_process_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
         scope="Three cold contract rebuilds per arm in one process. Timed calls include controller, acquisition, verification and service. Evaluator packet generation, reference audit and published evidence I/O excluded. Order rotates across jobs. Module imports, OS cache and scheduling are uncontrolled."))


if __name__=="__main__":
    measure()
