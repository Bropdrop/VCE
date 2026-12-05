"""Independent pre-opening check using only public transitions, setup bounds and contract length."""
from itertools import product
from .wire import require


def validate(public,metadata,certificate):
    floor,upper=certificate["setup_floor"],certificate["setup_upper"]
    require(1024<floor<=upper<262144 and len(public)==len(metadata)==12,"no guaranteed mixture")
    anchors=[]
    for spec,meta in zip(public,metadata,strict=True):
        t=spec["table"]
        require(t==meta["table"] and spec["token"]==meta["token"],"identity disagreement")
        for b in (0,1):
            terms=[m for m in range(8) if sum((t[x]>>b)&1 for x in range(8) if x&m==x)%2]
            require(len(terms)<=6,"unfunded synthesis grammar")
        image_sizes=[]
        for bits in product((0,1),repeat=4):
            states=set(range(4))
            for bit in bits:
                states={t[s+4*bit] for s in states}
            image_sizes.append(len(states))
        if meta["group"]=="reversible":
            require(set(image_sizes)=={4},"positive anchor invalid")
            anchors.extend([[spec["token"],1,"loss"],[spec["token"],256,"gain"]])
        elif meta["group"]=="suffix":
            require(set(image_sizes)=={1},"negative anchor invalid")
            anchors.extend([[spec["token"],n,"loss"] for n in (1,64,256)])
    require(certificate["anchors"]==anchors and len(anchors)==20,"invalid anchor schedule")
