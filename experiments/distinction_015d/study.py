"""Two separately metered subprocesses generate and independently verify the audit."""
import argparse
import csv
import json
import resource
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from .inputs import HERE, encode, load, require

FILES = ("audit.json", "priority.csv")


def write(path, value):
    path.write_bytes(encode(value) + b"\n")


def phase(name, out):
    start = time.process_time_ns(), time.perf_counter_ns()
    work = Counter()
    cases, historic = load(work)
    if name == "generate":
        from . import audit
        report, rows = audit.run(cases,historic,work)
        write(out/FILES[0],report)
        audit.write_priority(out/FILES[1],rows)
        work["evidence_bytes_written"] += sum((out/f).stat().st_size for f in FILES)
    else:
        from .verify import verify
        report = json.loads((out/FILES[0]).read_bytes())
        with (out/FILES[1]).open(encoding="utf8",newline="") as stream:
            rows = list(csv.DictReader(stream))
        work["evidence_bytes_read"] += sum((out/f).stat().st_size for f in FILES)
        verify(cases,historic,report,rows,work)
    write(out/(name+"-units.json"),dict(work))
    write(out/(name+"-meter.json"),dict(cpu_ns=time.process_time_ns()-start[0],wall_ns=time.perf_counter_ns()-start[1],
          peak_rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


def trial(out, compare):
    from .controls import run
    require(not out.exists() or not any(out.iterdir()), "use an empty output directory")
    out.mkdir(parents=True,exist_ok=True)
    for p in ("generate","verify"):
        subprocess.run([sys.executable,"-B","-m","experiments.distinction_015d.study",p,"--work",str(out)],check=True)
    units = {p:json.loads((out/(p+"-units.json")).read_bytes()) for p in ("generate","verify")}
    shipped = sum((HERE/f).stat().st_size for f in ("inputs.py","audit.py","verify.py","study.py"))
    total = shipped+sum(sum(row.values()) for row in units.values())
    write(out/"invoice.json",dict(units=units,installed_source_bytes=shipped,total_proxy_ticks=total,
          new_grades=0,assessor_requests=0,retrieval_queries=0,index_builds=0,experimental_model_calls=0,paid_calls=0))
    write(out/"controls.json",run())
    if compare:
        for f in (*FILES,"invoice.json","controls.json"):
            require((out/f).read_bytes()==(HERE/"evidence"/f).read_bytes(), "replay mismatch: "+f)
    data = json.loads((out/"audit.json").read_bytes())
    print(json.dumps(dict(macro=data["macro"],joint_example=data["joint_example"],ticks=total),indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action",choices=("generate","verify","measure","replay"))
    p.add_argument("--work",type=Path)
    args = p.parse_args()
    if args.action in ("generate","verify"):
        require(args.work is not None,"supply --work")
        phase(args.action,args.work)
    elif args.work:
        trial(args.work,args.action=="replay")
    else:
        with tempfile.TemporaryDirectory() as tmp:
            trial(Path(tmp),args.action=="replay")
