"""Derive the second version from the qualified 014H standalone packages."""
from io import BytesIO
from zipfile import ZipFile
from experiments.distinction_014c.forecast import choose, quotes
from experiments.distinction_014c.planning import tree
from experiments.distinction_014h.compiler import CHECKPOINTS, cases, choice, emit, price_tree
from experiments.distinction_014h.study import measured
from experiments.distinction_014f.images import pack
from .contract import G,H,HERE,NAMES,PRIOR,TIERS,check,digest,read,wire
from .reference import ENGINE,QUOTES,answer,qualify


def revise(old,tier):
    with ZipFile(BytesIO(old)) as z:
        entries = [(info,z.read(info)) for info in z.infolist()]
    replacements={}
    if tier=="plain":
        src=dict((info.filename,data) for info,data in entries)[QUOTES]
        check(src.count(b"TIMES = (3, 4, 11)")==1,"forecast source")
        replacements[QUOTES]=src.replace(b"TIMES = (3, 4, 11)",b"TIMES = (3, 4, 4, 11)")
    else:
        horizons={}
        for h,j in CHECKPOINTS:
            branches={}
            for shape in (("full","six","other") if j else ("full",)):
                full = shape=="full"
                six = bool(j) if full else shape=="six"
                times=[t for t in PRIOR["B"] if not full or t>j]
                model=tree if tier=="deep" else quotes
                actions=[choose(model(h,p,j,j if full else 0,six,times)) for p in range(16,113)]
                branches[shape]=price_tree(actions)
            node=branches["full"]
            if j:
                node=choice("retained == j",node,choice("groups == 6",branches["six"],branches["other"]))
            horizons.setdefault(h,{})[j]=node
        block=emit(cases("self.h",{h:cases("j",nodes) for h,nodes in horizons.items()}),"            ")
        src=next(data.decode() for info,data in entries if info.filename==ENGINE)
        start=src.index("        else:\n",src.index("        if retained == j and j and sorted"))+len("        else:\n")
        end=src.index("        self.action = action",start)
        replacements[ENGINE]=(src[:start]+"\n".join(block)+"\n"+src[end:]).encode()
    buf=BytesIO()
    with ZipFile(buf,"w") as z:
        for info,data in entries:
            z.writestr(info,replacements.get(info.filename,data))
    return buf.getvalue()


def prepare(folder):
    historical=read(H/"evidence/images.json")
    base,_=pack("direct")
    tools=[HERE/n for n in ("contract.py","reference.py","build.py")]
    tools += [H/"certify.py",H/"compiler.py",H/"study.py",G/"isolated.py"]
    tools += [HERE.with_name("distinction_014c")/n for n in ("forecast.py","planning.py","verify.py")]
    tools += [HERE.with_name("distinction_014e")/"verify.py",HERE.with_name("distinction_014a")/"audit.py"]
    items={}
    for v in PRIOR:
        for tier in TIERS:
            name=NAMES[tier]
            prior=historical[name]
            old=base if tier=="plain" else (H/f"evidence/{name}.pyz").read_bytes()
            check(digest(old)==prior["sha256"],"unapproved ancestor")
            image,work=(old,{}) if v=="A" else measured(tools,revise,old,tier)
            tag=v+"-"+tier
            path=folder/(tag+".pyz")
            path.write_bytes(image)
            answer.cache_clear()
            (cert,io,lines),ver=measured(tools,qualify,v,tier,path,base,historical["direct"]["sha256"])
            # A reuses its purchased 014H qualification. New independent version certification is charged for both.
            bill=dict(qualified_ancestor=sum(prior["bill"].values()), tools=2*sum(p.stat().st_size for p in tools),
                      revise=sum(work.values()), build_io=len(old)+len(image) if v=="B" else 0,
                      proof=sum(ver.values())+lines, qualification_io=io, inspection=2*len(image)+len(base),
                      certificate_io=2*len(wire(cert)))
            items[tag]=dict(bill=bill,certificate=cert,bytes=len(image))
    return items
