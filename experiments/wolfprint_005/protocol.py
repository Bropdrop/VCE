"""Serial witness grants and a destination-owned transactional inventory."""
import fcntl
import json
import os
import secrets
import sqlite3
import time

from .wire import CAPACITY, Invalid, checked, digest, encode, require, signed

LIFETIME = 180


class Store:
    def __init__(self, path, contract, role, key, *, create=False):
        self.key, self.contract = key, contract
        self.scope = digest(contract)
        self.genesis = digest(["genesis", self.scope])
        require(key.public_key().public_bytes_raw().hex()==contract[role], "wrong local role")
        if create:
            os.close(os.open(path, os.O_WRONLY|os.O_EXCL|os.O_CREAT, 0o600))
        self.db = sqlite3.connect(path.resolve().as_uri()+"?mode=rw", uri=True)
        self.db.execute("PRAGMA synchronous=FULL")
        if create:
            with self.db:
                self.db.execute("CREATE TABLE anchor(scope TEXT PRIMARY KEY, role TEXT NOT NULL)")
                self.db.execute("INSERT INTO anchor VALUES(?,?)", (self.scope,role))
                self.db.execute("CREATE TABLE log(seq INTEGER PRIMARY KEY, op TEXT UNIQUE NOT NULL, "
                                "grant TEXT NOT NULL, receipt TEXT NOT NULL)")
        require(self.db.execute("SELECT * FROM anchor").fetchall()==[(self.scope,role)], "wrong database enrollment")

    def head(self):
        row = self.db.execute("SELECT receipt FROM log ORDER BY seq DESC LIMIT 1").fetchone()
        if row:
            last = json.loads(row[0])
            r = checked(self.contract["destination"],"receipt",last)
            require(r["scope"] == self.scope, "receipt scope")
            return r["seq"], r["tip"], r["balance"], r["revoked"], last
        return 0, self.genesis, CAPACITY, False, None

    def record(self, grant, receipt):
        g = grant["data"]
        self.db.execute("INSERT INTO log VALUES(?,?,?,?)", (g["seq"],g["op"],encode(grant),encode(receipt)))


def result_for(grant, balance, tick):
    g=grant["data"]
    require(g["action"] in ("redeem","revoke") and g["issued"]<=tick<g["expires"]==g["issued"]+LIFETIME,
            "EXPIRED_OR_INVALID")
    return dict(scope=g["scope"],seq=g["seq"],op=g["op"],prior=g["prior"],grant=digest(grant),
                tip=digest([g["prior"],digest(grant)]),balance=balance-(g["action"]=="redeem"),
                revoked=g["action"]=="revoke",at=tick)


class Destination(Store):
    def __init__(self, path, contract, key, *, create=False):
        # One endpoint process owns this private store. Session capabilities live only in this process.
        self.lock = (path.parent/"writer.lock").open("a+b")
        fcntl.flock(self.lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        super().__init__(path,contract,"destination",key,create=create)
        if create:
            with self.db:
                self.db.execute("CREATE TABLE inventory(id INTEGER PRIMARY KEY CHECK(id=1), "
                                "balance INTEGER NOT NULL CHECK(balance>=0), revoked INTEGER CHECK(revoked IN (0,1)))")
                self.db.execute("INSERT INTO inventory VALUES(1,?,0)",(CAPACITY,))
        self.session = secrets.token_hex(32)
        self.snapshot()

    def snapshot(self):
        seq,tip,balance,revoked,last=self.head()
        require(self.db.execute("SELECT balance,revoked FROM inventory WHERE id=1").fetchone()==(balance,revoked),
                "inventory and receipt disagree")
        return signed(self.key,"challenge",dict(scope=self.scope,session=self.session,seq=seq,tip=tip,last=last))

    def apply(self, grant):
        try:
            g=checked(self.contract["witness"],"grant",grant)
            require(g["scope"]==self.scope,"WRONG_RESOURCE")
            with self.db:
                self.db.execute("BEGIN IMMEDIATE")
                old=self.db.execute("SELECT grant,receipt FROM log WHERE op=?",(g["op"],)).fetchone()
                if old:
                    require(json.loads(old[0])==grant,"CONFLICT")
                    return dict(outcome="RECORDED",receipt=json.loads(old[1]))
                seq,tip,balance,revoked,_=self.head()
                require(not revoked,"REVOKED")
                require(g["session"]==self.session,"LOST_SESSION")
                require(g["seq"]==seq+1 and g["prior"]==tip,"STALE_CUT")
                r=result_for(grant,balance,int(time.time()))
                require(r["balance"]>=0,"EMPTY")
                self.db.execute("UPDATE inventory SET balance=?,revoked=? WHERE id=1",(r["balance"],r["revoked"]))
                receipt=signed(self.key,"receipt",r)
                self.record(grant,receipt)
            return dict(outcome="APPLIED",receipt=receipt)
        except Invalid as exc:
            return dict(outcome=str(exc))


class Witness(Store):
    def __init__(self,path,contract,key,*,create=False):
        super().__init__(path,contract,"witness",key,create=create)
        if create:
            with self.db:
                self.db.execute("CREATE TABLE pending(id INTEGER PRIMARY KEY CHECK(id=1), grant TEXT NOT NULL)")

    def pending(self):
        row=self.db.execute("SELECT grant FROM pending WHERE id=1").fetchone()
        return json.loads(row[0]) if row else None

    def decide(self, challenge, action=None, operation=None):
        # Only this witness's trusted local policy can request issuance or revocation.
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            c=checked(self.contract["destination"],"challenge",challenge)
            require(c["scope"]==self.scope and len(bytes.fromhex(c["session"]))==32,"challenge scope")
            seq,tip,balance,revoked,last=self.head()
            open_grant=self.pending()
            grant=None
            if (c["seq"],c["tip"],c["last"]) != (seq,tip,last):
                if open_grant and c["seq"]==seq+1 and c["last"]:
                    receipt=checked(self.contract["destination"],"receipt",c["last"])
                    require(receipt==result_for(open_grant,balance,receipt["at"]) and c["tip"]==receipt["tip"],
                            "nonmatching destination receipt")
                    self.record(open_grant,c["last"])
                    self.db.execute("DELETE FROM pending")
                    seq,tip,balance,revoked,last=self.head()
                    open_grant=None
                    outcome="SETTLED"
                else:
                    outcome="STALE_CUT"
            else:
                outcome="CURRENT"
            if outcome!="STALE_CUT":
                if open_grant:
                    g=open_grant["data"]
                    if c["session"]!=g["session"]:
                        outcome="UNCERTAIN"
                    elif (action,operation)==(g["action"],g["op"]):
                        outcome,grant="ISSUED",open_grant
                    else:
                        outcome="OUTSTANDING"
                elif action is not None:
                    require(action in ("redeem","revoke") and type(operation) is str and
                            len(operation)==64 and bytes.fromhex(operation).hex()==operation, "operation")
                    if revoked:
                        outcome="REVOKED"
                    elif self.db.execute("SELECT 1 FROM log WHERE op=?",(operation,)).fetchone():
                        outcome="SPENT"
                    else:
                        now=int(time.time())
                        grant=signed(self.key,"grant",dict(scope=self.scope,seq=seq+1,prior=tip,session=c["session"],
                                     action=action,op=operation,issued=now,expires=now+LIFETIME))
                        self.db.execute("INSERT INTO pending VALUES(1,?)",(encode(grant),))
                        outcome="ISSUED"
            reply=dict(scope=self.scope,request=digest([challenge,action,operation]),outcome=outcome,
                       seq=seq,tip=tip,last=last,grant=grant)
        return signed(self.key,"answer",reply)
