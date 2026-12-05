"""Prepare sealed images using public inputs, then execute independent warm streams."""
from collections import Counter
from hashlib import sha256
import lzma
from pathlib import Path
import secrets
import sys
from time import perf_counter_ns

from experiments.distinction_014a.stages import read, write
from experiments.distinction_014a.trial import encode
from experiments.distinction_014f.study import seal
from experiments.distinction_014f.supplier import workloads
from experiments.distinction_014g.images import build as previous
from experiments.distinction_014g.study import qualify, session
from .certify import check_record, inspect_image
from .images import HERE, ROOT, NEW, PRIOR, MODES, build

G = HERE.with_name("distinction_014g")
F = HERE.with_name("distinction_014f")
C = HERE.with_name("distinction_014c")
E = HERE.with_name("distinction_014e")
A = HERE.with_name("distinction_014a")
TOOLS = (HERE/"study.py", HERE/"images.py", HERE/"compiler.py", HERE/"certify.py",
         F/"images.py", E/"bundle.py", E/"verify.py", G/"study.py", G/"isolated.py",
         C/"verify.py", A/"audit.py", A/"trial.py", ROOT/"vce/guard_version.py")


def measured(files, fn, *args):
    paths = {str(path) for path in files}
    counts = Counter()
    def trace(frame, event, arg):
        path = frame.f_code.co_filename
        if path not in paths:
            return None
        if event == "line":
            counts[Path(path).parent.name + "/" + Path(path).name] += 1
        return trace
    before = sys.gettrace()
    sys.settrace(trace)
    try:
        value = fn(*args)
    finally:
        sys.settrace(before)
    return value, dict(counts)


def prepare(folder):
    prior = read(G/"evidence", "images")
    result = {}
    for mode in PRIOR:
        image, worker, _ = previous(mode)
        path = folder / (mode + ".pyz")
        path.write_bytes(image)
        if worker:
            (folder/"worker.py").write_bytes(worker)
        if sha256(image).hexdigest() != prior[mode]["sha256"]:
            raise ValueError("comparator changed")
        result[mode] = prior[mode]
    direct = (folder/"direct.pyz").read_bytes()
    for mode in NEW:
        # Deployment of each arm is a separate counterfactual. Buy all its tools once.
        files = TOOLS if mode == "fused" else TOOLS + (C/"forecast.py",)
        if mode == "native_deep":
            files += (C/"planning.py",)
        (image, reads, record), construction = measured(files, build, mode)
        path = folder/(mode + ".pyz")
        path.write_bytes(image)
        digest = sha256(image).hexdigest()
        (members, closure) = measured(files, inspect_image, mode, image, direct, prior["direct"]["sha256"])
        count, rows = measured(files, check_record, mode, record)
        kind = "direct" if mode == "native_direct" else "deep"
        (cases, wire, meter), qualification = measured(files, qualify, kind, path, digest)
        if meter["launches"] or meter["dispatch"]:
            raise ValueError("qualification required a runtime")
        bill = dict(acquisition=read(HERE.with_name("distinction_014d")/"evidence", "build")["total"]
                    if mode == "fused" else 0, tooling=2*sum(p.stat().st_size for p in files),
                    package_reads=reads, package_write=len(image), digest_and_check_reads=2*len(image),
                    base_audit_read=len(direct), certificate_write_and_read=2*len(encode(record)), registration=32,
                    build_work=sum(construction.values()), closure_work=sum(closure.values()),
                    certificate_work=sum(rows.values()), checker_work=sum(qualification.values()),
                    qualification_work=sum(sum(w.values()) for w in meter["work"].values()), qualification_io=wire)
        result[mode] = dict(bytes=len(image), sha256=digest, members=members, worker_bytes=0, cases=cases,
                            bill=bill, certificate=record, certified_rows=count,
                            metering=dict(build=construction, closure=closure, certificate=rows, qualify=qualification))
    return result


def workload(label, folder):
    data = G/"evidence" if label == "014g_fresh" else folder
    return read(data, "opening"), read(data, "commitments")


def deploy(folder, label, images, opening, measure):
    runs, times = [], []
    for i, host in enumerate(opening["hosts"]):
        results, physical = {}, {}
        for mode in (MODES if i == 0 else reversed(MODES)):
            path = folder/(mode + ".pyz")
            result, observed = session(path, images[mode]["sha256"], host)
            results[mode] = result
            if measure:
                plain, usage = session(path, images[mode]["sha256"], host, observe=False)
                if plain["fleets"] != result["fleets"]:
                    raise ValueError("standalone transcript differs")
                physical[mode] = dict(standalone=usage, instrumented=observed)
        runs.append(results)
        times.append(physical)
    (folder/(label+".json.xz")).write_bytes(lzma.compress(encode(runs), preset=2))
    if measure:
        write(folder, label+"_timing", times)


def main():
    phase, location = sys.argv[1:]
    folder = Path(location).resolve()
    folder.mkdir(exist_ok=True)
    if phase == "prepare":
        start = perf_counter_ns()
        write(folder, "images", prepare(folder))
        print("Preparation wall seconds", (perf_counter_ns()-start)/1e9)
    elif phase == "allocate":
        if (folder/"opening.json").exists():
            raise ValueError("already allocated")
        seed = secrets.token_hex(32)
        hosts = workloads(seed)
        write(folder, "opening", dict(seed=seed, hosts=hosts))
        write(folder, "commitments", seal(seed, hosts))
    elif phase == "deploy":
        for label in ("014g_fresh", "new"):
            opening, _ = workload(label, folder)
            deploy(folder, label, read(folder, "images"), opening, True)
    else:
        raise ValueError("unknown phase")


if __name__ == "__main__":
    main()
