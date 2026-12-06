"""Run a measured batch against the bytes authorized for this installation."""
import json
import subprocess
import sys
from .contract import HERE, wire


def invoke(path, digest, rows):
    request = wire(rows)
    proc = subprocess.run([sys.executable,"-I","-S",str(HERE/"worker.py"),str(path),digest],
                          input=request,capture_output=True,check=True)
    values, lines = json.loads(proc.stdout)
    return values,dict(lines=lines, io=len(request)+len(proc.stdout), launch=64, cold_read=path.stat().st_size)
