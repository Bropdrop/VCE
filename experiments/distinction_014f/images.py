"""Build reproducible, standalone warm-stream images from the verified 014E controllers."""
import argparse
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo
from experiments.distinction_014e.bundle import assemble, C, DIRECT

HERE = Path(__file__).resolve().parent
MODES = ("history","direct","deep","embedded","exact","reset","carry")
SITE = '        elif self.mode == "planner":'
DISPATCH = '''        elif self.mode == "planner" and status == "prefix":
            action = self.library.answer(self.h,self.price,j)
            times,scores = [],{}
'''
CREATE = '''
def create(h,p):
    agent = Engine("planner",h,p)
    agent.library = library
    return agent
'''


def pack(mode):
    if mode not in MODES:
        raise ValueError("unknown mode")
    dynamic = mode in ("exact","reset","carry")
    base, source_reads = assemble("deep" if dynamic else mode)
    with ZipFile(BytesIO(base)) as archive:
        files = {n:archive.read(n) for n in archive.namelist()}
    inputs = len(base)+source_reads
    if dynamic:
        names = ["exact"] if mode=="exact" else ["tracefit","proof","adaptive"]
        for name in names:
            data = (HERE/(name+".py")).read_bytes()
            files[name+".py"] = data
            inputs += len(data)
        factory = ("from exact import PointCache\nlibrary = PointCache()\n" if mode=="exact" else
                   f"from adaptive import Library\nlibrary = Library(reset={mode=='reset'})\n")
        files["selected.py"] = (DIRECT+factory+CREATE).encode()
        engine = files[C+"engine.py"].decode()
        if engine.count(SITE)!=1:
            raise ValueError("engine integration site")
        files[C+"engine.py"] = engine.replace(SITE,DISPATCH+SITE).encode()
    files["stream.py"] = (HERE/"stream.py").read_bytes()
    inputs += len(files["stream.py"])
    files["__main__.py"] = b"from stream import main\nmain()\n"
    out = BytesIO()
    with ZipFile(out,"w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o644 << 16
            archive.writestr(info,data)
    return out.getvalue(), inputs


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode",choices=MODES)
    p.add_argument("output",type=Path)
    args = p.parse_args()
    args.output.write_bytes(pack(args.mode)[0])
