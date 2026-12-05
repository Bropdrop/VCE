"""Separate workload supplier, qualification process, warm event loop and opening."""
from collections import Counter
from hashlib import sha256
import json
import lzma
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from zipfile import ZipFile
from experiments.distinction_014a.stages import read, write
from experiments.distinction_014a.trial import encode
from experiments.distinction_014d.build import build as acquire
from experiments.distinction_014e.verify import qualification
from .images import pack, MODES, HERE
from .supplier import workloads

E = HERE.with_name("distinction_014e")
OLD = HERE.with_name("distinction_014d")
PREP = (HERE/"study.py", HERE/"images.py", E/"bundle.py", E/"verify.py", E/"isolated.py",
        HERE.with_name("distinction_014c")/"verify.py", HERE.with_name("distinction_014a")/"audit.py")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def meter(fn,*args):
    paths = {str(p) for p in PREP}
    ticks = 0
    def trace(f,event,arg):
        nonlocal ticks
        if event=="call" and f.f_code.co_filename not in paths:
            return None
        if event=="line":
            ticks += 1
        return trace
    sys.settrace(trace)
    try:
        result = fn(*args)
    finally:
        sys.settrace(None)
    return result,ticks


def qualify(mode,path,digest):
    ref = mode if mode in ("direct","history") else "deep"
    cases, answers, counts = qualification(ref)
    query = json.dumps(cases,separators=(",",":")).encode()
    proc = subprocess.run([sys.executable,"-I","-S",str(E/"isolated.py"),"qualify",str(path),digest],
                          input=query,capture_output=True,cwd=path.parent,check=True)
    check(json.loads(proc.stdout)==answers,"installed policy qualification")
    return counts,len(query)+len(proc.stdout),sum(json.loads(proc.stderr)["work"].values())


def prepare(folder):
    code, prior = acquire()
    check(sha256(code).hexdigest()==prior["sha256"] and prior==read(OLD/"evidence","build"),"014D acquisition")
    records = {}
    for mode in MODES:
        (image,inputs),work = meter(pack,mode)
        path = folder/(mode+".pyz")
        path.write_bytes(image)
        digest = sha256(image).hexdigest()
        (cases,wire,lines),verify_work = meter(qualify,mode,path,digest)
        with ZipFile(path) as archive:
            members = sorted(archive.namelist())
        bill = dict(acquisition=prior["total"] if mode=="embedded" else 0,tooling=2*sum(p.stat().st_size for p in PREP),
                    package_reads=inputs,package_write=len(image),digest_and_check_reads=2*len(image),
                    registration=32,build_work=work,checker_work=verify_work,qualification_work=lines,qualification_io=wire)
        records[mode] = dict(sha256=digest,bytes=len(image),members=members,cases=cases,bill=bill)
    return records


def seal(seed,hosts):
    def commit(i,j,w):
        salt = sha256(bytes.fromhex(seed)+f"/014F/seal/{i}/{j}".encode()).digest()
        return sha256(salt+encode(w)).hexdigest()
    return [[commit(i,j,w) for j,w in enumerate(host)] for i,host in enumerate(hosts)]


def session(path,digest,fleets):
    start = time.perf_counter_ns()
    args = [sys.executable,"-I","-S",str(HERE/"isolated.py"),str(path),digest]
    rows = []
    with tempfile.TemporaryFile() as errors, subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                                             stderr=errors,cwd=path.parent) as proc:
        def send(x):
            proc.stdin.write(encode(x))
            proc.stdin.flush()
        def receive():
            line = proc.stdout.readline()
            if not line:
                errors.seek(0)
                raise ValueError("worker stopped: "+errors.read().decode()[-2000:])
            return json.loads(line)
        try:
            for t,w in enumerate(fleets):
                h,p = w["horizon"],w["price"]
                send([h,p,len(fleets)-t-1])
                events = []
                source = 0
                for j in range(h+1):
                    target = False
                    while True:
                        q = receive()
                        check(q.get("job")==j,"job order")
                        if q["kind"]=="release":
                            check(target,"release before observation")
                            events.append(q)
                            break
                        if q["kind"]=="source":
                            check(not target and j<h and q["index"]==source and source<3,"source access")
                            answer = w["source"][source]
                            source += 1
                        else:
                            xs = q["xs"]
                            check(q["kind"]=="target" and not target and len(xs) in (8,256) and
                                  xs==sorted(set(xs)) and all(type(x) is int and 0<=x<256 for x in xs),"target access")
                            truth = int.from_bytes(bytes.fromhex(w["target"][j]),"little")
                            answer = [(truth>>x)&1 for x in xs]
                            target = True
                        events.append(dict(request=q,answer=answer))
                        send(answer)
                end = receive()
                check(end["kind"]=="end","fleet completion")
                rows.append(dict(events=events,end=end))
            proc.stdin.close()
            check(not proc.stdout.read(),"unexpected output")
            _,status,usage = os.wait4(proc.pid,0)
            proc.returncode = os.waitstatus_to_exitcode(status)
            check(proc.returncode==0,"failed worker")
            errors.seek(0)
            measured = json.load(errors)
        finally:
            if proc.poll() is None:
                proc.kill()
    return dict(fleets=rows,meter=measured),dict(wall_ns=time.perf_counter_ns()-start,
               cpu_seconds=usage.ru_utime+usage.ru_stime,max_rss_kib=usage.ru_maxrss)


def deploy(folder,images,hosts):
    runs,runtime = [],[]
    for host in hosts:
        arms,physical = {},{}
        for mode in MODES:
            arms[mode],physical[mode] = session(folder/(mode+".pyz"),images[mode]["sha256"],host)
        runs.append(arms)
        runtime.append(physical)
    return runs,runtime


def main():
    phase, dirname = sys.argv[1:]
    folder = Path(dirname).resolve()
    folder.mkdir(exist_ok=True)
    if phase=="prepare":
        write(folder,"images",prepare(folder))
    elif phase=="allocate":
        path = folder/"opening.json"
        if path.exists():
            raise ValueError("allocation already exists")
        seed = secrets.token_hex(32)
        hosts = workloads(seed)
        write(folder,"opening",dict(seed=seed,hosts=hosts))
        write(folder,"commitments",seal(seed,hosts))
    elif phase=="deploy":
        runs,runtime = deploy(folder,read(folder,"images"),read(folder,"opening")["hosts"])
        (folder/"runs.json.xz").write_bytes(lzma.compress(encode(runs),preset=2))
        write(folder,"runtime",runtime)
    else:
        raise ValueError("unknown phase")


if __name__=="__main__":
    main()
