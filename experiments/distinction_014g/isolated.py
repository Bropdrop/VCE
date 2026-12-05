"""External lifecycle and work observer. Never included in either deployed image."""
from collections import Counter, defaultdict
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import runpy
import subprocess
import sys
import time


def has_child():
    try:
        os.waitid(os.P_ALL,0,os.WEXITED|os.WNOHANG|os.WNOWAIT)
    except ChildProcessError:
        return False
    return True


def main():
    task, archive, digest = sys.argv[1:]
    image=Path(archive).resolve()
    if not sys.flags.isolated or not sys.flags.no_site or sha256(image.read_bytes()).hexdigest()!=digest:
        raise ValueError("untrusted host image")
    root=str(image)+"/"
    sys.path.insert(0,str(image))
    work=defaultdict(Counter)
    snapshots=defaultdict(Counter)
    dispatches=defaultdict(list)
    launches=defaultdict(list)
    active={}
    physical=[]
    fleet=-1
    launching=0
    lookup_started=0

    def trace(f,event,arg):
        nonlocal fleet,launching,lookup_started
        file,name=f.f_code.co_filename,f.f_code.co_name
        if file==subprocess.__file__ and name in ("_execute_child","wait"):
            if name=="_execute_child":
                if event=="call":
                    launching=time.perf_counter_ns()
                elif event=="return":
                    child=f.f_locals["self"]
                    if child.pid:
                        argv=child.args
                        fd=int(argv[3].split("/")[-1])
                        status=Path(f"/proc/{child.pid}/status").read_text().splitlines()
                        parent=int(next(s.split()[1] for s in status if s.startswith("PPid:")))
                        size=os.fstat(fd).st_size
                        row=dict(args=argv[4:],isolated=argv[1:3]==["-I","-S"],parent_ok=parent==os.getpid(),
                                 size=size,digest=sha256(os.pread(fd,size,0)).hexdigest(),seals=fcntl.fcntl(fd,1034))
                        launches[fleet].append(row)
                        active[child.pid]=(row,launching)
            elif event=="return":
                proc=f.f_locals["self"]
                if proc.pid in active and proc.returncode is not None:
                    row,start=active.pop(proc.pid)
                    row.update(status=proc.returncode,reaped=not Path(f"/proc/{proc.pid}").exists())
                    physical.append(dict(child_pid=proc.pid,parent_pid=os.getpid(),exec_to_wait_ns=time.perf_counter_ns()-start,
                                         obtain_to_wait_ns=time.perf_counter_ns()-lookup_started))
            return trace
        if not file.startswith(root):
            return None
        member=file[len(root):]
        if event=="call":
            if member=="stream.py" and name=="serve":
                fleet+=1
            elif member=="backend.py" and name=="obtain":
                lookup_started=time.perf_counter_ns()
            elif member=="controller.py" and name=="emit" and f.f_locals["message"].get("kind")=="release":
                snap=snapshots[fleet]
                snap["releases"]+=1
                snap["live_children"]+=int(has_child())+len(active)
                snap["heavy_imported"]+=int("paid" in sys.modules or "experiments.distinction_014c.planning" in sys.modules)
            elif member.endswith("/planning.py") and name=="decide":
                snapshots[fleet]["planner"]+=1
            elif member=="paid.py" and name=="solve":
                snapshots[fleet]["resident_solve"]+=1
        elif event=="line":
            work[fleet][member]+=1
        elif event=="return" and member=="router.py" and name=="dispatch":
            loc=f.f_locals
            dispatches[fleet].append(dict(j=loc["j"],p=loc["p"],action=arg,reason=loc["reason"],
                                          rule=bytes(loc.get("raw",b"")).hex(),work=loc.get("child_work",0),
                                          memory=len(f.f_globals["rules"]),children=len(active)))
        return trace

    sys.settrace(trace)
    try:
        if task=="fleet":
            runpy.run_path(str(image),run_name="__main__")
        elif task=="qualify":
            from controller import controller
            answers=[]
            for h,p,j,pending in json.load(sys.stdin):
                agent=controller(h,p)
                agent.pending=bytes.fromhex(pending)
                answers.append(agent.decide(j)["action"])
            print(json.dumps(answers))
        else:
            raise ValueError("unknown observer task")
    finally:
        sys.settrace(None)
    if active or has_child():
        raise ValueError("worker survived service")
    usage=resource.getrusage(resource.RUSAGE_CHILDREN)
    report=dict(meter=dict(work=work,snapshots=snapshots,dispatch=dispatches,launches=launches),
                physical=dict(lifetimes=physical,child_cpu_seconds=usage.ru_utime+usage.ru_stime,
                              max_child_rss_kib=usage.ru_maxrss,parent_max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    print(json.dumps(report),file=sys.stderr)


if __name__=="__main__":
    main()
