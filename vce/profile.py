"""Install a verified meter in the exact four-goal validation optimizer."""
from collections import Counter
from hashlib import sha256

from experiments.distinction_012d.experiment import discover, lookup
from experiments.distinction_012d.market import Denied, TARGET_CAP, Wallet
from experiments.distinction_012d.reference import inspect_table
from .checker import check
from .contract import require
from .engine import compile_table


def meter_panel(width):
    return dict(width=width, bits=width.bit_length(),
                observations=[[mask, mask.bit_count()] for mask in range(1 << width)])


def install(model, parent=None):
    source = {}
    if model.get("mode") in ("sham", "carry"):
        require(parent is not None, "missing parent")
        source = dict(parent_panel=meter_panel(3), parent=parent)
    verified = check(meter_panel(4), model, **source)
    require(verified is not None, "meter cannot be installed")
    binding = (parent, model["promoted"]) if source else None
    compiled = compile_table(model, binding)
    require(compiled == verified, "compiled meter disagrees with certificate")
    return tuple(compiled)


def profile(blob, goals, pairs, kernel):
    table, _ = inspect_table(blob)
    parents = sorted((word for word, _ in table.values() if len(word) < 6),
                     key=lambda word: (len(word), word))
    positions = {word: i for i, word in enumerate(parents)}
    limits = []
    for goal in goals:
        word = table.get(tuple(goal), (None,))[0]
        if word is None:
            limits.append(4 * len(parents))
        elif not word:
            limits.append(0)
        else:
            limits.append(4 * positions[word[:-1]] + int(word[-1]) + 1)
    counts = Counter()
    for i in range(max(limits)):
        flags = sum((i < stop) << j for j, stop in enumerate(limits))
        count = flags.bit_count() if kernel is None else kernel[flags]
        child = parents[i // 4] + str(i % 4)
        if len(child) >= 4:
            counts[child[-4:]] += count
    values = [counts[lhs] for lhs, _ in pairs]
    work = dict(index_bytes=len(blob), parents=len(parents), edges=max(limits),
                prefixes=sum(limits), eligible=len(pairs))
    return values, work


def profile_fee(work):
    n = work["parents"]
    return (256 + work["index_bytes"] + n * (2 + n.bit_length()) + 8 * work["edges"]
            + 2 * work["eligible"])


def decision(service, store, parent, goals, method, kernel=None):
    """Only validation goals enter selection. A supplied kernel must come from install()."""
    require(len(goals) == 4 and method in ("fixed", "parent", "hand", "learned"), "invalid selection")
    if method == "fixed":
        result = discover("fixed_opt", parent, 0, (), service, store, goals)
        cert = next((t["receipt"] for t in result["trials"] if t["added"] == result["winner"]), parent["root"])
        return dict(method=method, selected=cert, offer=result["trials"][0]["added"] if result["trials"] else [],
                    candidate=result["trials"][0]["receipt"] if result["trials"] else None,
                    bill=result["bill"], stop=result["stop"], profile=None)
    wallet = Wallet(TARGET_CAP, parent["common_bill"])
    chosen, offer, candidate, observed, stop = parent["root"], [], None, None, "complete"
    if method != "parent":
        require((kernel is None) == (method == "hand"), "meter mode mismatch")
        try:
            _, pairs = service.indexed(wallet, 4)
            blob = (store / parent["empty"]["table"]).read_bytes()
            require(sha256(blob).hexdigest() == parent["empty"]["table"], "changed empty index")
            values, work = profile(blob, goals, pairs, kernel)
            wallet.reserve(profile_fee(work), "batched_profile")
            observed = dict(work=work, values=values)
            wallet.reserve(256, "proposal")
            ranked = sorted(zip(values, pairs), key=lambda item: (-item[0], item[1]))
            offer = sorted(pair for _, pair in [item for item in ranked if item[0]][:6])
            if offer:
                candidate = service.certified(wallet, chosen["rules"] + offer, goals, parent["empty"])
                if candidate["work"] < lookup(store, chosen, goals):
                    chosen = candidate
        except Denied as exc:
            stop = str(exc)
    return dict(method=method, selected=chosen, offer=offer, candidate=candidate,
                bill=dict(wallet.bill), stop=stop, profile=observed)
