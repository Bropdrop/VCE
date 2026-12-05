"""Independent census from scalar truth tables, including all rank-ordered program offers."""
from itertools import permutations
from vce.checker import check
from vce.contract import encode, key, load, require
from .allocation import ROOT, HERE

SINGLES = ("none","0","1","2")
ALL = (*SINGLES,"catalogue","raw")
POLICIES = ("select","pooled","rotate","never","always0","always1","always2","catalogue","raw")
HISTORY = POLICIES[:3]


def read(folder,name):
    return load(folder/(name+".json"))


def size(files):
    return sum((ROOT/f).stat().st_size for f in files)


def invert(code,width):
    return [m for m in range(1<<width) if sum(code>>x&1 for x in range(1<<width) if x&m==x)%2]


def poly_price(terms):
    if not terms:
        return 1
    return sum(1 if m==0 else 2*m.bit_count()-1 for m in terms)+len(terms)-1


def source_audit(folder):
    panels = read(folder,"sources")
    proofs = read(folder,"discoveries")
    require(len(panels)==len(proofs)==3,"source scope")
    for panel,rec in zip(panels,proofs,strict=True):
        model=rec["model"]
        values=check(panel,model)
        require(values is not None,"uncertified source")
        bit=max(i for i in range(panel["bits"]) if len({v>>i&1 for v in values})==2)
        body=invert(sum((v>>bit&1)<<x for x,v in enumerate(values)),3)
        search=model["candidates"]*(1+panel["bits"])+model["xor_work"]
        bill=dict(observe=344,construction=64,search=search,verification=64+search+24*panel["bits"],
                  records=len(encode(panel))+len(encode(model)),diagnosis=128,
                  installation_check=8*sum(2+m.bit_count() for m in body),installed_bytes=len(encode(body))+len(encode(model)))
        require(body==rec["body"] and bill==rec["bill"],"source definition or billing")
    return proofs


def candidates(table, installed, raw):
    yield ["raw",table],120
    if raw:
        return
    t=invert(table,4)
    yield ["flat",t],poly_price(t)
    for i in range(4):
        off=sum((table>>(x&~(1<<i))&1)<<x for x in range(16))
        on=sum((table>>(x|(1<<i))&1)<<x for x in range(16))
        a,b=invert(off,4),invert(on^off,4)
        yield ["split",i,a,b],3+poly_price(a)+poly_price(b)
    for tag,body in installed.items():
        local=[sum(m&x==m for m in body)%2 for x in range(8)]
        for order in permutations(range(4)):
            words=[sum(((x>>i)&1)<<j for j,i in enumerate(order)) for x in range(16)]
            for gated in (False,True):
                sig=sum((local[v%8] * (v//8 if gated else 1))<<i for i,v in enumerate(words))
                rest=invert(table^sig,4)
                yield ["call",tag,list(order),gated,rest],4+poly_price(body)+2*gated+(1+poly_price(rest) if rest else 0)


def invoice(table, action, sources, horizons):
    prefix="experiments/distinction_013b/"
    files=[prefix+n+".py" for n in ("compiler","service","gate","machine")]+["vce/contract.py"]
    bodies,installation={},0
    if action.isdigit():
        r=sources[int(action)]
        bodies[action]=r["body"]
        installation=sum(r["bill"].values())
        files+=["vce/engine.py","vce/checker.py",prefix+"source.py","experiments/distinction_013a/tariff.py"]
    if action=="catalogue":
        # The catalogue identities must also equal the learned source columns at all eight inputs.
        for i, mask in enumerate((232,216,150)):
            body=invert(mask,3)
            require(body==sources[i]["body"],"fixed catalogue truth column")
            bodies[str(i)]=body
            installation+=len(encode(body))+sum(8*(m.bit_count()+2) for m in body)
        files+=[prefix+"source.py"]
    plans=list(candidates(table,bodies,action=="raw"))
    fees=dict(observations=688,install=installation,image=size(files),
              planning=sum(20+len(encode(p)) for p,_ in plans))
    price_rows=[(sum(fees.values())+len(encode(p))+18*t+32,2*t) for p,t in plans]
    result={}
    for h in horizons:
        j=min(range(len(plans)),key=lambda j:price_rows[j][0]+h*price_rows[j][1])
        program,t=plans[j]
        costs=dict(fees,program=len(encode(program)),release=18*t+32,execute=2*h*t)
        result[str(h)]=dict(program=program,costs=costs,price=sum(costs.values()),candidates=len(plans))
    return result,price_rows


def first_profitable(base,extended):
    """First positive integral h where some installed program beats every base program."""
    first=None
    for fixed,rate in extended:
        lo,hi=1,None
        for base_fixed,base_rate in base:
            slope=base_rate-rate
            gap=fixed-base_fixed
            if slope>0:
                lo=max(lo,gap//slope+1)
            elif slope<0:
                upper=(-gap-1)//(-slope)
                hi=upper if hi is None else min(hi,upper)
            elif gap>=0:
                hi=0
        if hi is None or lo<=hi:
            first=lo if first is None else min(first,lo)
    return first


def verify(folder):
    files=("allocation","discoveries","history-prices","training","decisions","public")
    lock=read(folder,"freeze")
    require(lock==dict(design=(HERE/"DESIGN.sha256").read_text(),hashes={n:key(read(folder,n)) for n in files}),"freeze")
    allocation=read(folder,"allocation")
    require(allocation=={n:key(read(folder,n)) for n in ("sources","history","public","reserved","draws")},"allocation")
    src=source_audit(folder)
    history=read(folder,"history")
    tariff=read(folder,"training")
    prefix="experiments/distinction_013b/"
    bills=dict(source=sum(sum(r["bill"].values()) for r in src),labels=len(history)*688,compilation=0,
               verification=0,code=size([prefix+s+".py" for s in ("run","policy","compiler","machine","gate","service","source")]
                +["vce/checker.py","vce/engine.py","vce/contract.py","experiments/distinction_013a/tariff.py"]))
    previous=[]
    for past in history:
        quotes={}
        for a in SINGLES:
            offers,_=invoice(past["table"],a,src,(1,64,1024))
            quotes[a]={h:o["price"] for h,o in offers.items()}
            for o in offers.values():
                t=o["costs"]
                bills["compilation"]+=t["planning"]
                bills["verification"]+=t["release"]+t["program"]
        previous.append(dict(context=past["context"],quotes=quotes))
    bills["archive"]=sum(len(encode(v)) for v in [read(folder,"sources"),history,src,previous])
    require(previous==read(folder,"history-prices") and tariff==bills,"historical forecasting invoices")
    jobs=read(folder,"public")
    decisions=read(folder,"decisions")
    reserved=read(folder,"reserved")
    contexts=list(dict.fromkeys(j["context"] for j in jobs))
    execution=read(folder,"execution")
    require(len(jobs)==24 and len(history)==16 and len(contexts)==4 and set(reserved)=={j["id"] for j in jobs},
            "evaluation scope")
    require(len(set(reserved.values())|{r["table"] for r in history})==40,"repeated table")
    counts={arm:dict(training_and_policy=size([prefix+"policy.py"])+(sum(tariff.values()) if arm in HISTORY else 0),
                     decisions=0,deployments=0,answers=0,promoted=0) for arm in POLICIES}
    verdicts=[]
    sensitivity=[]
    oracle=0
    for j,d,x in zip(jobs,decisions,execution,strict=True):
        h=j["sweeps"]
        require(d["job"]==j and x["id"]==j["id"] and set(d["decisions"])==set(x["executed"])==set(POLICIES),
                "decision or execution scope")
        prices,frontiers={},{}
        for a in ALL:
            offers,frontiers[a]=invoice(reserved[j["id"]],a,src,[h])
            require(offers[str(h)]==x["offers"][a],"wrong generation, offer or local invoice")
            prices[a]=offers[str(h)]["price"]
        require(set(x["offers"])==set(ALL),"counterfactual scope")
        oracle+=min(prices[a] for a in SINGLES)
        sensitivity.append(dict(id=j["id"],first_sweeps={a:first_profitable(frontiers["none"],frontiers[a]) for a in SINGLES[1:]}))
        for arm in POLICIES:
            scores={}
            if arm in HISTORY:
                ctx=contexts[(contexts.index(j["context"])+1)%4] if arm=="rotate" else j["context"]
                pool=[row for row in previous if arm=="pooled" or row["context"]==ctx]
                scores={a:sum(row["quotes"][a][str(h)] for row in pool) for a in SINGLES}
                action=min(SINGLES,key=scores.get)
                work=16+4*len(pool)+4
            else:
                action={"never":"none","always0":"0","always1":"1","always2":"2"}.get(arm,arm)
                work=1
            decision=dict(action=action,scores=scores,work=work)
            require(decision==d["decisions"][arm] and x["executed"][arm]==16*h,"policy or served count")
            c=counts[arm]
            c["decisions"]+=work+len(encode(decision))+len(encode(j))
            c["deployments"]+=prices[action]
            c["answers"]+=16*h
            c["promoted"]+=action.isdigit()
        chosen=d["decisions"]["select"]["action"]
        best=min(SINGLES,key=prices.get)
        gain=prices["none"]-prices[chosen]
        verdict=("correct_abstention" if best=="none" else "missed_opportunity") if chosen=="none" else (
            "profitable_promotion" if gain>0 else "unprofitable_promotion")
        verdicts.append(dict(id=j["id"],context=j["context"],horizon=h,selected=chosen,best=best,gain=gain,
                             margin_none_vs_best_install=prices["none"]-min(prices[a] for a in SINGLES[1:]),verdict=verdict))
    for c in counts.values():
        c["total"]=c["training_and_policy"]+c["decisions"]+c["deployments"]
    return dict(arms=counts,oracle_local=oracle,verdicts=verdicts,supplementary_horizon_sensitivity=sensitivity)
