"""Build and qualify actual images, then serve the locked workload through pipes."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from experiments.distinction_014a.stages import read, write
from experiments.distinction_014d.build import build as original_build
from .bundle import assemble
from .verify import HERE, OLD, MODES, inspect_image, qualification, require, require_actions

INSTRUMENT = HERE/"isolated.py"
PREPARATION = (HERE/"bundle.py", HERE/"verify.py", HERE/"study.py", INSTRUMENT,
               OLD.with_name("distinction_014c")/"verify.py", OLD.with_name("distinction_014a")/"audit.py")


def measured(fn, *args):
    ticks = 0
    files = {str(p) for p in PREPARATION}
    def trace(frame, event, arg):
        nonlocal ticks
        if event == "call" and frame.f_code.co_filename not in files:
            return None
        if event == "line":
            ticks += 1
        return trace
    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        result = fn(*args)
    finally:
        sys.settrace(previous)
    return result, ticks


def command(task, path, digest, *args):
    return [sys.executable,"-I","-S",str(INSTRUMENT),task,str(path),digest,*map(str,args)]


def qualify(path, mode, digest):
    members = inspect_image(path,mode)
    cases, expected, counts = qualification(mode)
    wire = json.dumps(cases,separators=(",",":")).encode()
    proc = subprocess.run(command("qualify",path,digest),input=wire,capture_output=True,check=True,cwd=path.parent)
    answers = json.loads(proc.stdout)
    require_actions(answers,expected)
    meter = json.loads(proc.stderr)
    require(set(meter["executed"]) <= set(members), "qualification escaped image")
    return dict(members=members,cases=counts,answers_sha256=sha256(proc.stdout).hexdigest(),
                qualification_work=sum(meter["work"].values()),qualification_io=len(wire)+len(proc.stdout))


def prepare(folder):
    program, acquisition = original_build()
    require(program == (HERE.parents[1]/"vce/acquisition.vdr").read_bytes()
            and acquisition == read(OLD/"evidence","build"), "original build invoice")
    images = {}
    for mode in MODES:
        path = folder/(mode+".pyz")
        (content, inputs), build_work = measured(assemble,mode)
        path.write_bytes(content)
        digest = sha256(content).hexdigest()
        certificate, check_work = measured(qualify,path,mode,digest)
        prep = dict(original_acquisition=acquisition["total"] if mode in ("embedded","separate") else 0,
                    tooling_delivery_and_install=2*sum(p.stat().st_size for p in PREPARATION),
                    package_input_read=inputs,package_write=len(content),qualification_image_read=len(content),
                    digest_generation_read=len(content),registration=32,pack_work=build_work,
                    verifier_work=check_work,integrated_execution=certificate["qualification_work"],
                    qualification_io=certificate["qualification_io"])
        images[mode] = dict(sha256=digest,bytes=len(content),preparation=prep,**certificate)
    return images


def session(path, image, world):
    h, price = world["horizon"], world["price"]
    started = time.perf_counter_ns()
    args = command("fleet",path,image["sha256"],h,price)
    steps = []
    index = 0
    with subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                          text=True,cwd=path.parent) as proc:
        try:
            for j in range(h+1):
                events = []
                target = False
                while True:
                    line = proc.stdout.readline()
                    if not line:
                        raise ValueError("worker stopped: "+proc.stderr.read())
                    req = json.loads(line)
                    require(req["job"]==j, "job order")
                    if req["kind"]=="release":
                        require(target,"release without target")
                        steps.append(dict(events=events,release=req))
                        break
                    if req["kind"]=="source":
                        require(not target and j<h and req["index"]==index and index<3,"source access")
                        answer = world["source"][index]
                        index += 1
                    else:
                        xs = req["xs"]
                        require(req["kind"]=="target" and not target and len(xs) in (8,256) and
                                xs==sorted(set(xs)) and all(type(x) is int and 0<=x<256 for x in xs),"target access")
                        value = int.from_bytes(bytes.fromhex(world["target"][j]),"little")
                        answer = [(value >> x) & 1 for x in xs]
                        target = True
                    events.append(dict(request=req,answer=answer))
                    proc.stdin.write(json.dumps(answer)+"\n")
                    proc.stdin.flush()
            proc.stdin.close()
            require(not proc.stdout.read(),"unexpected request")
            stderr = proc.stderr.read()
            _, status, usage = os.wait4(proc.pid,0)
            proc.returncode = os.waitstatus_to_exitcode(status)
            require(proc.returncode==0,"worker failure")
            meter = json.loads(stderr)
        finally:
            if proc.poll() is None:
                proc.kill()
    physical = dict(wall_ns=time.perf_counter_ns()-started,cpu_seconds=usage.ru_utime+usage.ru_stime,
                    max_rss_kib=usage.ru_maxrss)
    return dict(steps=steps,meter=meter),physical


def deploy(folder, images, worlds):
    runs, timing = [], []
    for w in worlds:
        arms, observed = {}, {}
        for mode in MODES:
            arms[mode],observed[mode] = session(folder/(mode+".pyz"),images[mode],w)
        runs.append(arms)
        timing.append(observed)
    return runs,timing


def main():
    phase, folder = sys.argv[1], Path(sys.argv[2]).resolve()
    folder.mkdir(exist_ok=True)
    if phase == "prepare":
        write(folder,"images",prepare(folder))
    elif phase == "deploy":
        runs,physical = deploy(folder,read(folder,"images"),read(OLD/"evidence","opening")["worlds"])
        write(folder,"runs",runs)
        write(folder,"runtime",physical)
    else:
        raise ValueError("unknown phase")


if __name__ == "__main__":
    main()
