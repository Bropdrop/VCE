"""Independent row-oriented reader, feature interpreter and exhaustive scorer."""
from collections import Counter
from decimal import Decimal, localcontext
from functools import lru_cache
import hashlib
from math import isqrt
import re

from .common import CONTRACT, binding, hashof, need, validate_expr

FIELD=dict(compact="bits",bm25="words",tfidf="words",char="grams",graph="edges",title="titles",low="sketch")


def split(s,n):
    return [m.group() for m in re.finditer("[abcdefghijklmnopqrstuvwxyz0123456789]+",s.lower())][:n]


@lru_cache(maxsize=32768)
def number(term):
    return int(hashlib.sha256(term.encode("ascii")).hexdigest()[:16],16)


def vector(f,seq,title):
    if f=="bits":
        return {word:1 for word in set(seq).intersection(CONTRACT["compact"])}
    if f=="edges":
        return Counter(seq[i-1]+"|"+seq[i] for i in range(1,len(seq)))
    if f=="words" or f=="titles":
        return Counter(seq if f=="words" else title)
    result=Counter()
    for word,mult in Counter(seq).items():
        if f=="sketch":
            val=number(word)
            result[str(val&31)]+=mult*(1 if (val//32)%2 else -1)
        elif f=="grams":
            padded="^"+word+"$"
            for a,b,c in zip(padded,padded[1:],padded[2:]):
                result[str(number(a+b+c)&511)]+=mult
        else:
            raise ValueError("unknown document feature")
    return {k:v for k,v in result.items() if v}


def certify(docs,obj,atoms,scope):
    fields=sorted({FIELD[a] for a in atoms})
    need(set(obj)=={"version","scope","binding","fields","rows"} and obj["version"]==CONTRACT["version"] and
         obj["scope"]==scope and obj["binding"]==hashof(binding(docs)) and obj["fields"]==fields and
         set(obj["rows"])==set(docs),"stale or foreign index")
    work=0
    for did,raw in docs.items():
        title=split(raw[0],48)
        seq=title+split(raw[1],256)
        expected={f:dict(vector(f,seq,title)) for f in fields}
        need(obj["rows"][did]==dict(doc=hashof(raw),features=expected),"incorrect bound document features")
        work+=sum(sum(abs(v) for v in row.values()) for row in expected.values())
    return work


@lru_cache(maxsize=16384)
def idf(n,df,bm):
    with localcontext() as ctx:
        ctx.prec=50
        if bm:
            x=Decimal(1)+Decimal(2*n-2*df+1)/Decimal(2*df+1)
            return round(Decimal(10000)*x.ln())
        return round(Decimal(10000)*(1+(Decimal(n+1)/Decimal(df+1)).ln()))


class Reader:
    def __init__(self,obj,atoms):
        self.data={}
        self.atoms=sorted(set(atoms))
        n=len(obj["rows"])
        self.n=n
        for a in self.atoms:
            f=FIELD[a]
            rows={did:row["features"][f] for did,row in obj["rows"].items()}
            df=Counter()
            for v in rows.values():
                df.update(v.keys())
            lengths={i:sum(v.values()) for i,v in rows.items()}
            norm={}
            if a not in ("compact","bm25"):
                weights={k:(1 if a=="low" else idf(n,v,False)) for k,v in df.items()}
                norm={i:sum((weights[k]*v)**2 for k,v in row.items()) for i,row in rows.items()}
            self.data[a]=(rows,df,lengths,sum(lengths.values()),norm)

    def channels(self,qid,text):
        seq=split(text,96)
        out={}
        for a in self.atoms:
            rows,df,lens,total,norm=self.data[a]
            q=vector(FIELD[a],seq,seq)
            qw={t:(1 if a in ("low","compact") else idf(self.n,df[t],a=="bm25")) for t in q}
            qnorm=sum((v*qw[t])**2 for t,v in q.items())
            raw={}
            for did,row in rows.items():
                if did==qid:
                    continue
                terms=q.keys() & row.keys()
                if a=="compact":
                    s=len(terms)
                elif a=="bm25":
                    s=sum(q[t]*(22*total*row[t]*qw[t]//(10*total*row[t]+3*total+9*self.n*lens[did])) for t in terms)
                else:
                    dot=sum(q[t]*row[t]*qw[t]**2 for t in terms)
                    s=isqrt((dot*10**6)**2//(qnorm*norm[did]))*(1 if dot>0 else -1) if dot else 0
                raw[did]=s
            buckets={}
            prev=None
            for pos,(did,s) in enumerate(sorted(raw.items(),key=lambda item:-item[1]),1):
                if prev!=s:
                    rank=pos
                    prev=s
                buckets[did]=10**6//(60+rank)
            out[a]=buckets
        return out


def order(channels,expr):
    validate_expr(expr)
    scores=Counter()
    for atom,weight in expr:
        for doc,val in channels[atom].items():
            scores[doc]+=weight*val
    return sorted(scores,key=lambda doc:(-scores[doc],doc)),dict(scores)


def certify_ranking(channels,expr,ranking,values):
    need(order(channels,expr)==(ranking,values),"incorrect final scores or ranked order")
