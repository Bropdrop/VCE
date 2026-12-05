"""Local custody and replay. Commit every request to a journal before replying."""
import hashlib
import json
from pathlib import Path
import secrets
import os
import time
import subprocess
import sys
from experiments.distinction_014a.stages import read,write
from experiments.distinction_014a.trial import encode
from .worker import MODES
from .supplier import allocate


def session(mode,world,journal,timings=None,budget=3):
    start=time.perf_counter_ns()
    h,price=world["horizon"],world["price"]
    trace=[]
    source_count=0
    with subprocess.Popen([sys.executable,"-m","experiments.distinction_014d.worker"],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        try:
            def send(obj):
                p.stdin.write(json.dumps(obj)+"\n")
                p.stdin.flush()
            send([mode,h,price,budget])
            for j in range(h+1):
                events=[]
                requested=False
                while True:
                    req=json.loads(p.stdout.readline())
                    if req["job"]!=j:
                        raise ValueError("out-of-order job")
                    if req["kind"]=="release":
                        if not requested:
                            raise ValueError("release without receipt")
                        trace.append(dict(events=events,release=req))
                        break
                    journal.write(encode(req))
                    journal.flush()
                    if req["kind"]=="source":
                        if j==h or requested or req["index"]!=source_count or source_count>=3:
                            raise ValueError("source access")
                        answer=world["source"][source_count]
                        source_count+=1
                    elif req["kind"]=="target":
                        xs=req["xs"]
                        if requested or len(xs) not in (8,256) or xs!=sorted(set(xs)) or any(type(x)!=int or not 0<=x<256 for x in xs):
                            raise ValueError("target access")
                        requested=True
                        table=int.from_bytes(bytes.fromhex(world["target"][j]),"little")
                        answer=[(table>>x)&1 for x in req["xs"]]
                    else:
                        raise ValueError("interface")
                    events.append(dict(request=req,answer=answer))
                    send(answer)
            p.stdin.close()
            trailer=p.stdout.read()
            _,status,usage=os.wait4(p.pid,0)
            p.returncode=os.waitstatus_to_exitcode(status)
            if timings is not None:
                timings.append(dict(mode=mode,wall_ns=time.perf_counter_ns()-start,
                                    cpu_seconds=usage.ru_utime+usage.ru_stime,max_rss_kib=usage.ru_maxrss))
            if trailer or p.returncode!=0:
                raise ValueError("worker failed")
        finally:
            if p.poll() is None:
                p.kill()
    return trace


def run(worlds,journal,timings=None):
    return [{mode:session(mode,w,journal,timings) for mode in MODES} for w in worlds]


def main():
    phase,output,workspace=sys.argv[1:]
    e,private=Path(output),Path(workspace)
    if phase=="allocate":
        private.mkdir(mode=0o700,exist_ok=False)
        seed=secrets.token_hex(32)
        worlds,commits=allocate(seed)
        write(private,"opening",dict(seed=seed,worlds=worlds))
        write(e,"commitments",commits)
    elif phase=="submit":
        path=private/"requests.jsonl"
        timings=[]
        with path.open("xb") as journal:
            runs=run(read(private,"opening")["worlds"],journal,timings)
        write(private,"runtime",timings)
        write(e,"runs",runs)
        write(e,"requests_sha256",hashlib.sha256(path.read_bytes()).hexdigest())
    else:
        raise ValueError("unknown phase")


if __name__=="__main__":
    main()
