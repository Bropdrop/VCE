"""Independent functional, accounting and decision audit. No deployment/compiler imports."""
from collections import Counter
from hashlib import sha256, shake_256
from itertools import permutations
from vce.checker import check
from .wire import HERE,ROOT,encode,key,read,require

ARMS=("adaptive","always","never","volume","uniform","rotated","hand","source_free")
PREFIX="experiments/distinction_013c/"


def bytes_at(length,*parts):
    return shake_256(("/".join(["013C","v1",*map(str,parts)])).encode()).digest(length)


def low_nibble(meta,data):
    if meta["group"]!="intermittent":
        return data[0]%16
    p=(2,16)[meta["member"]%2]
    reset=0 if len(set(meta["table"][:4]))==1 else 1
    return sum((reset if b%p==0 else 1-reset)*(2**i) for i,b in enumerate(data[:4]))


def audit_allocation(public,meta,allocation):
    require(key(public)==allocation["public_hash"] and key(meta)==allocation["metadata_hash"],"allocation lock")
    require(len(public)==len(meta)==12,"machine count")
    perm=list(permutations(range(4)))
    log=[]
    seen=set()
    for i,(r,m) in enumerate(zip(public,meta,strict=True)):
        g=("reversible","suffix","intermittent")[i//4]
        member=i%4
        token=bytes_at(8,"token",g,member).hex()
        for attempt in range(128):
            b=bytes_at(12,"machine",g,member,attempt)
            p,q=(perm[(256*b[j]+b[j+1])%24] for j in (0,2))
            if g=="reversible":
                table=list(p)+list(q)
            elif g=="suffix":
                table=[p[((p.index(s)%2)*2)+(symbol^(b[4]%2))] for symbol in (0,1) for s in range(4)]
            else:
                table=[b[5]%4 if symbol==b[4]%2 else p[s] for symbol in (0,1) for s in range(4)]
            ok=tuple(table) not in seen and (g!="reversible" or p!=q)
            log.append([g,member,attempt,ok])
            if ok:
                break
        else:
            raise ValueError("allocation exhaustion")
        seen.add(tuple(table))
        require(m==dict(token=token,group=g,member=member,table=table),"allocated transducer")
        expected=[low_nibble(m,bytes_at(4,"history",token,k)) for k in range(16)]
        require(r==dict(token=token,table=table,history=expected),"calibration exposure")
    require(log==allocation["draws"] and set(allocation["packets"])=={m["token"] for m in meta},"draws or scope")


def expanded(t,width):
    # Extend a word by appending one symbol, independent of runtime MSB walking.
    states=[[s] for s in range(4)]
    for _ in range(width):
        states=[[t[(symbol<<2)+old] for old in row for symbol in (0,1)] for row in states]
    flag=bytes(col[0] if len(set(col))==1 else 255 for col in zip(*states))
    return bytes(v for row in states for v in row),flag


def jobs(meta,n,commit,flag4,flag8):
    t=meta["table"]
    digest=sha256()
    answers=bytearray()
    count4=count8=0
    # Look up only single-bit transitions; never use a deployment's predicted answers.
    for j in range(n):
        data=bytes_at(261,"held",meta["token"],n,j)
        s=data[0]%4
        last=(data[256]//16)*16+low_nibble(meta,data[257:261])
        packet=data[1:256]+bytes([last])
        digest.update(bytes([s])+packet)
        for b in packet:
            for k in (7,6,5,4,3,2,1,0):
                s=t[s+4*((b>>k)%2)]
        answers.append(s)
        count4+=flag4[last%16]==255
        count8+=flag8[last]==255
    require(digest.hexdigest()==commit,"packet commitment")
    return answers.hex(),count4,count8


def image(files):
    return sum((ROOT/f).stat().st_size for f in files)


def basic(t):
    return dict(labels=344,common_image=image([PREFIX+n+".py" for n in ("wire","gate","vm","market","delivery")]
                +["vce/contract.py"]),base_build=768,base_check=832,guard_build_check=128,
                common_storage_shipping=2*(len(encode(t))+80),receipt=128)


def installation(mode):
    if mode=="base":
        return {}
    if mode=="learned":
        return dict(compiler_image=image([PREFIX+"learned.py","vce/engine.py","vce/checker.py","experiments/distinction_013a/tariff.py"]),
                    block_build=24576,block_check=25600,block_storage_shipping=2048,install_receipt=96)
    return dict(compiler_image=image([PREFIX+"direct.py"]),block_build=6144,block_check=25600,
                guard_build_check_extra=2048,block_storage_shipping=2560,install_receipt=96)


def audit_source(table,model):
    panel={"width":3,"bits":2,"observations":[[i,t] for i,t in enumerate(table)]}
    require(model.get("mode")=="base" and model.get("terms")==6 and model.get("fuel")==247,"synthesis limits")
    require(check(panel,model)==table,"source certificate")
    require(len(encode(panel))<=2048 and len(encode(model))<=2048,"quoted size cap")
    search=3*model["candidates"]+model["xor_work"]
    compile_fee=8+8*sum(1+sum(2+int.bit_count(m) for m in terms) for terms in model["outputs"])
    fees=dict(construction=64,search=search,verification=112+search,diagnosis=128,
              records=len(encode(panel))+len(encode(model)),compile_gate=compile_fee,source_shipping=len(encode(model)))
    return {"learning_"+k:v for k,v in fees.items()}


def expected_choice(arm,n,nibble,flag4,flag8,hist,learn_fee,direct_fee):
    if arm in ("always","never","hand"):
        return dict(mode={"always":"learned","never":"base","hand":"direct" if 255 in flag4 else "base"}[arm],
                    work=16 if arm=="hand" else 1,samples=0)
    den=1 if arm=="volume" else 16
    qs=list(range(16)) if arm=="uniform" else hist
    uncertain=1 if arm=="volume" else sum(flag4[v]==255 for v in qs)
    samples=16 if arm in ("adaptive","source_free","rotated") else 0
    work=1 if arm=="volume" else 32
    diff=4*uncertain
    fee=learn_fee
    action="learned"
    if arm=="source_free":
        unresolved=sum(flag8[16*hi+v]==255 for hi in range(16) for v in qs)
        den=256
        diff=6*16*uncertain-2*unresolved
        fee=direct_fee
        action="direct"
        work+=2304
    gross=n*256*diff
    return dict(mode=action if gross>den*fee else "base",samples=samples,work=work+8,denominator=den,
                forecast_gross_numerator=gross,setup_numerator=den*fee)


def audit(folder):
    alloc,public,meta,plans,logs,anchors=[read(folder,k) for k in
            ("allocation","public","metadata","decisions","execution","opportunities")]
    audit_allocation(public,meta,alloc)
    require(len(plans)==len(logs)==36,"job scope")
    design=(HERE/"DESIGN.sha256").read_bytes()
    require(read(folder,"freeze")==dict(design=sha256(design).hexdigest(),allocation=key(alloc),
            opportunities=key(anchors),decisions=key(plans)),"freeze mismatch")
    floor=sum(installation("learned").values())
    cap=64+2*(247*9)+64+48+128+4096+2048+8*(2+60)+8
    require(1024<floor and floor+cap<262144,"structural opportunity floor or ceiling")
    facts=[]
    rows=[]
    totals={a:Counter() for a in ARMS}
    oracle=0
    for j,(plan,log) in enumerate(zip(plans,logs,strict=True)):
        i=j//3
        m=meta[i]
        t=m["table"]
        n=(1,64,256)[j%3]
        token=m["token"]
        require(plan["token"]==log["token"]==token and plan["n"]==log["n"]==n,"job identity")
        require(set(plan["choices"])==set(log["arms"])==set(ARMS) and
                set(log["receipts"])=={"base","learned","direct"},"arm or counterfactual scope")
        word4,f4=expanded(t,4)
        word8,f8=expanded(t,8)
        answers,c4,c8=jobs(m,n,alloc["packets"][token][str(n)],f4,f8)
        price={}
        for mode,(word,flags,scans) in dict(base=(word4,f4,c4),learned=(word8,f4,c4),direct=(word8,f8,c8)).items():
            receipt=log["receipts"][mode]
            costs=basic(t)|installation(mode)
            if mode=="learned":
                acquired=audit_source(t,receipt["model"])
                require(sum(acquired.values())<=cap,"unfunded source")
                costs.update(acquired)
            else:
                require(receipt["model"] is None,"free source")
            costs["execution"]=5*n+256*scans*(6 if mode=="base" else 2)
            require(receipt==dict(block=word.hex(),guard=flags.hex(),model=receipt["model"],answers=answers,
                                  scans=scans,costs=costs),"wrong transition, guard, answer or price")
            price[mode]=sum(costs.values())
        gain=price["base"]-price["learned"]
        oracle+=min(price["base"],price["learned"])
        if m["group"]=="reversible" and n in (1,256) or m["group"]=="suffix":
            expected_gain=(m["group"]=="reversible" and n==256)
            require((gain>0)==expected_gain,"opportunity proof refuted")
            facts.append([token,n,"gain" if expected_gain else "loss"])
        for arm in ARMS:
            history=public[(i+int(arm=="rotated"))%12]["history"]
            d=expected_choice(arm,n,word4,f4,f8,history,floor+cap,sum(installation("direct").values()))
            require(d==plan["choices"][arm],"decision disagreement")
            path="fixed" if arm in ("always","never","hand") else "policy"
            bill=dict(policy_image=image([PREFIX+path+".py"]),history_queries=43*d["samples"],history_storage=d["samples"],
                      decision_work=d["work"],decision_storage=len(encode(d)))
            cost=price[d["mode"]]+sum(bill.values())
            require(log["arms"][arm]==dict(mode=d["mode"],decision_bill=bill,total=cost),"incomplete invoice")
            stat=totals[arm]
            stat.update(dict(total=cost,decision=sum(bill.values()),local=price[d["mode"]],answers=n))
            if arm not in ("hand","source_free"):
                buy=d["mode"]=="learned"
                stat["tp" if buy and gain>0 else "fp" if buy else "fn" if gain>0 else "tn"]+=1
                stat["local_regret"]+=max(0,gain) if not buy else max(0,-gain)
        buy=plan["choices"]["adaptive"]["mode"]=="learned"
        rows.append(dict(token=token,group=m["group"],packets=n,unresolved_nibbles=c4,unresolved_bytes=c8,
                         historical_unresolved=sum(f4[v]==255 for v in public[i]["history"]),
                         learned_gain=gain,local=price,decision="buy" if buy else "pass",
                         gain_after_decision_vs_never=log["arms"]["never"]["total"]-log["arms"]["adaptive"]["total"]))
    require(anchors==dict(setup_floor=floor,setup_upper=floor+cap,source_upper=cap,anchors=facts),"anchor record")
    s=totals["adaptive"]
    two_sided=(s["tp"]+s["fn"]>0 and s["tn"]+s["fp"]>0 and
               4*s["tp"]>=3*(s["tp"]+s["fn"]) and 4*s["tn"]>=3*(s["tn"]+s["fp"]))
    fixed=s["total"]<min(totals[a]["total"] for a in ("always","never"))
    strong=s["total"]<min(totals[a]["total"] for a in ("hand","source_free"))
    return dict(contracts=36,clusters=12,answers_per_arm=s["answers"],totals=totals,contracts_detail=rows,
                oracle_local=oracle,two_sided_selection=two_sided,beats_always_and_never=fixed,
                beats_both_strong=strong,overall_net_advantage=two_sided and fixed and strong)
