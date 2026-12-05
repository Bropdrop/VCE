"""External meter of executed image code. No repo imports or workload definitions."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def main():
    path, digest = sys.argv[1:]
    archive = Path(path).resolve()
    if not sys.flags.isolated or not sys.flags.no_site or sha256(archive.read_bytes()).hexdigest()!=digest:
        raise ValueError("untrusted image")
    root = str(archive)+"/"
    work = defaultdict(Counter)
    calls = defaultdict(Counter)
    fleet = -1

    def trace(frame,event,arg):
        nonlocal fleet
        path = frame.f_code.co_filename
        if event=="call":
            if not path.startswith(root):
                return None
            name = frame.f_code.co_name
            if path==root+"stream.py" and name=="serve":
                fleet += 1
            elif (path.endswith("/planning.py") and name=="decide") or (path==root+"tracefit.py" and name=="episode"):
                calls[fleet]["planner"] += 1
            elif path==root+"proof.py" and name=="certify":
                calls[fleet]["install_check"] += 1
        elif event=="line":
            work[fleet][path[len(root):]] += 1
        return trace

    sys.settrace(trace)
    try:
        runpy.run_path(str(archive),run_name="__main__")
    finally:
        sys.settrace(None)
    print(json.dumps(dict(work=work,calls=calls)),file=sys.stderr)


if __name__=="__main__":
    main()
