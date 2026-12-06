"""Meter one isolated economic decision from a bounded JSON input, without a repository import."""
import json
from pathlib import Path
import runpy
import sys

if __name__=="__main__":
    data=json.load(sys.stdin)
    path=str(Path(__file__).with_name("governor.py"))
    count=0
    def trace(frame,event,arg):
        global count
        if frame.f_code.co_filename!=path:
            return None
        if event=="line":
            count+=1
        return trace
    sys.settrace(trace)
    try:
        result=runpy.run_path(path)["select"](data)
    finally:
        sys.settrace(None)
    print(json.dumps([result,count],sort_keys=True,separators=(",",":")))
