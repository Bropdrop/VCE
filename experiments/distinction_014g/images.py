"""Construct real standalone controllers and an optional authenticated helper image."""
import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo
from experiments.distinction_014f.images import pack as prior_pack

HERE = Path(__file__).resolve().parent
F = HERE.with_name("distinction_014f")
C = HERE.with_name("distinction_014c")
MODES = ("direct","history","deep","embedded","resident","split","forget")
ENGINE = "experiments/distinction_014c/engine.py"
SITE = "            action,times,scores = direct(self.h,self.price,j,retained,groups==6)"


def helper():
    forecast = (C/"forecast.py").read_bytes()
    trace = (F/"tracefit.py").read_bytes()
    old_import = b"from experiments.distinction_014c.forecast import quotes\n"
    if trace.count(old_import)!=1:
        raise ValueError("trace compiler version")
    proof = (F/"proof.py").read_bytes()
    entry = (HERE/"paid_entry.py").read_bytes()
    return b"\n".join((forecast,trace.replace(old_import,b""),proof,entry))


def build(mode):
    if mode not in MODES:
        raise ValueError("unknown controller")
    dynamic = mode in ("split","forget","resident")
    archive,reads = prior_pack("direct" if dynamic else mode)
    if not dynamic:
        return archive,b"",reads
    worker = helper()
    with ZipFile(BytesIO(archive)) as z:
        files = {n:z.read(n) for n in z.namelist()}
    reads += len(archive)+len(worker)+len(b"from experiments.distinction_014c.forecast import quotes\n")
    router = (HERE/"router.py").read_bytes()
    reads += len(router)
    files["router.py"] = router.replace(b"KEEP = True",b"KEEP = False") if mode=="forget" else router
    if mode=="resident":
        files["paid.py"] = worker
        files["backend.py"] = b"from paid import solve\n\ndef obtain(h,p,j):\n    return solve(h,p,j),0\n"
    else:
        loader = (HERE/"loader.py").read_text()
        reads += len(loader.encode())
        files["backend.py"] = loader.replace("SIZE = 0",f"SIZE = {len(worker)}").replace(
            'DIGEST = ""',f'DIGEST = "{sha256(worker).hexdigest()}"').encode()
    engine = files[ENGINE].decode()
    if engine.count(SITE)!=1:
        raise ValueError("direct controller integration site")
    files[ENGINE] = engine.replace(SITE,SITE+'\n            if status == "prefix":\n'
                                   +'                action = dispatch(self.h,self.price,j,action,times,scores)').encode()+b"\nfrom router import dispatch\n"
    stream = files["stream.py"].decode()
    files["stream.py"] = (stream.replace("memory=library.size() if library else 0","memory=len(rules)")
                          +"\nfrom router import rules\n").encode()
    output = BytesIO()
    with ZipFile(output,"w") as z:
        for name,data in sorted(files.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o644 << 16
            z.writestr(info,data)
    return output.getvalue(),worker if mode!="resident" else b"",reads


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=MODES)
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    args.directory.mkdir(parents=True,exist_ok=True)
    image,worker,_=build(args.mode)
    (args.directory/(args.mode+".pyz")).write_bytes(image)
    if worker:
        (args.directory/"worker.py").write_bytes(worker)
