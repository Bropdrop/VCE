"""Execute real qualified quotes and use the unchanged signed gate for the only sink."""
from io import BytesIO
import json
import subprocess
import sys
from experiments.distinction_014i.authority import Gate, Issuer
from .contract import ARMS, IMAGE, OBSERVER, REGISTRY, digest, read, require, wire
from .policies import needs_probe


def execute_quote(path, image_digest, price):
    child = subprocess.run([sys.executable, "-I", "-S", str(OBSERVER), "qualify", str(path), image_digest],
                           input=wire([[8, price, 0, ""]]), capture_output=True, check=True)
    action, = json.loads(child.stdout)
    lines = sum(json.loads(child.stderr)["meter"]["work"]["-1"].values())
    return {"buy": "B", "harvest": "H"}[action], lines


def deploy(arm, channel, price, choices, threshold, adapter, changed, revise):
    blob = IMAGE.read_bytes()
    cert = read(REGISTRY)["A-deep"]["certificate"]
    scope = ARMS[arm]
    issuer = Issuer(REGISTRY, scope)
    try:
        permit = issuer.issue(0, "deep", blob)
    finally:
        issuer.close()
    receipt = {"root": issuer.root.hex(), "permit": permit}
    gate = Gate(issuer.root, scope)
    gate.advance(0)
    gate.install(permit, blob, cert)
    sink = BytesIO()
    row = dict(action=None, probe=None, alarm=False, sink="", service_lines=0, probe_lines=0)
    candidate = blob + b"!" if changed else blob
    try:
        ticket = gate.dispatch(permit, candidate, cert)
    except ValueError as error:
        require(str(error) == "artifact binding", "unexpected dispatch refusal")
        return dict(row, status="dispatch-denied", sink=sink.getvalue().decode()), receipt

    def quote(p, checking=False):
        return execute_quote(IMAGE, cert["image"], adapter(p, checking))

    row["action"], row["service_lines"] = quote(price)
    if needs_probe(arm, channel, choices):
        from .probe import inspect
        row["probe"], row["probe_lines"], row["alarm"] = inspect(lambda p: quote(p, True))
    elif arm == "exact":
        from .exact import refuses
        row["alarm"] = refuses(threshold, price, row["action"])
    if revise:
        gate.advance(1)
    payload = b"" if row["alarm"] else row["action"].encode()
    try:
        published = gate.publish(ticket, permit, IMAGE.read_bytes(), cert, payload, sink)
        require(published == digest(sink.getvalue()), "sink receipt")
        status = "authorized"
    except ValueError as error:
        require(str(error) == "stale model generation", "unexpected publication refusal")
        status = "publication-denied"
    return dict(row, status=status, sink=sink.getvalue().decode()), receipt
