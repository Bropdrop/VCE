"""Repeat the exact service workload without the research tracer and compare wire outputs."""
import json
import lzma
from pathlib import Path
from .study import F, MODES, read, session, write


def standalone(folder,images,opening,recorded):
    measurements=[]
    for i,host in enumerate(opening["hosts"]):
        usage={}
        for mode in (MODES if i==0 else tuple(reversed(MODES))):
            result,physical=session(folder/(mode+".pyz"),images[mode]["sha256"],host,observe=False)
            if result["fleets"]!=recorded[i][mode]["fleets"]:
                raise ValueError("uninstrumented serving drift")
            usage[mode]=physical
        measurements.append(usage)
    return measurements


def run(folder):
    images=read(folder,"images")
    timings={}
    for label,opening in (("locked",read(F/"evidence","opening")),("fresh",read(folder,"opening"))):
        recorded=json.loads(lzma.decompress((folder/(label+".json.xz")).read_bytes()))
        measurements=standalone(folder,images,opening,recorded)
        timings[label]=dict(standalone=measurements,instrumented=read(folder,label+"_runtime"))
    return timings


if __name__=="__main__":
    import sys
    folder=Path(sys.argv[1]).resolve()
    write(folder,"runtime",run(folder))
