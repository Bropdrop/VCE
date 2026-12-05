"""Attacks on the claims and deployment boundary, including their exact rejections."""
from copy import deepcopy
from . import audit, deployment, gate, machine


def controls(data):
    opening, commits, plans, observations, submissions = data
    results = {}

    def reject(name, expected, fn):
        try:
            fn()
        except ValueError as error:
            if str(error) != expected:
                raise
            results[name] = str(error)
        else:
            raise AssertionError("unexpected acceptance: " + name)

    empty = [bytes(32)] * 12
    p, ids = deployment.history("learned", empty.__getitem__)
    assert ids is None and len(p) == 12
    from .trial import prepare_arm
    fallback = prepare_arm("learned", empty.__getitem__)
    assert all(plan["blob"] == b"R".hex() and len(plan["xs"]) == 256 for plan in fallback["plans"])
    results["unresolved_source"] = "12 panels exhausted; all jobs require 256 labels"
    src = [bytes.fromhex(v) for v in opening["fleets"][0]["source"][:plans[0]["learned"]["panels"]]]
    plan = plans[0]["learned"]["plans"][0]
    blob, xs = bytes.fromhex(plan["blob"]), plan["xs"]
    proof = gate.source(blob, src)
    ys = observations[0]["learned"][0]
    program = machine.fit(blob, xs, ys)
    reject("constant_quotient", "source mismatch", lambda: gate.source(b"L" + bytes(96), src))
    reject("forged_program", "receipt mismatch", lambda: gate.release(
        blob, proof, bytes([program[0] ^ 1]), xs, ys, True))
    reject("incomplete_labels", "incomplete release", lambda: gate.release(
        blob, proof, program, xs[:-1], ys[:-1], True))
    reject("different_source_artifact", "unbound source proof", lambda: gate.release(
        blob + b"!", proof, program, xs, ys, True))
    reject("outside_promise", "unrestricted target", lambda: gate.release(
        blob, proof, program, xs, ys, False))
    # Give the gate the wrong contract. Its eight observed responses pass;
    # the reserved checker must find the concrete differing input.
    unrestricted = audit.bits(opening["fleets"][0]["target"][16])
    assert [unrestricted[x] for x in xs] == ys
    gate.release(blob, proof, program, xs, ys, True)
    results["false_promise"] = {
        "representatives_agree": len(xs),
        "refutations": [x for x in range(256) if machine.predict(blob, program, x) != unrestricted[x]]}
    assert len(results["false_promise"]["refutations"]) == 1
    changed = deepcopy(observations)
    changed[0]["learned"][0][0] ^= 1
    reject("false_disclosure", "query or label mismatch",
           lambda: audit.verify(opening, commits, plans, changed, submissions))
    foreign = deepcopy(commits)
    foreign[0][12] = foreign[1][12]
    reject("swapped_world", "unsealed allocation",
           lambda: audit.verify(opening, foreign, plans, observations, submissions))
    lost = deepcopy(submissions)
    lost[0]["learned"].pop()
    reject("missing_control", "missing job", lambda: audit.verify(opening, commits, plans, observations, lost))
    wrong = deepcopy(submissions)
    wrong[0]["learned"][0]["cumulative"] -= 1
    reject("incomplete_invoice", "invoice cumulative",
           lambda: audit.verify(opening, commits, plans, observations, wrong))
    # At the investigator call boundary the only target input is the recorded receipt.
    # Replay with the complete other 248 answers changed: its frozen eight-label program is identical.
    alternate = [y if x in xs else 1-y for x, y in enumerate(audit.bits(opening["fleets"][0]["target"][0]))]
    assert machine.fit(blob, xs, [alternate[x] for x in xs]) == program
    results["unobserved_answers_changed"] = "identical fit from eight disclosed labels"
    return results
