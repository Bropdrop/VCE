"""Operational tariff. Storage rent is one tick per eight billed byte-epochs, rounded up."""
from .wire import ROOT

PACKED=1280
RECORD=PACKED+32+8
BUILD=1024*6+1024*7+256*8+PACKED+40
LEARN_QUOTE=15000


def image(learned):
    pkg="experiments/distinction_013d/"
    paths=[pkg+n+".py" for n in ("backend","storage","pricing","policy","operator","wire")]
    paths+=["experiments/distinction_013c/"+n+".py" for n in ("vm","gate","wire")]
    paths+=["vce/contract.py"]
    if learned:
        paths += [pkg+"origin.py","vce/engine.py","vce/checker.py","experiments/distinction_013a/tariff.py"]
    return sum((ROOT/p).stat().st_size for p in paths)


def quote(source,layout,learned):
    cache_write,evict,host_empty,central_grows,new_trust,missing,base_hit,base_empty=layout
    read=8+PACKED+PACKED+40
    marginal=BUILD if source=="build" else read
    if source!="resident":
        marginal+=8+2*PACKED+read
    if cache_write:
        marginal+=8+PACKED+8*evict
    marginal+=rent(RECORD*(host_empty+central_grows)+40*new_trust)
    marginal-=208+(0 if base_hit else 168)+rent(120*base_empty)
    return marginal+(LEARN_QUOTE if missing and learned else 0)


def rent(n):
    return (n+7)//8


def host_image():
    paths=["experiments/distinction_013c/vm.py","experiments/distinction_013d/backend.py",
           "experiments/distinction_013d/storage.py","experiments/distinction_013c/gate.py"]
    return sum((ROOT/p).stat().st_size for p in paths)
