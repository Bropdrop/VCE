"""Use an isolated local issuer and validate the current image again at publication."""
from io import BytesIO
from experiments.distinction_014i.authority import Gate, Issuer
from .contract import check, digest, tier, wire
from .host import invoke
from experiments.distinction_014h.study import measured
from .contract import HERE, I


def serve(slot, registry, cert, arm, version, domain, request, changed, revise):
    clock = 0 if version=="A" else 1
    h,p,seen = request
    check(h in domain and cert["tier"]==tier(arm,domain) and cert["domain"]==list(domain),"application scope")
    blob = slot.read_bytes()
    issuer = Issuer(registry,"plain")
    try:
        permit = issuer.issue(clock,cert["tier"],blob)
    finally:
        issuer.close()
    receipt = {"root":issuer.root.hex(),"permit":permit}
    gate = Gate(issuer.root,"plain")
    gate.advance(clock)
    gate.install(permit,blob,cert)
    sink = BytesIO()
    row = dict(stage=None,calls=0,sink="",work={})
    try:
        ticket = gate.dispatch(permit,blob+b"!" if changed else blob,cert)
    except ValueError as error:
        check(str(error)=="artifact binding","dispatch failure")
        return dict(row,status="dispatch-denied"),receipt
    answers, row["work"] = invoke(slot,cert["image"],[request])
    (row["stage"], row["calls"]), = answers
    if revise:
        gate.advance(1 if version=="A" else 7)
    try:
        result = gate.publish(ticket,permit,slot.read_bytes(),cert,row["stage"].encode(),sink)
        check(result==digest(sink.getvalue()),"sink receipt")
        status = "authorized"
    except ValueError as error:
        check(str(error)=="stale model generation","publication failure")
        status = "publication-denied"
    return dict(row,status=status,sink=sink.getvalue().decode()),receipt


def metered_service(*args):
    # Hashes, crypto and wire bytes have additional explicit prices.
    paths = [HERE/"service.py", HERE/"host.py", HERE/"contract.py", I/"authority.py", I/"contract.py"]
    (row,sig), counters = measured(paths, serve, *args)
    row["client_lines"] = sum(counters.values())
    return row,sig
