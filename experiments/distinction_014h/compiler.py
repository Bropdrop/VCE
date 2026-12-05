"""Ahead-of-deployment action specialization. Inputs are public policy definitions."""
from itertools import groupby

CHECKPOINTS = [(h, j) for h in (2, 8, 16) for j in (0, 3, 4) if j < h]
ACTIONS = ("wait", "harvest", "buy")


def choice(condition, yes, no):
    return yes if yes == no else (condition, yes, no)


def price_tree(actions):
    bands = [(action, len(list(run))) for action, run in groupby(actions)]
    end = 15
    cuts = []
    for action, width in bands[:-1]:
        end += width
        cuts.append((end, action))
    node = bands[-1][0]
    for cut, action in reversed(cuts):
        node = choice(f"self.price <= {cut}", action, node)
    return node


def cases(name, by_value):
    rows = list(by_value.items())
    node = rows[-1][1]
    for value, action in reversed(rows[:-1]):
        node = choice(f"{name} == {value}", action, node)
    return node


def action_tree(model):
    if model == "native_deep":
        from experiments.distinction_014c.planning import decide as forecast
    elif model == "native_direct":
        from experiments.distinction_014c.forecast import direct as forecast
    else:
        raise ValueError("unknown forecast model")
    certificate = []
    horizons = {}
    for h, j in CHECKPOINTS:
        shapes = ("full", "six", "other") if j else ("full",)
        branches = {}
        for shape in shapes:
            count = j if shape == "full" else 0
            six = bool(j) if shape == "full" else shape == "six"
            answers = [forecast(h, price, j, count, six)[0] for price in range(16, 113)]
            certificate.append([h, j, shape, "".join(str(ACTIONS.index(a)) for a in answers)])
            branches[shape] = price_tree(answers)
        node = branches["full"]
        if j:
            missing = choice("groups == 6", branches["six"], branches["other"])
            node = choice("retained == j", node, missing)
        horizons.setdefault(h, {})[j] = node
    tree = cases("self.h", {h: cases("j", nodes) for h, nodes in horizons.items()})
    return tree, certificate


def emit(node, indent):
    if isinstance(node, str):
        return [indent + f"action = {node!r}"]
    condition, yes, no = node
    if isinstance(yes, str) and isinstance(no, str):
        return [indent + f"action = {yes!r} if {condition} else {no!r}"]
    return ([indent + f"if {condition}:"] + emit(yes, indent + "    ")
            + [indent + "else:"] + emit(no, indent + "    "))


def exception_source(code):
    if code[:4] != b"VDR1" or len(code) != 40:
        raise ValueError("unrecognized guard")
    terms, bands = [], []
    for i, (h, j) in enumerate(CHECKPOINTS):
        hits = []
        for pos in range(4, len(code), 4):
            mask, low, high, flags = code[pos:pos + 4]
            if mask & (1 << i) and flags & 1:
                hits.extend(range(low, high + 1))
        for _, group in groupby(enumerate(sorted(hits)), lambda item: item[1] - item[0]):
            prices = [p for _, p in group]
            lo, hi = prices[0], prices[-1]
            bands.append([h, j, lo, hi])
            terms.append(f"(self.h == {h} and j == {j} and {lo} <= self.price <= {hi})")
    if not terms:
        return "", bands
    guard = " or ".join(terms)
    return f'\n            if status == "prefix" and ({guard}):\n                action = "harvest"', bands
