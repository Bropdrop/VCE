"""Deterministic boundary cases on fresh, disposable role-owned stores."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from .protocol import Destination, Witness
from .wire import digest, enroll, key_at, policy


class Boundaries(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        pins={}
        for role in ("destination","witness"):
            pins[role]=enroll(role,root/role,"boundary")["data"]["public"]
        self.contract=policy("boundary",pins["witness"],pins["destination"])
        self.dest_path=root/"destination/inventory.db"
        self.dest_key=key_at(root/"destination")
        self.dest=Destination(self.dest_path,self.contract,self.dest_key,create=True)
        self.w=Witness(root/"witness/witness.db",self.contract,key_at(root/"witness"),create=True)
        self.addCleanup(self.w.db.close)
        self.addCleanup(self.close_dest)
        self.op=digest(["boundary","one"])

    def close_dest(self):
        self.dest.db.close()
        self.dest.lock.close()

    def test_issued_but_never_delivered(self):
        hello=self.dest.snapshot()
        g=self.w.decide(hello,"redeem",self.op)["data"]["grant"]
        self.close_dest()
        self.dest=Destination(self.dest_path,self.contract,self.dest_key)
        fresh=self.dest.snapshot()
        self.assertEqual(self.dest.apply(g),{"outcome":"LOST_SESSION"})
        self.assertEqual(self.w.decide(fresh,"redeem",self.op)["data"]["outcome"],"UNCERTAIN")
        self.assertEqual(self.w.decide(fresh,"revoke",digest(["f"]))["data"]["outcome"],"UNCERTAIN")
        self.assertEqual(self.dest.db.execute("SELECT balance FROM inventory").fetchone(),(7,))
        self.assertEqual(self.w.pending(),g)

    def test_deadline_is_exclusive(self):
        g=self.w.decide(self.dest.snapshot(),"redeem",self.op)["data"]["grant"]
        with patch("experiments.wolfprint_005.protocol.time.time",return_value=g["data"]["expires"]):
            self.assertEqual(self.dest.apply(g),{"outcome":"EXPIRED_OR_INVALID"})
        self.assertEqual(self.dest.snapshot()["data"]["seq"],0)

    def test_same_witness_foreign_run(self):
        g=self.w.decide(self.dest.snapshot(),"redeem",self.op)["data"]["grant"]
        other=self.dest_path.parent/"independent-store"
        other.mkdir()
        target=Destination(other/"db",dict(self.contract,run="different"),self.dest_key,create=True)
        try:
            self.assertEqual(target.apply(g),{"outcome":"WRONG_RESOURCE"})
            self.assertEqual(target.snapshot()["data"]["seq"],0)
        finally:
            target.db.close()
            target.lock.close()


if __name__=="__main__":
    unittest.main()
