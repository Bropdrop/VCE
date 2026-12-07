"""Constructed decision boundaries, data binding and executable selection controls."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
from .wire import BM25, TFIDF, Bill, need, write


def controls():
    from .certificate import check
    from .gate import decide
    from .worker import admission
    from experiments.distinction_015e.verify import score_check
    rejected={}
    def reject(name, callback):
        try:
            callback()
        except ValueError as e:
            rejected[name]=str(e)
        else:
            raise AssertionError("accepted "+name)
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        docs={"a":["","amber grey"],"b":["","amber amber amber grey grey grey"],"c":["","amber"],
              "d":["","grey jade"],"e":["","jade "*12+"amber "*3]}
        p=dict(docs=docs,queries={"q":"amber"},labels={"q":{"c":1}})
        write(folder/"fit.json",p)
        raw=(folder/"fit.json").read_bytes()
        header=dict(corpus="fixture",version="015F-v1",phase="fit",packet_sha256=sha256(raw).hexdigest(),
                    bytes=len(raw),queries=1,grades=1)
        write(folder/"quote.json",header)
        pin=sha256((folder/"quote.json").read_bytes()).hexdigest()
        bound=len(raw)+32768+4096
        proof=admission("certified",bound+1,"fixture",folder,pin,Bill())
        need(proof["opened"] and proof["chosen"]==TFIDF,"positive fit fixture")
        cert=proof["certificate"]
        bad=deepcopy(cert)
        bad["terms"][1]=0
        reject("changed lower-bound term",lambda:check(header,bound+1,bad))
        bad=deepcopy(cert)
        bad["enter"]=False
        reject("incorrect certified decision",lambda:check(header,bound+1,bad))
        reject("cross-corpus quote",lambda:admission("direct",bound,"other",folder,pin,Bill()))
        write(folder/"fit.json",dict(p,labels={"q":{"a":2}}))
        reject("changed fit input",lambda:admission("certified",bound+1,"fixture",folder,pin,Bill()))
        (folder/"fit.json").unlink()
        for v in (bound-1,bound):
            b=Bill()
            decision=admission("certified",v,"fixture",folder,pin,b)
            need(not decision["opened"] and decision["chosen"]==BM25 and
                 not any(b[k] for k in ("fit_read_bytes","grades_delivered","retrieval_queries")), "skip read")
        need(decide("fees",bound,header,"fixture",Bill())[0], "weaker bound")
        write(folder/"quote.json",dict(header,bytes=0))
        reject("altered quote with original pin",lambda:admission("direct",bound,"fixture",folder,pin,Bill()))
        reject("invalid grade count",lambda:decide("direct",bound,dict(header,grades=-1),"fixture",Bill()))
        reject("false recorded quality",lambda:score_check(["c","a"],{"c":1},{"ndcg10":0}))
        (folder/"quote.json").unlink()
        need(not admission("fixed",bound,"fixture",folder,None,Bill())["opened"], "fixed read quote")
    return dict(strict_skip=True,tie_skips=True,fee_only_enters_at_full_bound=True,
                missing_packet_skip=True,baseline_without_quote=True,positive_fit=proof["metrics"],
                rejected=rejected)
