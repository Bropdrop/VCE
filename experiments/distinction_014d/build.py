"""Construct, meter and independently certify an executable from the public models."""
from collections import Counter
from hashlib import sha256
from .meter import measure,PREP,ARCHIVE,OPTION,VCE,HERE
from .synthesis import synthesize
from .certificate import certify
from experiments.distinction_014c.planning import decide


def check_call_allowance():
    maximum=cases=work=0
    for h in (2,8,16):
        for j in (0,3,4):
            if j>=h:
                continue
            for retained in sorted({0,j}):
                for price in range(16,113):
                    bill=Counter()
                    measure(bill,"probe",decide,h,price,j,retained,j!=0 and retained==j)
                    ticks=sum(bill.values())
                    work+=ticks
                    maximum=max(maximum,ticks)
                    cases+=1
    if maximum>256:
        raise ValueError("optional call exceeded forecast allowance")
    return maximum,cases,work


def build():
    synthesis=Counter()
    code=measure(synthesis,"synthesis",synthesize)
    verifying=Counter()
    cert=measure(verifying,"verification",certify,code)
    loop=Counter()
    maximum,cases,work=measure(loop,"calibration",check_call_allowance)
    files=set((*PREP,OPTION,ARCHIVE/"forecast.py",VCE/"acquisition.py",HERE/"meter.py"))
    size=sum(f.stat().st_size for f in files)
    bill=dict(build_and_check_image=2*size,synthesis=sum(synthesis.values()),
              semantic_check=sum(verifying.values()),call_bound_check=work+sum(loop.values()),
              program_write=len(code),digest_read=len(code),registry_binding=32)
    return code,dict(sha256=sha256(code).hexdigest(),semantic_certificate=cert,
                     max_call_work=maximum,metered_calls=cases,invoice=bill,total=sum(bill.values()))
