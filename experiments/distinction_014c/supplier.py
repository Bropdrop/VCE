"""Private allocator and salted commitment scheme. Outside investigator imports."""
from hashlib import sha256, shake_256
from itertools import product

TIMES = (3, 4, 11)


def allocate(seed):
    def entropy(tag):
        return shake_256(bytes.fromhex(seed) + tag.encode()).digest(32)

    def shuffle(items, tag):
        return sorted(items, key=lambda i: entropy(f"{tag}/{i}"))

    cells = shuffle(list(product((2,16),(20,43,90),TIMES,range(2))), "order")
    worlds, commitments = [], []
    for i,(h,price,t,_) in enumerate(cells):
        key = f"fleet/{i}"
        perm = shuffle(range(256), key+"/domain")
        ids = [v % 8 for v in perm]
        names = shuffle(range(8), key+"/source")
        probes = [sum(((code>>bit)&1)<<c for c,code in enumerate(names)) for bit in range(3)]
        order = shuffle(range(1,255), key+"/readouts")
        masks = [170,204]
        # Bit 2 gated by bit 1 leaves pairs (0,4) and (1,5) unresolved.
        partial = 240 & 204
        while len(masks) < 16:
            number = len(masks)+1
            if number == t:
                m = 240
            elif number == 3:
                m = partial
            else:
                m = next(v for v in order if v not in masks and 255-v not in masks and
                         (number > t or ((v ^ (v>>4)) & 3) == 0) and v not in (240,15))
            masks.append(m)
        def materialize(m,j):
            flip = entropy(key+f"/complement/{j}")[0]&1
            return sum((((m>>c)&1)^flip)<<x for x,c in enumerate(ids)).to_bytes(32,"little").hex()
        source = [materialize(m,-k-1) for k,m in enumerate(probes)]
        target = [materialize(m,k) for k,m in enumerate(masks[:h])]
        x = next(x for x,c in enumerate(ids) if ids.index(c)!=x)
        target.append((int.from_bytes(bytes.fromhex(target[0]),"little") ^ (1<<x)).to_bytes(32,"little").hex())
        def seal(j,v):
            return sha256(entropy(key+f"/salt/{j}")+bytes.fromhex(v)).hexdigest()
        worlds.append(dict(horizon=h,price=price,time=t,source=source,target=target))
        commitments.append(dict(horizon=h,price=price,seals=[seal(j,v) for j,v in enumerate(source+target)]))
    return worlds, commitments
