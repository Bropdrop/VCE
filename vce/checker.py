"""Independent verification in the Boolean algebraic-normal-form coefficient basis."""
from itertools import combinations, permutations
from .contract import FORMAT, encode, key, limits, panel_spec, require


def polynomial(values, width):
    coeff = list(values)
    for i in range(width):
        for mask in range(1<<width):
            if mask & (1<<i):
                coeff[mask] ^= coeff[mask ^ (1<<i)]
    return sum(v<<i for i,v in enumerate(coeff))


def check(panel, record, *, parent_panel=None, parent=None):
    """Check ancestry, diagnosis, operation bindings, first fits, exclusions and budget stops."""
    width,bits,rows = panel_spec(panel)
    fields = set("format panel width mode terms fuel parent promoted parity_witness atoms outputs candidates xor_work status".split())
    require(isinstance(record,dict) and set(record)==fields,"invalid artifact schema")
    mode,terms,fuel = (record[k] for k in ("mode","terms","fuel"))
    limits(mode,terms,fuel)
    require(record["format"]==FORMAT and record["panel"]==key(panel) and record["width"]==width,
            "artifact does not bind this panel")
    parent_hash, promoted, source = None,None,None
    if mode!="base":
        require(parent is not None and parent_panel is not None and width>=3, "missing certified parent")
        require(isinstance(parent,dict) and parent.get("mode")=="base","nested parent forbidden")
        source = check(parent_panel,parent)
        require(source is not None and len(source)==8,"invalid source certificate")
        changing = [i for i in range(parent_panel["bits"])
                    if any(((v^source[0]) & (1<<i)) for v in source)]
        require(bool(changing),"constant source")
        promoted = max(changing)
        parent_hash = key(parent)
    else:
        require(parent is None and parent_panel is None,"unexpected parent")
    witness = None
    for a in sorted(rows):
        partners = [b for b in rows if b>a and (a^b).bit_count()%2==0 and rows[a]!=rows[b]]
        if partners:
            witness = [a,min(partners)]
            break
    atoms, polys = [], []
    outputs = [None]*bits
    attempts = work = 0
    status = "INSUFFICIENT_OBSERVATIONS"
    if len(rows)==1<<width:
        atoms = list(range(1<<width))
        polys = [1<<mask for mask in atoms]
        if source is not None:
            for binding in permutations(range(width),3):
                vals = []
                for x in range(1<<width):
                    sub = int(mode=="sham")
                    for bit,wire in enumerate(binding):
                        sub ^= ((x>>wire)&1)<<bit
                    vals.append(source[sub]>>promoted&1)
                poly = polynomial(vals,width)
                if poly not in polys:
                    polys.append(poly)
                    atoms.append(list(binding))
        goals = [polynomial([rows[x]>>i&1 for x in range(1<<width)],width) for i in range(bits)]
        status = "EXCLUDED_WITHIN_GRAMMAR"
        stream = (c for size in range(terms+1) for c in combinations(range(len(atoms)),size))
        for combo in stream:
            if attempts>=fuel:
                status = "BUDGET_EXHAUSTED"
                break
            signature = 0
            for j in combo:
                signature ^= polys[j]
            attempts += 1
            work += len(combo)
            for i,p in enumerate(goals):
                if outputs[i] is None and signature==p:
                    outputs[i] = list(combo)
            if None not in outputs:
                status = "CERTIFIED"
                break
    expected = dict(format=FORMAT,panel=key(panel),width=width,mode=mode,terms=terms,fuel=fuel,
                    parent=parent_hash,promoted=promoted,parity_witness=witness,atoms=atoms,
                    outputs=outputs,candidates=attempts,xor_work=work,status=status)
    require(encode(record)==encode(expected),"artifact disagrees with independent coefficient census")
    return [rows[i] for i in range(1<<width)] if status=="CERTIFIED" else None
