"""Independent truth-vector, symbolic minimum, release and invoice checker."""
import hashlib
from itertools import combinations
from pathlib import Path

ARMS = ("learned", "direct", "packed", "rebuild", "raw")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bits(vector):
    integer = int.from_bytes(bytes.fromhex(vector), "little")
    return tuple(integer >> i & 1 for i in range(256))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def values(blob):
    if blob == b"R":
        return tuple(range(256))
    if blob[:1] == b"L":
        require(len(blob) == 97, "lookup length")
        stream = "".join(format(byte, "08b")[::-1] for byte in blob[1:])
        return tuple(int(stream[i:i+3][::-1], 2) for i in range(0, 768, 3))
    require(blob[:1] == b"P", "operator")
    pos, polys = 1, []
    for _ in range(3):
        require(pos < len(blob), "arity")
        size = blob[pos]
        terms = blob[pos+1:pos+1+size]
        require(size == len(terms) and list(terms) == sorted(set(terms)) and
                all(0 < t.bit_count() <= 2 for t in terms), "polynomial grammar")
        polys.append(terms)
        pos += size + 1
    require(pos == len(blob), "payload")
    return tuple(sum((sum(x & m == m for m in poly) % 2) * scale
                     for poly, scale in zip(polys, (1, 2, 4))) for x in range(256))


def optimal(ids):
    # Subset-sum definition of each ANF coefficient, independent of both compilers.
    coeff = []
    for mask in range(256):
        indicators = 0
        for subset in range(256):
            if subset | mask == mask:
                indicators ^= 1 << ids[subset]
        coeff.append(indicators)
    options = {}
    for split in range(0, 256, 2):
        if split.bit_count() != 4:
            continue
        terms = bytes(i for i, a in enumerate(coeff) if (a & split).bit_count() % 2)
        if all(i.bit_count() <= 2 for i in terms):
            options[split] = bytes([len(terms)]) + terms
    choices = []
    for triple in combinations(options, 3):
        signatures = {tuple(bool(mask & 1 << i) for mask in triple) for i in range(8)}
        if len(signatures) == 8:
            body = b"".join(options[k] for k in triple)
            choices.append((len(body), triple, b"P" + body))
    return min(choices)[2] if choices else None


def verify(opening, commits, plans, observations, submissions):
    require(len(opening["fleets"]) == len(commits) == len(plans) == len(observations) ==
            len(submissions) == 4, "fleet scope")
    totals = []
    for f, fleet in enumerate(opening["fleets"]):
        source, targets = [bits(v) for v in fleet["source"]], [bits(v) for v in fleet["target"]]
        vectors = fleet["source"] + fleet["target"]
        require(len(source) == 12 and len(targets) == 17 and len(commits[f]) == 29, "allocation size")
        for i, vector in enumerate(vectors):
            data = bytes.fromhex(vector)
            addr = f"/salt/{f}/{i}".encode()
            salt = hashlib.shake_256(bytes.fromhex(opening["seed"]) + addr).digest(32)
            require(len(data) == 32 and sha(salt + data) == commits[f][i], "unsealed allocation")
        unique = {min(v, tuple(1-y for y in v)) for v in source + targets[:16]}
        require(len(unique) == 28, "repeated or complemented task")
        n = 0
        for n in range(1, 13):
            signatures = list(zip(*source[:n], strict=True))
            if len(set(signatures)) == 8:
                break
        classes = list(dict.fromkeys(signatures))
        ids = tuple(classes.index(s) for s in signatures)
        ready = len(classes) == 8
        require(len(classes) <= 8, "source contract")
        model = optimal(ids) if ready else None
        # Audit the latent promise against all panels and tasks, even if the prefix exhausted.
        refined = set(zip(*source, *targets[:16], strict=True))
        require(len(refined) <= 8, "target violates supplied promise")
        representatives = [ids.index(i) for i in range(len(classes))]
        require(all(targets[0][x] == targets[16][x] for x in representatives)
                and targets[0] != targets[16], "unrestricted control")
        require(set(plans[f]) == set(observations[f]) == set(submissions[f]) == set(ARMS), "arm scope")
        row = {}
        for arm in ARMS:
            state, receipts, jobs = plans[f][arm], observations[f][arm], submissions[f][arm]
            count = 0 if arm == "raw" else n
            require(state["panels"] == count and state["available"] == (ready and arm != "raw"),
                    "source stop")
            cold = state["cold"]
            require(cold["source_labels"] == 43*256*count and cold["source_panel_ingress"] == 32*count,
                    "source bill")
            files = ["deployment", "machine", "gate"] + ([arm] if arm in ("direct","learned") else [])
            image = sum(Path(__file__).with_name(name+".py").stat().st_size for name in files)
            require(cold["image_delivery"] == cold["image_install"] == image, "image bill")
            require(len(jobs) == len(receipts) == len(state["plans"]) == 17, "missing job")
            total = sum(cold.values())
            observation_count = novel = 0
            for j, (plan, ys, job) in enumerate(zip(state["plans"], receipts, jobs, strict=True)):
                blob, binding = bytes.fromhex(plan["blob"]), bytes.fromhex(plan["proof"])
                codes = values(blob)
                raw = arm == "raw" or not ready or j == 16
                require((blob == b"R") == raw, "eligibility")
                if not raw:
                    require(len(set(zip(codes, ids))) == len(set(codes)) == 8, "false quotient")
                    if arm in ("learned","direct") and model is not None:
                        require(blob == model, "noncanonical symbolic code")
                    else:
                        require(blob[:1] == b"L" and codes == ids, "packed quotient")
                    expected = hashlib.sha256(blob).digest() + bytes(codes.index(k) for k in range(8))
                    require(binding == expected, "false proof binding")
                else:
                    require(binding == b"", "raw binding")
                xs = sorted(codes.index(k) for k in sorted(set(codes)))
                require(plan["xs"] == xs and ys == [targets[j][x] for x in xs], "query or label mismatch")
                require(sha(bytes(ys)) == job["receipt"], "receipt digest")
                code = bytes.fromhex(job["readout"])
                require(len(code) == (32 if raw else 1), "program length")
                integer = int.from_bytes(code, "little")
                actual = tuple((integer >> c) & 1 for c in codes)
                require(actual == targets[j], "incorrect release")
                served = (8,64,512,64)[j % 4]
                require(job["served"] == served and job["service"] == sha(bytes(
                    actual[(73*i + 19*j) % 256] for i in range(served))), "incorrect service")
                bill = job["bill"]
                require(bill["new_labels"] == 43*len(xs) and bill["readout_delivery"] ==
                        bill["readout_install"] == len(code), "target bill")
                require(all(type(v) is int and v >= 0 for v in bill.values()), "negative bill")
                require(bill["storage_rent"] == (state["resident"]+plan["transient"]+len(code)+7)//8,
                        "rent")
                total += sum(bill.values())
                require(job["cumulative"] == total, "invoice cumulative")
                observation_count += len(xs)
                novel += 256-len(xs)
            row[arm] = dict(total=total, source_labels=count*256, target_labels=observation_count,
                            undisclosed_checks=novel, shared_bytes=len(bytes.fromhex(state["plans"][0]["blob"])),
                            first_16_ticks=jobs[15]["cumulative"])
        totals.append(row)
    return totals
