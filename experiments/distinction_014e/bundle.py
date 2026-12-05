"""Reproducible standalone deployment images. No checkout needed at run time."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
A = "experiments/distinction_014a/"
B = "experiments/distinction_014b/"
C = "experiments/distinction_014c/"
D = "experiments/distinction_014d/"
MODES = ("direct", "deep", "history", "separate", "embedded")
COMMON = (A+"gate.py", A+"machine.py", B+"policy.py", C+"engine.py", C+"forecast.py")
PROGRAM = "vce/acquisition.vdr"
ENTRY = b"from controller import main\nmain()\n"
DIRECT = "from experiments.distinction_014c.engine import Engine\n"
GUIDED = """from experiments.distinction_014d.bridge import Guided
from pkgutil import get_data

def create(h, p):
    return Guided("inline", h, p, get_data("vce", "acquisition.vdr"), 0)
"""
SITE = "            action,times,scores = direct(self.h,self.price,j,retained,groups==6)"
INLINE = """
            if status == "prefix":
                state = 1 << CHECKPOINTS.index((self.h, j))
                for mask, low, high, flags in iter_unpack("4B", PROGRAM[4:]):
                    if mask & state and low <= self.price <= high:
                        if flags & 1:
                            action = "harvest"
                        break"""


def assemble(mode):
    if mode not in MODES:
        raise ValueError("unknown controller")
    names = list(COMMON)
    if mode == "deep":
        names.append(C+"planning.py")
    if mode == "separate":
        names.extend((D+"bridge.py", "vce/acquisition.py", "vce/guard_vm.py",
                      "vce/guard_version.py", PROGRAM))
    files = {name: (ROOT/name).read_bytes() for name in names}
    inputs = sum(map(len, files.values()))
    if mode == "history":
        factory = (ROOT/D/"shortcut.py").read_bytes()
        inputs += len(factory)
    elif mode == "separate":
        factory = GUIDED.encode()
    else:
        policy = "planner" if mode == "deep" else "direct"
        factory = (DIRECT + f'\ndef create(h, p):\n    return Engine("{policy}", h, p)\n').encode()
    if mode == "embedded":
        code = (ROOT/PROGRAM).read_bytes()
        inputs += len(code)
        engine = files[C+"engine.py"].decode()
        if engine.count(SITE) != 1:
            raise ValueError("engine integration site changed")
        constants = ("\nfrom struct import iter_unpack\n"
                     "CHECKPOINTS = ((2,0),(8,0),(8,3),(8,4),(16,0),(16,3),(16,4))\n"
                     f"PROGRAM = {code!r}\n")
        files[C+"engine.py"] = (engine.replace(SITE, SITE+INLINE) + constants).encode()
    for path in tuple(files):
        for parent in Path(path).parents:
            if parent != Path("."):
                files[str(parent/"__init__.py")] = b""
    host = (HERE/"host.py").read_bytes()
    inputs += len(host)
    files.update({"controller.py":host, "__main__.py":ENTRY, "selected.py":factory})
    output = BytesIO()
    with ZipFile(output, "w") as archive:
        for name in sorted(files):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info, files[name])
    return output.getvalue(), inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=MODES)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    image, _ = assemble(args.mode)
    args.output.write_bytes(image)
    print(sha256(image).hexdigest(), args.output)


if __name__ == "__main__":
    main()
