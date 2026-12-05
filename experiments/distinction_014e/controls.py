"""Fault injection in disposable copies of the runnable deployment and its evidence."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from .study import command, qualify
from .verify import check_run, inspect_image, require


def rewrite(original, target, change, extra=None):
    with ZipFile(original) as source, ZipFile(target,"w") as dest:
        for name in source.namelist():
            data = source.read(name)
            if name.endswith("/engine.py"):
                data = change(data)
            dest.writestr(name,data)
        if extra:
            dest.writestr(extra,b"")


def controls(folder, images, worlds, runs, prior):
    image = folder/"embedded.pyz"
    corrupt = folder/"fault.pyz"
    expected = images["embedded"]
    results = {}

    def rejects(label, fn, message):
        try:
            fn()
        except ValueError as error:
            require(str(error)==message, "unexpected rejection "+str(error))
            results[label] = message
        else:
            raise AssertionError("accepted control "+label)

    rewrite(image,corrupt,lambda src:src.replace(b"PROGRAM = b'VDR1", b"PROGRAM = b'VDR9"))
    # repr uses single quotes unless the compiled instructions require a different delimiter.
    rejects("different_embedded_program",lambda:inspect_image(corrupt,"embedded"),"embedded program identity")
    stale = subprocess.run(command("fleet",corrupt,expected["sha256"],16,90),input=b"",capture_output=True)
    require(stale.returncode and b"image digest mismatch" in stale.stderr and not stale.stdout,"digest bypass")
    results["stale_approval"] = "rejected before first request"

    rewrite(image,corrupt,lambda src:src.replace(b"if flags & 1:",b"if flags & 0:"))
    rejects("valid_bytes_wrong_interpreter",lambda:qualify(corrupt,"embedded",sha256(corrupt.read_bytes()).hexdigest()),
            "integrated action certificate")
    rewrite(image,corrupt,lambda src:src,extra="vce/guard_vm.py")
    rejects("unbilled_runtime",lambda:inspect_image(corrupt,"embedded"),"image closure")
    rewrite(image,corrupt,lambda src:src.replace(b"gate.release(blob,proof,result,xs,answers,j<self.h)",b"pass"))
    rejects("removed_release_gate",lambda:inspect_image(corrupt,"embedded"),"protected engine methods")

    for h,p in ((1,90),(16,113)):
        bad = subprocess.run([sys.executable,"-I","-S",str(image),str(h),str(p),"--first"],capture_output=True)
        require(bad.returncode and not bad.stdout and b"unsupported" in bad.stderr, "domain bypass")
    results["invalid_contracts"] = 2
    w, row, ref = worlds[0], runs[0]["embedded"], prior[0]["deep"]
    for name, mutate in (("missing_sentinel",lambda r:r["steps"].pop()),
                         ("fabricated_readout",lambda r:r["steps"][0]["release"].update(readout="")),
                         ("false_planner_call",lambda r:r["meter"].update(deep_calls=1))):
        fake = deepcopy(row)
        mutate(fake)
        message = "planner call count" if name=="false_planner_call" else "purchase, target or protected release"
        rejects(name,lambda:check_run("embedded",w,fake,ref,expected),message)
    return results
