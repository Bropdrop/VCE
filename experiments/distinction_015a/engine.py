"""Bounded document features, executable indexes and competition-rank fusion."""
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from functools import lru_cache
from hashlib import sha256
from math import isqrt
import re

from .common import CONTRACT, binding, hashof, need, validate_expr

FIELDS={"compact":"bits","bm25":"words","tfidf":"words","char":"grams","graph":"edges","title":"titles","low":"sketch"}


def tokens(text,limit):
    return re.findall(r"[a-z0-9]+",text.lower())[:limit]


@lru_cache(maxsize=32768)
def code(word):
    return int.from_bytes(sha256(word.encode()).digest()[:8],"big")


def extract(words,title,fields):
    out={}
    if "bits" in fields:
        present=set(words)
        out["bits"]={w:1 for w in CONTRACT["compact"] if w in present}
    if "words" in fields:
        out["words"]=dict(Counter(words))
    if "titles" in fields:
        out["titles"]=dict(Counter(title))
    if "edges" in fields:
        out["edges"]=dict(Counter(a+"|"+b for a,b in zip(words,words[1:])))
    if "grams" in fields:
        grams=Counter()
        for word,n in Counter(words).items():
            padded="^"+word+"$"
            for i in range(len(padded)-2):
                grams[str(code(padded[i:i+3])%512)]+=n
        out["grams"]=dict(grams)
    if "sketch" in fields:
        sketch=Counter()
        for w,n in Counter(words).items():
            h=code(w)
            sketch[str(h%32)]+=n if h&32 else -n
        out["sketch"]={k:n for k,n in sketch.items() if n}
    return out


def build(docs,atoms,scope,old=None):
    fields=sorted({FIELDS[a] for a in atoms})
    rows={}
    emitted=reused=0
    for did,(title,body) in docs.items():
        h=hashof([title,body])
        before=(old or {}).get("rows",{}).get(did,{})
        if before.get("doc")!=h:
            before={}
        existing={k:v for k,v in before.get("features",{}).items() if k in fields}
        missing=set(fields)-existing.keys()
        additions={}
        if missing:
            t=tokens(title,48)
            additions=extract(t+tokens(body,256),t,missing)
        emitted+=sum(sum(abs(v) for v in channel.values()) for channel in additions.values())
        reused+=len(existing)
        rows[did]={"doc":h,"features":{**existing,**additions}}
    return {"version":CONTRACT["version"],"scope":scope,"binding":hashof(binding(docs)),
            "fields":fields,"rows":rows},dict(emitted=emitted,reused_fields=reused)


@lru_cache(maxsize=16384)
def weight(n,df,bm):
    with localcontext() as ctx:
        ctx.prec=50
        x=(Decimal(n+1)/(Decimal(df)+Decimal(".5"))).ln() if bm else 1+(Decimal(n+1)/Decimal(df+1)).ln()
        return int((10000*x).to_integral_value())


def cosine(dot,product):
    if not product or not dot:
        return 0
    sign=1 if dot>0 else -1
    return sign*isqrt((dot*1000000)**2//product)


class Index:
    def __init__(self,obj,atoms):
        self.ids=sorted(obj["rows"])
        self.n=len(self.ids)
        self.atoms=sorted(set(atoms))
        self.postings={}
        self.norm={}
        self.length={}
        self.total={}
        for field in sorted({FIELDS[a] for a in atoms}):
            postings=defaultdict(list)
            lens={}
            for did in self.ids:
                vector=obj["rows"][did]["features"][field]
                lens[did]=sum(vector.values())
                for term,v in vector.items():
                    postings[term].append((did,v))
            self.postings[field]=postings
            self.length[field]=lens
            self.total[field]=sum(lens.values())
            norm=Counter()
            if any(FIELDS[a]==field and a not in ("bm25","compact") for a in atoms):
                for values in postings.values():
                    w=1 if field=="sketch" else weight(self.n,len(values),False)
                    for did,v in values:
                        norm[did]+=(v*w)**2
            self.norm[field]=norm

    def channels(self,qid,text):
        words=tokens(text,96)
        fv=extract(words,words,self.postings)
        eligible=[did for did in self.ids if did!=qid]
        answer={}
        for atom in self.atoms:
            f=FIELDS[atom]
            scores=Counter()
            qnorm=0
            for term,qt in fv[f].items():
                values=self.postings[f].get(term,())
                if atom=="bm25":
                    total=self.total[f]
                    idf=weight(self.n,len(values),True)
                    for did,tf in values:
                        denom=(10*tf+3)*total+9*self.length[f][did]*self.n
                        scores[did]+=qt*(idf*22*tf*total//denom)
                elif atom=="compact":
                    for did,_ in values:
                        scores[did]+=1
                else:
                    w=1 if atom=="low" else weight(self.n,len(values),False)
                    qnorm+=(qt*w)**2
                    for did,tf in values:
                        scores[did]+=qt*tf*w*w
            if atom not in ("bm25","compact"):
                scores={i:cosine(v,qnorm*self.norm[f][i]) for i,v in scores.items()}
            counts=Counter(scores.get(i,0) for i in eligible)
            rank=1
            fusion={}
            for val in sorted(counts,reverse=True):
                fusion[val]=1000000//(60+rank)
                rank+=counts[val]
            answer[atom]={i:fusion[scores.get(i,0)] for i in eligible}
        return answer


def rank(channels,expr):
    validate_expr(expr)
    first=channels[expr[0][0]]
    values={did:sum(w*channels[a][did] for a,w in expr) for did in first}
    return sorted(values,key=lambda i:(-values[i],i)),values
