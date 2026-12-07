"""Trial constants and ordinary input/output metering, with no retrieval imports."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from experiments.distinction_015a.common import CORPORA, hashof, need, pack, read, write

HERE = Path(__file__).resolve().parent
ARMS = ("fixed", "always", "fees", "direct", "certified")
VALUES = (250000, 1000000, 4000000)
BM25 = [["bm25", 1]]
TFIDF = [["tfidf", 1]]


class Bill(Counter):
    def load(self, path, key, pin=None):
        import json
        raw = path.read_bytes()
        self[key] += len(raw)
        if pin is not None:
            need(sha256(raw).hexdigest() == pin, "artifact pin")
        return json.loads(raw)

    def receipt(self):
        prices = {"retrieval_queries": 2048, "grades_delivered": 32768, "assessor_requests": 2048}
        return dict(units=dict(self), ticks=sum(v * prices.get(k,1) for k,v in self.items()))
