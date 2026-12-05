"""Offline line-event calibration of the packaged scientific core, without deployment receipts."""
import json
from pathlib import Path
import sys


def main():
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    import paid
    rows=[]
    for h in (2,8,16):
        for j in (0,3,4):
            if j>=h:
                continue
            for p in range(16,113):
                lines=0
                def trace(frame,event,arg):
                    nonlocal lines
                    if event=="call" and frame.f_code.co_filename!=paid.__file__:
                        return None
                    if event=="line":
                        lines+=1
                    return trace
                sys.settrace(trace)
                try:
                    rule=paid.solve(h,p,j)
                finally:
                    sys.settrace(None)
                rows.append([h,j,p,rule.hex(),lines])
    print(json.dumps(rows))


if __name__=="__main__":
    main()
