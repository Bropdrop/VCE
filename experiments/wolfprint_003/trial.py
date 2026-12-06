"""Two live site endpoints, two measured launchers and a separate persistent witness process."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager, ExitStack
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time

from alibi import Signer
from wolfalibi.wolfprint_gate import AUDIENCE, WolfPrintGate, hashed, signed
from .transport import Link, call, serving

SITES = ("source", "destination")


def save(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n")


@contextmanager
def process(module, args, *, privileged=False):
    argv = ["sudo", "-n", "--"] if privileged else []
    # The local checkout is a pinned, clean export. sudo strips PYTHONPATH by default.
    argv += ["env", "PYTHONPATH=" + os.environ["PYTHONPATH"], "PYTHONDONTWRITEBYTECODE=1",
             sys.executable, "-m", "experiments.wolfprint_003." + module, *map(str, args)]
    with subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                          env={"PATH": os.defpath}) as proc:
        def read():
            line = proc.stdout.readline()
            if not line:
                raise RuntimeError(module + " closed its control pipe")
            return json.loads(line)
        def exchange(item):
            print(json.dumps(item), file=proc.stdin, flush=True)
            return read()
        try:
            yield read(), exchange
        finally:
            proc.stdin.close()
            if proc.wait(timeout=15):
                raise RuntimeError(module + " failed")


class Fixture:
    def __init__(self, stack, directory, binary):
        self.root = directory
        self.owner, self.signer = Signer(), Signer()
        self.run = secrets.token_hex(16)
        isolated = os.environ.get("GITHUB_ACTIONS") == "true"
        enrollments, self.actors = {}, {}
        for site in SITES:
            args = [binary, self.run, "isolated" if isolated else "local"]
            enrolled, respond = stack.enter_context(process("attestor", args, privileged=isolated))
            if isolated and enrolled["peer"]["uid"] in (0, os.getuid()):
                raise ValueError("hosted worker UID")
            enrollments[site], self.actors[site] = enrolled, respond
        external = directory / "external"
        external.mkdir(mode=0o700)
        witness, self.inspect = stack.enter_context(process("witness_node", [external/"cuts"]))
        self.policy = dict(run=self.run, instance="fixture/alpha", owner=self.owner.pub.hex(),
                           resource=self.signer.pub.hex(), witness=witness, sites=enrollments)
        self.trace = threading.local()
        self.links = {}
        self.gate = WolfPrintGate(directory, self.policy, self.signer, self.exchange, create=True)
        remote = self.inspect({"policy": self.policy, "tip": self.gate.enrollment_tip()})
        self.endpoints = {}
        for site in SITES:
            link = self.links[site] = Link(remote)
            link.connect()
            stack.callback(link.disconnect)
            self.endpoints[site] = stack.enter_context(serving(lambda m, s=site: self.handle(s, m)))
        self.cases = []
        self.service_uid = os.getuid()
        self.overlap = None
        self.admin_arrived = threading.Event()

    def exchange(self, site, message):
        entry = dict(request=message)
        self.trace.exchanges.append(entry)
        try:
            reply = call(self.links[site].port, message)
        except (OSError, EOFError) as exc:
            entry["error"] = type(exc).__name__
            raise
        entry["reply"] = reply
        return reply

    def record(self, site, item, perform):
        self.trace.exchanges = []
        started = int(time.time())
        result = perform()
        body = dict(site=site, input=hashed(item), policy=hashed(self.policy), observed=result,
                    exchanges=self.trace.exchanges, start=started, end=int(time.time()))
        return dict(result, diagnostic=signed(self.signer, "diagnostic", body))

    def handle(self, site, item):
        if item["kind"] == "challenge":
            return self.gate.challenge(site, item["grant"], item["value"])
        return self.record(site, item, lambda: self.decide(site, item))

    def decide(self, site, item):
        if item["kind"] == "ping":
            return {"outcome": "ALIVE"}
        if item["kind"] == "recover":
            return self.gate.recover(site)
        if item["kind"] == "publish":
            return self.gate.publish(site, item["packet"])
        if item["kind"] == "admin":
            self.admin_arrived.set()
            return self.gate.administer(site, item["packet"])
        raise ValueError("unknown operation")

    def grant(self, site, epoch, *, age=0):
        start = int(time.time()) - age
        return signed(self.owner, "grant", dict(policy=hashed(self.policy), site=site, epoch=epoch,
                      holder=self.policy["sites"][site]["holder"], audience=AUDIENCE,
                      values=["B", "H"], start=start, end=start+60))

    def request(self, site, epoch, value="B", who="enrolled", grant=None, **context):
        grant = grant or self.grant(site, epoch)
        nonce = self.submit(site, dict(kind="challenge", grant=grant, value=value))
        request = dict(grant=hashed(grant), operation=nonce["data"]["operation"], value=value,
                       challenge=nonce, **context)
        obs = self.actors[site]({"actor": who, "request": request})
        return {"kind": "publish", "packet": dict(grant=grant, request=request, observation=obs,
                                                  proof=obs["data"]["proof"])}

    def order(self, op, epoch, **context):
        return {"kind": "admin", "packet": signed(self.owner, "order", dict(
            policy=hashed(self.policy), op=op, epoch=epoch, **context))}

    def submit(self, site, message):
        return call(self.endpoints[site], message)

    def case(self, label, site, message):
        result = self.submit(site, message)
        self.cases.append(dict(label=label, site=site, message=message, result=result))
        return result

    def snapshot(self, path):
        path.mkdir(mode=0o700)
        for name in ("resource", "head"):
            shutil.copytree(self.root/name, path/name)

    def report(self, path):
        self.snapshot(path/"current")
        save(path/"trial.json", dict(policy=self.policy, cases=self.cases,
                                     service_uid=self.service_uid, witness=self.inspect("history"), overlap=self.overlap))


def primary(f, output):
    src, dst = SITES
    grant = f.grant(src, 1)
    f.case("sibling", src, f.request(src, 1, who="sibling", grant=grant))
    f.case("source-publish", src, f.request(src, 1, grant=grant))
    f.snapshot(output/"older")
    f.case("forbidden-value", src, f.request(src, 1, "X"))
    f.case("expired-grant", src, f.request(src, 1, grant=f.grant(src, 1, age=61)))
    f.case("permitted-but-unwanted", src, f.request(src, 1, "H"))
    pending = f.request(src, 1)
    f.links[src].disconnect()
    for site in SITES:
        f.case("reachable-"+site, site, {"kind": "ping"})
    f.case("cut-source", src, f.request(src, 1))
    f.case("connected-destination", dst, {"kind":"recover"})
    f.links[dst].disconnect()
    f.case("both-cut-source", src, {"kind":"recover"})
    f.case("both-cut-destination", dst, {"kind":"recover"})
    f.links[dst].connect()
    f.case("move", dst, f.order("move", 1, in_flight=hashed(pending)))
    f.case("new-site-while-partitioned", dst, f.request(dst, 2))
    f.links[src].connect()
    f.case("delayed-source", src, pending)

    packets = [f.request(src, 1), f.request(dst, 2)]
    barrier = threading.Barrier(2)
    def race(index):
        barrier.wait(timeout=5)
        return f.submit(SITES[index], packets[index])
    with ThreadPoolExecutor(2) as pool:
        for i, result in enumerate(pool.map(race, (0, 1))):
            f.cases.append(dict(label="race-"+SITES[i], site=SITES[i], message=packets[i], result=result))
    f.case("replayed-operation", dst, packets[1])

    prepared = f.request(dst, 2)
    revoke = f.order("revoke", 2, in_flight=hashed(prepared))
    f.case("notice-in-transit", dst, f.request(dst, 2, held_order=hashed(revoke["packet"])))
    # Pause only the reply to an already-durable witness advance. The native transaction stays open.
    arrived, release = threading.Event(), threading.Event()
    f.links[dst].hold_advance = (arrived, release)
    f.admin_arrived.clear()
    current = f.request(dst, 2)
    with ThreadPoolExecutor(2) as pool:
        publication = pool.submit(f.submit, dst, current)
        try:
            if not arrived.wait(timeout=4):
                raise RuntimeError("publication never reached the witness")
            revocation = pool.submit(f.submit, src, revoke)
            if not f.admin_arrived.wait(timeout=4):
                raise RuntimeError("revocation never reached the other endpoint")
            with closing(sqlite3.connect((f.root/"resource/state").as_uri()+"?mode=ro", uri=True)) as db:
                visible, = db.execute("SELECT count(*) FROM decisions WHERE kind='event'").fetchone()
            f.overlap = dict(witness=f.inspect("history"), visible_events=visible,
                             publication_returned=publication.done(), revocation_returned=revocation.done())
        finally:
            release.set()
        for label, site, message, future in (("publication-in-progress", dst, current, publication),
                                             ("effective-revoke", src, revoke, revocation)):
            f.cases.append(dict(label=label, site=site, message=message, result=future.result()))
    f.links[dst].hold_advance = None
    f.case("in-flight-after-revoke", dst, prepared)
    f.case("fresh-after-revoke", dst, f.request(dst, 2))
    f.case("current-recovery", src, {"kind":"recover"})
    restored = WolfPrintGate(output/"older", f.policy, f.signer, f.exchange)
    f.cases.append(dict(label="restored-old-pair", site=src, message={"kind":"recover"},
                        result=f.record(src, {"kind":"recover"}, lambda: restored.recover(src))))


def uncertain(f, output):
    f.links["source"].lose_advance_reply = True
    f.case("lost-advance-reply", "source", f.request("source", 1))
    f.links["source"].lose_advance_reply = False
    for site in SITES:
        f.case("uncertain-"+site, site, {"kind":"recover"})
    f.case("retry-after-uncertainty", "source", f.request("source", 1))


def generate(output, enrollment):
    output.mkdir()
    pins = {}
    with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
        os.chmod(tmp, 0o711)
        binary = Path(tmp)/"worker"
        source = Path(__file__).resolve().parents[1]/"wolfprint_002"/"worker.c"
        subprocess.run(["cc", "-Wall", "-Wextra", "-Werror", "-O2", str(source), "-lcrypto", "-o", str(binary)],
                       check=True)
        for scenario in (primary, uncertain):
            location = output/scenario.__name__
            location.mkdir(mode=0o700)
            with tempfile.TemporaryDirectory() as state, ExitStack() as stack:
                fix = Fixture(stack, Path(state), binary)
                pins[scenario.__name__] = hashed(fix.policy)
                save(enrollment, pins)
                scenario(fix, location)
                fix.report(location)
