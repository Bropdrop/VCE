"""Specialize only the private decision implementation of an unchanged stream service."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from experiments.distinction_014f.images import pack
from vce.guard_version import PROGRAM_SHA256
from .compiler import action_tree, emit, exception_source

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENGINE = "experiments/distinction_014c/engine.py"
QUOTES = "experiments/distinction_014c/forecast.py"
NEW = ("native_deep", "native_direct", "fused")
PRIOR = ("direct", "history", "deep", "embedded", "split")
MODES = PRIOR + NEW


def build(mode):
    if mode not in NEW:
        raise ValueError("unknown policy")
    archive, reads = pack("direct")
    with ZipFile(BytesIO(archive)) as z:
        files = {n: z.read(n) for n in z.namelist()}
    reads += len(archive)
    engine = files[ENGINE].decode()
    if mode == "fused":
        code = (ROOT / "vce/acquisition.vdr").read_bytes()
        if sha256(code).hexdigest() != PROGRAM_SHA256:
            raise ValueError("uncertified input program")
        reads += 2 * len(code)
        correction, certificate = exception_source(code)
        site = "            action,times,scores = direct(self.h,self.price,j,retained,groups==6)"
        if engine.count(site) != 1:
            raise ValueError("direct decision site changed")
        engine = engine.replace(site, site + correction)
    else:
        tree, certificate = action_tree(mode)
        start = engine.index('        status = "fixed"')
        end = engine.index("    def acquire", start)
        block = [
            "        if retained == j and j and sorted(g.bit_count() for g in hist.groups) != [32]*4+[64]*2:",
            '            action = "wait"',
            "        else:",
            *emit(tree, "            "),
            "        self.action = action",
            "        return dict(action=action)",
            "", "",
        ]
        engine = engine[:start] + "\n".join(block) + engine[end:]
        del files[QUOTES]
    files[ENGINE] = engine.encode()
    out = BytesIO()
    with ZipFile(out, "w") as z:
        for name, source in sorted(files.items()):
            member = ZipInfo(name)
            member.create_system = 3
            member.external_attr = 0o644 << 16
            z.writestr(member, source)
    return out.getvalue(), reads, certificate
