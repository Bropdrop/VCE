"""Build, seal and drive actual installed controllers through purchase/release pipes."""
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
from experiments.distinction_014a.stages import read,write
from experiments.distinction_014a.trial import encode
from experiments.distinction_014e.verify import qualification
from experiments.distinction_014f.study import seal
from experiments.distinction_014f.supplier import workloads
from .images import HERE,F,MODES,build

PREP=(HERE/"study.py",HERE/"images.py",F/"images.py",F.with_name("distinction_014e")/"bundle.py",
      HERE/"isolated.py",F.with_name("distinction_014e")/"verify.py",F.with_name("distinction_014c")/"verify.py",
      F.with_name("distinction_014a")/"audit.py")


def check(ok,message):
    if not ok:
        raise ValueError(message)


def measured(fn,*args):
    paths={str(p) for p in PREP}
    ticks=0
    def trace(frame,event,arg):
        nonlocal ticks
        if event=="call" and frame.f_code.co_filename not in paths:
            return None
        if event=="line":
            ticks+=1
        return trace
    sys.settrace(trace)
    try:
        value=fn(*args)
    finally:
        sys.settrace(None)
    return value,ticks


def qualify(mode,path,digest):
    inputs,expected,cases=qualification(mode if mode in ("direct","history") else "deep")
    data=json.dumps(inputs,separators=(",",":")).encode()
    args=[sys.executable,"-I","-S",str(HERE/"isolated.py"),"qualify",str(path),digest]
    proc=subprocess.run(args,input=data,capture_output=True,cwd=path.parent,check=True)
    check(json.loads(proc.stdout)==expected,"qualification actions")
    meter=json.loads(proc.stderr)["meter"]
    return cases,len(data)+len(proc.stdout),meter


def prepare(folder):
    archived=read(F/"evidence","images")
    records={}
    for mode in MODES:
        (image,worker,reads),lines=measured(build,mode)
        file=folder/(mode+".pyz")
        file.write_bytes(image)
        size=len(worker)
        if worker:
            (folder/"worker.py").write_bytes(worker)
        digest=sha256(image).hexdigest()
        (cases,wire,report),verifying=measured(qualify,mode,file,digest)
        routes=report["dispatch"].get("-1",[])
        launched=report["launches"].get("-1",[])
        check(all(r["reason"]!="fallback" for r in routes),"qualification fallback")
        check(all(v["reaped"] and v["parent_ok"] and v["status"]==0 and v["seals"]==15 and
                  v["digest"]==sha256(worker).hexdigest() and v["isolated"] for v in launched),"qualification lifetime")
        runner_lines=sum(sum(v.values()) for v in report["work"].values())
        if mode in archived:
            check(digest==archived[mode]["sha256"] and cases==archived[mode]["cases"],"changed comparator")
            bill=archived[mode]["bill"]
        else:
            bill=dict(tooling=2*sum(p.stat().st_size for p in PREP),package_reads=reads,package_write=len(image)+size,
                      digest_and_check_reads=2*(len(image)+size),registration=32*(1+bool(size)),build_work=lines,
                      checker_work=verifying,qualification_work=runner_lines,qualification_io=wire,
                      helper_work=sum(r["work"] for r in routes),qualification_loads=sum(
                          4*size+(size+7)//8+256+1+9+sum(1+len(s) for s in v["args"]) for v in launched))
        with ZipFile(file) as z:
            members=sorted(z.namelist())
        records[mode]=dict(sha256=digest,bytes=len(image),members=members,cases=cases,qualification_calls=len(launched),
                           worker_bytes=size,worker_digest=sha256(worker).hexdigest() if size else None,bill=bill)
    return records


def session(image,digest,host,observe=True):
    start=time.perf_counter_ns()
    args=[sys.executable,"-I","-S",str(HERE/"isolated.py"),"fleet",str(image),digest]
    if not observe:
        check(sha256(image.read_bytes()).hexdigest()==digest,"untrusted standalone image")
        args=[sys.executable,"-I","-S",str(image)]
    rows=[]
    with tempfile.TemporaryFile() as errors,subprocess.Popen(args,cwd=image.parent,stdin=subprocess.PIPE,
                                                   stdout=subprocess.PIPE,stderr=errors) as proc:
        def send(value):
            proc.stdin.write(encode(value))
            proc.stdin.flush()
        def receive():
            line=proc.stdout.readline()
            if not line:
                errors.seek(0)
                raise ValueError("incomplete worker: "+errors.read().decode()[-1500:])
            return json.loads(line)
        try:
            for f,w in enumerate(host):
                h=w["horizon"]
                send([h,w["price"],len(host)-1-f])
                events=[]
                source=0
                for j in range(h+1):
                    target=False
                    while True:
                        q=receive()
                        check(q["job"]==j,"out-of-order message")
                        if q["kind"]=="release":
                            check(target,"missing target")
                            events.append(q)
                            break
                        if q["kind"]=="source":
                            check(not target and j<h and q["index"]==source and source<3,"source access")
                            answer=w["source"][source]
                            source+=1
                        else:
                            xs=q["xs"]
                            check(q["kind"]=="target" and not target and len(xs) in (8,256) and
                                  xs==sorted(set(xs)) and all(type(x) is int and 0<=x<256 for x in xs),"target access")
                            table=int.from_bytes(bytes.fromhex(w["target"][j]),"little")
                            answer=[table>>x&1 for x in xs]
                            target=True
                        events.append(dict(request=q,answer=answer))
                        send(answer)
                end=receive()
                check(end["kind"]=="end","missing completion")
                rows.append(dict(events=events,end=end))
            proc.stdin.close()
            check(not proc.stdout.read(),"unexpected output")
            _,status,usage=os.wait4(proc.pid,0)
            proc.returncode=os.waitstatus_to_exitcode(status)
            check(proc.returncode==0,"failed controller")
            errors.seek(0)
            observation=json.load(errors) if observe else dict(meter={},physical={})
        finally:
            if proc.poll() is None:
                proc.kill()
    physical=observation["physical"]
    physical.update(wall_ns=time.perf_counter_ns()-start,cpu_including_children_seconds=usage.ru_utime+usage.ru_stime,
                    max_rss_kib=usage.ru_maxrss)
    return dict(fleets=rows,meter=observation["meter"]),physical


def deploy(folder,images,opening):
    runs,physical=[],[]
    for host in opening["hosts"]:
        arms,usage={},{}
        for mode in MODES:
            arms[mode],usage[mode]=session(folder/(mode+".pyz"),images[mode]["sha256"],host)
        runs.append(arms)
        physical.append(usage)
    return runs,physical


if __name__=="__main__":
    phase,dirname=sys.argv[1:]
    folder=Path(dirname).resolve()
    folder.mkdir(exist_ok=True)
    if phase=="prepare":
        write(folder,"images",prepare(folder))
    elif phase=="allocate":
        if (folder/"opening.json").exists():
            raise ValueError("already allocated")
        seed=secrets.token_hex(32)
        hosts=workloads(seed)
        write(folder,"opening",dict(seed=seed,hosts=hosts))
        write(folder,"commitments",seal(seed,hosts))
    elif phase=="deploy":
        for name,opening in (("locked",read(F/"evidence","opening")),("fresh",read(folder,"opening"))):
            runs,physical=deploy(folder,read(folder,"images"),opening)
            (folder/(name+".json.xz")).write_bytes(lzma.compress(encode(runs),preset=2))
            write(folder,name+"_runtime",physical)
    else:
        raise ValueError("unknown phase")
