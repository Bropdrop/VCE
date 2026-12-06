"""Single-writer protected resource. Both SQLite files participate in each commit."""
import secrets
import sqlite3
import time
from contextlib import closing, contextmanager

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .wire import check, digest, encode, sign
import json

INSTANCE = "urn:wolfprint:fixture:alpha"
AUDIENCE = "wolfprint/publications"
TTL = 60


def genesis(run):
    return [0, digest(["genesis", run])]


@contextmanager
def database(folder, create=False):
    mode = "rwc" if create else "rw"
    with closing(sqlite3.connect(f"file:{folder}/journal.db?mode={mode}", uri=True)) as db:
        db.execute("ATTACH DATABASE ? AS local", (f"file:{folder}/head.db?mode={mode}",))
        if create:
            db.execute("CREATE TABLE events(seq INTEGER PRIMARY KEY, entry TEXT NOT NULL)")
            db.execute("CREATE TABLE local.head(id INTEGER PRIMARY KEY CHECK(id=1), seq INTEGER, hash TEXT)")
        db.execute("BEGIN IMMEDIATE")
        with db:
            yield db


def current(db, run):
    tip = genesis(run)
    for seq, raw in db.execute("SELECT seq,entry FROM events ORDER BY seq"):
        event = json.loads(raw)
        if seq != tip[0] + 1 or event["data"]["previous"] != tip:
            raise ValueError("journal chain")
        tip = [seq, digest(event)]
    if db.execute("SELECT seq, hash FROM local.head WHERE id=1").fetchone() != tuple(tip):
        raise ValueError("local head")
    return tip


def recover(folder, run, checkpoint, pinned_digest, witness_key, origin):
    if not checkpoint or not pinned_digest or not witness_key:
        raise ValueError("missing checkpoint")
    if digest(checkpoint) != pinned_digest:
        raise ValueError("checkpoint pin")
    statement = check(witness_key, "checkpoint", checkpoint)
    with database(folder) as db:
        tip = current(db, run)
        if statement != {"run": run, "source": origin, "destination": "destination", "head": tip}:
            raise ValueError("checkpoint history")
        last = db.execute("SELECT entry FROM events WHERE seq=?", (tip[0],)).fetchone()
        if not last or json.loads(last[0])["data"]["effect"] != "sealed:destination":
            raise ValueError("handoff missing")
    return tip


class Resource:
    def __init__(self, folder, run, role, trust, journal_key, tip, previous_issuer=None):
        self.folder, self.run, self.role = folder, run, role
        self.trust, self.key, self.tip = trust, journal_key, tip
        self.issued = set()
        self.previous_issuer = previous_issuer

    def challenge(self, grant, action):
        request = {"grant": digest(grant), "nonce": secrets.token_hex(32),
                   "previous": list(self.tip), "action": action, "run": self.run}
        self.issued.add(digest(request))
        return request

    def decide(self, grant, request, response):
        with database(self.folder) as db:
            if current(db, self.run) != self.tip:
                raise ValueError("resource continuity")
            now = int(time.time())
            before = list(self.tip)
            last = db.execute("SELECT entry FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            prior = json.loads(last[0])["data"]["effect"] if last else None
            reason, effect = self.authorize(grant, request, response, now, prior)
            self.issued.discard(digest(request))
            entry = None
            tip = before
            if reason == "allowed":
                entry = sign(self.key, "event", {"previous": before, "request": digest(request),
                                                 "effect": effect, "run": self.run, "time": now})
                tip = [before[0] + 1, digest(entry)]
                db.execute("INSERT INTO events VALUES(?,?)", (tip[0], encode(entry).decode()))
                db.execute("UPDATE local.head SET seq=?, hash=? WHERE id=1", tuple(tip))
        self.tip = tip
        return sign(self.key, "decision", {"grant": grant, "request": request, **response,
                                           "before": before, "after": tip, "time": now,
                                           "reason": reason, "entry": entry})

    def authorize(self, grant, req, response, now, prior):
        try:
            if self.previous_issuer and grant["data"]["epoch"] == 1:
                old = check(self.previous_issuer, "grant", grant)
                if old["run"] == self.run and old["instance"] == INSTANCE:
                    return "retired epoch", None
            g = check(self.trust["issuer"], "grant", grant)
            if req["run"] != self.run or g["run"] != self.run or req["grant"] != digest(grant):
                return "binding", None
            if digest(req) not in self.issued or req["previous"] != self.tip:
                return "spent challenge", None
            p = check(self.trust["attestor"], "peer", response["attestation"])
            message = digest(["request", req])
            if p["request"] != message or response["proof"] != p["proof"]:
                return "binding", None
            Ed25519PublicKey.from_public_bytes(bytes.fromhex(g["holder"])).verify(
                bytes.fromhex(response["proof"]), bytes.fromhex(message))
            if (g["instance"], g["epoch"], g["host"], g["holder"]) != (
                    INSTANCE, 1 if self.role == "source" else 2, self.trust["host"], self.trust["holder"]):
                return "identity", None
            if (p["pid"], p["uid"], p["image"], p["host"]) != (
                    self.trust["enrolled_pid"], self.trust["uid"], self.trust["image"], g["host"]):
                return "workload", None
            if g["audience"] != AUDIENCE:
                return "audience", None
            if g["expires"] - g["issued"] != TTL or not g["issued"] <= now < g["expires"]:
                return "expired", None
            if req["action"] not in g["scope"]:
                return "scope", None
            transitions = {("source", None, "publish"): "published:B",
                           ("source", "published:B", "handoff"): "sealed:destination",
                           ("destination", "sealed:destination", "activate"): "active:destination",
                           ("destination", "active:destination", "publish"): "published:H"}
            effect = transitions.get((self.role, prior, req["action"]))
            return ("allowed", effect) if effect else ("state", None)
        except (InvalidSignature, ValueError, TypeError, KeyError):
            return "invalid proof", None
