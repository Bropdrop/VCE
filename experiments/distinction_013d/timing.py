"""Supplementary timings of real cold fleets including file reads, writes and teardown."""
import json
import platform
import resource
import time
from .wire import EVID
from .run import experiment,opened


def measure():
    plans,batches=opened(EVID)
    samples=[]
    start=time.perf_counter()
    for offset in (0,3,7):
        actual,_,_,ns=experiment(EVID,batches,plans,offset)
        if actual!=plans:
            raise ValueError("timed decision drift")
        samples.append(ns)
    return dict(four_fleet_nanoseconds=samples,wall_seconds=round(time.perf_counter()-start,3),
                peak_process_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                system=platform.system(),architecture=platform.machine(),python=platform.python_version(),
                scope="In-memory input and oracle responses. Fresh central and destination directories per arm per fleet, including teardown, setup, acquisition, real file-backed cache and execution. Includes event instrumentation, excludes evaluator traffic generation, independent scientific audit and publication I/O. Same process and OS cache, no network round-trip or fsync durability measurement.")


if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True))
