"""Build, certify and query a pinned JSON index without loading executable document content."""
import argparse
import json
from pathlib import Path

from . import engine, reference
from .common import ATOMS, binding, hashof, need, pack, read, validate_expr, write


def seal(docs,obj,expr,scope):
    validate_expr(expr)
    checked=reference.certify(docs,obj,[a for a,_ in expr],scope)
    return dict(scope=scope,expr=expr,index=hashof(obj),documents=hashof(binding(docs))),checked


def restore(obj,manifest,pin,docs,scope,expr):
    need(hashof(manifest)==pin and manifest["scope"]==scope and manifest["expr"]==expr and
         hashof(obj)==manifest["index"] and obj["scope"]==scope and
         obj["binding"]==manifest["documents"]==hashof(binding(docs)),"stale or incorrectly bound index")
    return engine.Index(obj,[a for a,_ in expr])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    for name in ("index","search"):
        q=sub.add_parser(name)
        q.add_argument("--documents",required=True,type=Path,help='JSON object of ID to [title, body]')
        q.add_argument("--index",required=True,type=Path)
        q.add_argument("--scope",required=True)
        if name=="index":
            q.add_argument("--expr",required=True,help='JSON list of [atom, weight] pairs')
        else:
            q.add_argument("--pin",required=True)
            q.add_argument("--query",required=True)
            q.add_argument("--qid",default=None)
            q.add_argument("--limit",type=int,default=10,choices=range(1,101),metavar="1..100")
    args=p.parse_args()
    docs=read(args.documents)
    metadata=args.index.with_suffix(args.index.suffix+".seal")
    if args.action=="index":
        expr=json.loads(args.expr)
        validate_expr(expr)
        obj,_=engine.build(docs,[a for a,_ in expr],args.scope)
        record,_=seal(docs,obj,expr,args.scope)
        write(args.index,obj)
        write(metadata,record)
        print(hashof(record))
    else:
        obj,record=read(args.index),read(metadata)
        index=restore(obj,record,args.pin,docs,args.scope,record["expr"])
        order,values=engine.rank(index.channels(args.qid,args.query),record["expr"])
        print(json.dumps([[k,values[k]] for k in order[:args.limit]]))


if __name__=="__main__":
    main()
