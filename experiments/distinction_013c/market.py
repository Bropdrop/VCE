"""Frozen cold deployment prices, separate from decision, sampling and serving costs."""
from .wire import ROOT,encode

PKG="experiments/distinction_013c/"


def image(*names):
    return sum((ROOT/f).stat().st_size for f in names)


def common(table):
    return dict(labels=344,common_image=image(*[PKG+s+".py" for s in ("wire","gate","vm","market","delivery")],"vce/contract.py"),
                base_build=64*4*3,base_check=64*(4*3+1),guard_build_check=16*8,
                common_storage_shipping=2*(len(encode(table))+64+16),receipt=128)


def extra(mode):
    if mode=="base":
        return {}
    if mode=="learned":
        return dict(compiler_image=image(PKG+"learned.py","vce/engine.py","vce/checker.py",
                          "experiments/distinction_013a/tariff.py"),block_build=1024*8*3,
                    block_check=1024*(8*3+1),block_storage_shipping=2048,install_receipt=96)
    if mode=="direct":
        return dict(compiler_image=image(PKG+"direct.py"),block_build=1024*6,block_check=1024*(8*3+1),
                    guard_build_check_extra=256*8,block_storage_shipping=2*(1024+256),install_receipt=96)
    raise ValueError("unknown deployment")


# Bounds independent of the reserved state stream. The two encoded records are bounded by
# 2,048 bytes each; check this bound for every acquired source in the scientific audit.
SOURCE_CAP=64+(247*3+6*247)*2+64+48+128+4096+2048+8*(2+2*6*5)+8


def setup_quote(mode):
    return sum(extra(mode).values())+(SOURCE_CAP if mode=="learned" else 0)


def running(n,scans,length,mode):
    # Guard check, result write and framing cost five ticks per packet.
    return 5*n+scans*length*(6 if mode=="base" else 2)


def decision_bill(arm,d):
    path="fixed" if arm in ("always","never","hand") else "policy"
    return dict(policy_image=image(PKG+path+".py"),history_queries=43*d["samples"],
                history_storage=d["samples"],decision_work=d["work"],decision_storage=len(encode(d)))
