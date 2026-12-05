"""Independent certificate and native-code closure checks. No compiler or production math."""
import ast
from hashlib import sha256
from io import BytesIO
from textwrap import dedent
from zipfile import ZipFile

from experiments.distinction_014c.verify import forecast, require

ENGINE = "experiments/distinction_014c/engine.py"
QUOTES = "experiments/distinction_014c/forecast.py"


def check_record(mode, record):
    index = {(h, j): i for i, (h, j) in enumerate(
        (h, j) for h in [2, 8, 16] for j in [0, 3, 4] if h > j)}
    if mode == "fused":
        covered = set()
        for h, j, low, high in record:
            require((h, j) in index and 16 <= low <= high <= 112, "exception bounds")
            for p in range(low, high + 1):
                key = (h, j, p)
                require(key not in covered, "duplicate exception")
                covered.add(key)
        for h, j in index:
            for p in range(16, 113):
                a = forecast(h, p, j, j, 6 if j else 1, "direct")[0]
                b = forecast(h, p, j, j, 6 if j else 1, "planner")[0]
                require(((h, j, p) in covered) == (a != b) and (a == b or b == "harvest"),
                        "exception semantics")
        return 679
    require(mode in ("native_deep", "native_direct"), "policy model")
    expected = {(h, j, s) for h, j in index for s in (("full", "six", "other") if j else ("full",))}
    model = "direct" if mode == "native_direct" else "planner"
    n = 0
    for h, j, shape, actions in record:
        key = (h, j, shape)
        require(key in expected and len(actions) == 97, "incomplete or extra model rows")
        expected.remove(key)
        for p, action in enumerate(actions, 16):
            full = shape == "full"
            a = forecast(h, p, j, j if full else 0, 6 if (full and j) or shape == "six" else 1, model)[0]
            require(action == str(("wait", "harvest", "buy").index(a)), "wrong model row")
            n += 1
    require(not expected, "missing model rows")
    return n


def allowed(block):
    nodes = (ast.If, ast.IfExp, ast.Compare, ast.Attribute, ast.Name, ast.Load, ast.Store, ast.Constant,
             ast.Eq, ast.LtE, ast.Assign, ast.BoolOp, ast.And, ast.Or)
    for stmt in block:
        for n in ast.walk(stmt):
            require(isinstance(n, nodes), "non-native decision or hidden side effect")
            if isinstance(n, ast.Attribute):
                require(isinstance(n.value, ast.Name) and n.value.id == "self" and n.attr in ("h", "price"),
                        "undeclared state")
            if isinstance(n, ast.Name):
                require(n.id in ("self", "j", "groups", "retained", "action", "status"), "undeclared name")
            if isinstance(n, ast.Assign):
                options = [n.value.body, n.value.orelse] if isinstance(n.value, ast.IfExp) else [n.value]
                require(len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "action"
                        and all(isinstance(v, ast.Constant) and v.value in ("harvest", "wait", "buy") for v in options),
                        "invalid action write")


def inspect_image(mode, image, direct, approved_direct):
    require(sha256(direct).hexdigest() == approved_direct, "changed direct base")
    with ZipFile(BytesIO(image)) as z, ZipFile(BytesIO(direct)) as base:
        names = z.namelist()
        expected = set(base.namelist())
        if mode != "fused":
            expected.remove(QUOTES)
        require(len(names) == len(expected) and set(names) == expected, "undeclared image dependency")
        for name in expected - {ENGINE}:
            require(z.read(name) == base.read(name), "changed serving dependency")
        old = base.read(ENGINE).decode()
        new = z.read(ENGINE).decode()
    if mode == "fused":
        site = "            action,times,scores = direct(self.h,self.price,j,retained,groups==6)\n"
        left, right = old.split(site)
        require(new.startswith(left + site) and new.endswith(right), "changed direct host")
        snippet = new[len(left + site):-len(right)]
        body = ast.parse(dedent(snippet)).body
        require(len(body) == 1 and isinstance(body[0], ast.If), "missing correction")
    else:
        left = old.split('        status = "fixed"')[0]
        right = old[old.index("    def acquire"):]
        guard = ('        if retained == j and j and sorted(g.bit_count() for g in hist.groups) != [32]*4+[64]*2:\n'
                 '            action = "wait"\n        else:\n')
        tail = "        self.action = action\n        return dict(action=action)\n\n" + right
        require(new.startswith(left + guard) and new.endswith(tail), "changed shape guard or release gate")
        body = ast.parse(dedent(new[len(left + guard):-len(tail)])).body
    allowed(body)
    return sorted(names)
