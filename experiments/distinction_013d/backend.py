"""Same compilation and release boundary for observations and synthesized local programs."""
from itertools import permutations
from experiments.distinction_013c.vm import baseline,guard,serve
from experiments.distinction_013c.gate import verify_guard
from .wire import ABI,digest,require


def canonical(raw,native):
    def conjugate(p):
        out=[0]*8
        for b in range(2):
            for s in range(4):
                out[b*4+p[s]]=p[raw[b*4+s]]
        return bytes(out),p
    if native:
        return bytes(raw),tuple(range(4))
    return min(conjugate(p) for p in permutations(range(4)))


def intermediate(table):
    return baseline(list(table))


def certify(nib,blob):
    require(len(nib)==64 and len(blob)==1280,"artifact scope")
    for s in range(4):
        for b in range(256):
            require(blob[256*s+b]==nib[16*nib[16*s+b//16]+b%16],"invalid composition")
    verify_guard(blob[:1024],blob[1024:],8)


def build(nib):
    block=bytes(nib[(nib[s*16+hi]<<4)+lo] for s in range(4) for hi in range(16) for lo in range(16))
    blob=block+guard(block,8)
    certify(nib,blob)
    return blob


def seal(table,blob):
    return digest(ABI+table+blob)


def run_packets(batch,entry,perm,blob,native):
    rows=batch if native else [(perm[s],payload) for s,payload in batch]
    block,last=entry if blob is None else (blob[:1024],blob[1024:])
    answers,scans=serve(rows,block,last,"base" if blob is None else "direct")
    if native:
        return answers,scans
    inverse=bytes(perm.index(s) for s in range(4))
    return bytes(inverse[s] for s in answers),scans
