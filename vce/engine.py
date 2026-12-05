"""Search executable XOR expressions, quotienting atoms by their observed full columns."""
from itertools import combinations, permutations
from .contract import FORMAT, key, limits, panel_spec, require


def bit_value(atoms, expression, x, source=None, flip=False):
    value = 0
    for index in expression:
        atom = atoms[index]
        if type(atom) is int:
            value ^= int(x & atom == atom)
        else:
            bound = sum(((x>>wire)&1)<<j for j,wire in enumerate(atom))
            parent, bit = source
            value ^= bit_value(parent["atoms"],parent["outputs"][bit],bound ^ int(flip))
    return value


def compile_table(report, source=None):
    return [sum(bit_value(report["atoms"],expr,x,source,report["mode"]=="sham")<<b
                for b,expr in enumerate(report["outputs"])) for x in range(1<<report["width"])]


def learn(panel, *, mode="base", terms=4, fuel=50000, parent_panel=None, parent=None):
    width, bits, rows = panel_spec(panel)
    limits(mode, terms, fuel)
    source = None
    if mode != "base":
        from .checker import check
        require(width>=3 and parent is not None and parent_panel is not None, "missing source")
        checked = check(parent_panel,parent)
        require(checked is not None and parent["width"]==3 and parent["mode"]=="base","invalid source")
        varying = [b for b in range(len(parent["outputs"])) if len({v>>b&1 for v in checked})>1]
        require(bool(varying), "no nonconstant source output")
        source = (parent, max(varying))
    else:
        require(parent is None and parent_panel is None, "unused parent")
    witness = next(([a,b] for a,b in combinations(sorted(rows),2)
                    if a.bit_count()%2==b.bit_count()%2 and rows[a]!=rows[b]), None)
    record = dict(format=FORMAT, panel=key(panel), width=width, mode=mode, terms=terms, fuel=fuel,
                  parent=key(parent) if source else None, promoted=source[1] if source else None,
                  parity_witness=witness, atoms=[], outputs=[None]*bits, candidates=0, xor_work=0)
    if len(rows) != 1<<width:
        return dict(record,status="INSUFFICIENT_OBSERVATIONS")
    atoms = list(range(1<<width))
    if source:
        atoms.extend(list(p) for p in permutations(range(width),3))
    columns, seen = [], set()
    for atom in atoms:
        signature = sum(bit_value([atom],[0],x,source,mode=="sham")<<x for x in range(1<<width))
        if signature not in seen:
            seen.add(signature)
            columns.append(signature)
            record["atoms"].append(atom)
    targets = [sum(((rows[x]>>b)&1)<<x for x in range(1<<width)) for b in range(bits)]
    for size in range(terms+1):
        for expr in combinations(range(len(columns)), size):
            if record["candidates"]==fuel:
                return dict(record,status="BUDGET_EXHAUSTED")
            signature = 0
            for i in expr:
                signature ^= columns[i]
            record["candidates"] += 1
            record["xor_work"] += size
            for b,t in enumerate(targets):
                if signature==t and record["outputs"][b] is None:
                    record["outputs"][b] = list(expr)
            if all(expr is not None for expr in record["outputs"]):
                return dict(record,status="CERTIFIED")
    return dict(record,status="EXCLUDED_WITHIN_GRAMMAR")
