"""Failure and invariance tests; role swaps do not add scientific units."""
from copy import deepcopy
from io import BytesIO
from experiments.distinction_014a import gate
from . import audit
from .instrument import cold, unwire
from .translation import transport
from .worker import jobs
from .stages import converse


def controls(data):
    opening, commitments, starts, runs = data
    result = {}

    def rejects(name, message, fn):
        try:
            fn()
        except ValueError as exc:
            if str(exc) != message:
                raise
            result[name] = message
        else:
            raise AssertionError("unexpected acceptance " + name)

    state = starts[0]["compiled"]
    # Synthetic certified cubic-free coordinate program also exercises translation
    # if the fresh source prefix legitimately exhausts its twelve-panel limit.
    if state["intermediate"][0] == "52":
        rows = [sum(((x>>i)&1)<<x for x in range(256)).to_bytes(32,"little").hex() for i in range(3)]
        state = cold("compiled",rows)
    poly, binding = unwire(state["intermediate"])
    packed, verified = unwire(state["active"])
    flipped = bytes([packed[0], packed[1]^1]) + packed[2:]
    rejects("one_corrupted_class","invalid translation",lambda: transport(poly,binding,flipped))
    word = int.from_bytes(packed[1:],"little")
    renamed = b"L" + (word ^ sum(1<<(3*x) for x in range(256))).to_bytes(96,"little")
    rejects("uncertified_permutation","invalid translation",lambda: transport(poly,binding,renamed))
    rejects("foreign_source_receipt","unbound input proof",lambda: transport(poly,verified,packed))
    bad = deepcopy(starts)
    bad[0]["paid_raw"]["bill"]["labels"] += 43
    rejects("unmatched_price","material invoice",lambda: audit.verify(opening,commitments,bad,runs))
    if starts[0]["compiled"]["intermediate"][0] != "52":
        bad = deepcopy(starts)
        bad[0]["compiled"]["bill"]["compilation"] = 0
        rejects("free_compiler","missing compile work",lambda: audit.verify(opening,commitments,bad,runs))

    # Replay literal full requests, outputs AND charges with swapped external roles.
    # Neither the constructor nor the worker API accepts a role/identity field.
    samples = ("learned investigator", "direct investigator")
    role_runs = {}
    for label in samples:
        state = cold("compiled",opening["fleets"][0]["source"])
        gen = jobs("compiled",state["active"])
        records = []
        for event in runs[0]["compiled"]:
            req = next(gen)
            assert req == event["request"]
            response = gen.send(event["answers"])
            assert response == event["submission"]
            records.append(response)
        role_runs[label] = (state, records)
    assert role_runs[samples[0]] == role_runs[samples[1]]
    result["role_swap"] = "identical source, 17 requests, executable outputs and complete bills"

    # Counterfactual targets share the certified prefix and differ on the next job.
    original = opening["fleets"][0]["target"]
    changed = original[:4] + original[4:16][::-1] + original[16:]
    alternate = converse("bootstrap",audit.RAW,changed,BytesIO())
    baseline = runs[0]["bootstrap"]
    assert alternate[:4] == baseline[:4] and alternate[4]["request"] == baseline[4]["request"]
    assert alternate[4]["answers"] != baseline[4]["answers"]
    result["changed_future"] = "four identical releases and identical fifth request before changed disclosure"
    forged = deepcopy(runs)
    forged[0]["bootstrap"][0]["request"]["artifact"] = state["active"] if state["active"]!=audit.RAW else ["4c",""]
    rejects("premature_reuse","premature or stale artifact",lambda: audit.verify(opening,commitments,starts,forged))
    wrong = deepcopy(runs)
    wrong[0]["symbolic"][0]["answers"][0] ^= 1
    rejects("fabricated_target_label","disclosure",lambda: audit.verify(opening,commitments,starts,wrong))
    insufficient = cold("compiled",["00"*32]*12)
    assert len(insufficient["panels"])==12 and insufficient["active"]==audit.RAW
    gen = jobs("bootstrap",audit.RAW)
    for j in range(17):
        req = next(gen)
        assert len(req["xs"])==256
        item = gen.send([0]*256)
        assert j < 11 or item["history_bytes"]==0
    result["insufficient_history"] = "both strategies exhaust 12 panels and release only complete raw targets"
    t = opening["fleets"][0]["target"]
    equal = [x for x,(a,b) in enumerate(zip(audit.bits(t[0]),audit.bits(t[16]),strict=True)) if a!=b]
    require_reps = runs[0]["direct"][0]["request"]["xs"]
    if len(require_reps)==8:
        assert len(equal)==1 and equal[0] not in require_reps
        rejects("false_promise","unrestricted target",lambda: gate.release(
            *unwire(starts[0]["direct"]["active"]),b"\x00",require_reps,[0]*8,False))
    result["unrestricted_difference"] = equal
    return result
