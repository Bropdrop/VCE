"""Execute only version-bound sealed bytes; collect and reap the disposable child."""
import fcntl
from hashlib import sha256
import os
import subprocess
import sys

# The packager binds the generated helper's size and digest here.
SIZE = 0
DIGEST = ""


def obtain(h,p,j):
    path = os.path.join(os.path.dirname(__loader__.archive),"worker.py")
    try:
        with open(path,"rb") as source:
            code = source.read(SIZE+1)
        if len(code)!=SIZE or sha256(code).hexdigest()!=DIGEST:
            return b"",0
        with os.fdopen(os.memfd_create("vce-paid",os.MFD_ALLOW_SEALING),"w+b") as image:
            image.write(code)
            image.flush()
            del code
            fd = image.fileno()
            # Linux UAPI: F_ADD_SEALS, with WRITE | GROW | SHRINK | SEAL.
            fcntl.fcntl(fd,1033,0x0f)
            proc = subprocess.run([sys.executable,"-I","-S",f"/proc/self/fd/{fd}",str(h),str(p),str(j)],
                                  pass_fds=(fd,),stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL,timeout=5,check=True)
    except (OSError,subprocess.SubprocessError):
        return b"",0
    if len(proc.stdout)!=9:
        return b"",0
    return proc.stdout[:5],int.from_bytes(proc.stdout[5:],"big")
