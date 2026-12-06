"""Cold isolated image host. Outputs, ancestor calls and executed image lines are observed."""
import hashlib
import json
from pathlib import Path
import sys


def main():
    path = Path(sys.argv[1]).resolve()
    if not sys.flags.isolated or not sys.flags.no_site or hashlib.sha256(path.read_bytes()).hexdigest()!=sys.argv[2]:
        raise ValueError("image admission")
    sys.path.insert(0,str(path))
    prefix = str(path)+"/"
    lines = calls = 0

    def trace(frame,event,arg):
        nonlocal lines,calls
        name = frame.f_code.co_filename
        if not name.startswith(prefix):
            return None
        if event=="line":
            lines += 1
        elif event=="call" and name==prefix+"controller.py" and frame.f_code.co_name=="controller":
            calls += 1
        return trace

    rows = json.load(sys.stdin)
    results = []
    sys.settrace(trace)
    try:
        from program import act
        for row in rows:
            before = calls
            try:
                result = act(*row)
            except ValueError as error:
                result = "!"+str(error)
            results.append([result,calls-before])
    finally:
        sys.settrace(None)
    print(json.dumps([results,lines],separators=(",",":")))


if __name__=="__main__":
    main()
