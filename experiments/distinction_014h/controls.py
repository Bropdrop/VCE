"""Exercise broken artifacts and records through the same acceptance paths."""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
from zipfile import ZipFile
from experiments.distinction_014c.verify import require
from experiments.distinction_014g.study import qualify, session
from .certify import ENGINE, check_record, inspect_image
from .study import G
from .verify import confirm_report, one_host


def rewrite(data, transform):
    out = BytesIO()
    with ZipFile(BytesIO(data)) as src, ZipFile(out, "w") as dst:
        for info in src.infolist():
            content = src.read(info)
            dst.writestr(info, transform(content) if info.filename == ENGINE else content)
    return out.getvalue()


def controls(folder, images, opening, runs, assessment):
    outcomes = {}
    def reject(name, failure, fn, *args):
        try:
            fn(*args)
        except ValueError as exc:
            require(str(exc) == failure, f"{name}: unrelated rejection: {exc}")
            outcomes[name] = str(exc)
        else:
            raise ValueError("accepted control " + name)
    image = (folder/"native_deep.pyz").read_bytes()
    direct = (folder/"direct.pyz").read_bytes()
    meta = images["native_deep"]
    path = folder/"changed.pyz"
    changed = rewrite(image, lambda src: src.replace(b"self.price <= 24", b"self.price <= 23", 1))
    require(image != changed, "missing boundary mutation")
    path.write_bytes(changed)
    proc = subprocess.run([sys.executable, "-I", "-S", str(G/"isolated.py"), "qualify", str(path), meta["sha256"]],
                          input=b"[]", capture_output=True)
    require(proc.returncode != 0 and b"untrusted host image" in proc.stderr and not proc.stdout, "stale digest accepted")
    outcomes["stale_digest"] = "rejected before serving"
    reject("changed_price_cut", "qualification actions", qualify, "deep", path, sha256(changed).hexdigest())

    changed = rewrite(image, lambda src: src.replace(b"if self.h == 2:", b"if callable(self) or self.h == 2:", 1))
    reject("external_call", "non-native decision or hidden side effect", inspect_image, "native_deep", changed,
           direct, images["direct"]["sha256"])
    record = deepcopy(meta["certificate"])
    record[0][-1] = "0"*97
    reject("false_semantics", "wrong model row", check_record, "native_deep", record)
    host = opening["hosts"][0]
    broken = deepcopy(runs[0]["native_deep"])
    del broken["fleets"][0]["events"][-1]
    reject("missing_release", "missing release", one_host, "native_deep", meta, host, broken, {})
    broken = dict(runs[0]["native_deep"])
    broken["meter"] = dict(broken["meter"], launches={"0":[{}]})
    reject("undeclared_launch", "runtime routing or worker execution", one_host, "native_deep", meta, host, broken, {})
    undercharged = deepcopy(assessment)
    undercharged["arms"]["native_deep"]["invoice"]["digest_read"] = 0
    reject("waived_authentication", "incomplete deployment bill", confirm_report, assessment, undercharged)
    with TemporaryDirectory() as blank:
        alone = Path(blank)/"controller.pyz"
        alone.write_bytes(image)
        result, _ = session(alone, meta["sha256"], host[:1], observe=False)
        require(result["fleets"] == runs[0]["deep"]["fleets"][:1], "standalone decisions require an auxiliary")
        require(set(Path(blank).iterdir()) == {alone}, "standalone controller wrote extra state")
    outcomes["sole_archive"] = "served one complete fleet and sentinel with no backing file"
    return outcomes
