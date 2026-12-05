"""Historical measurement, pre-outcome selection and subsequent service execution."""
from vce.contract import encode, key, load, require
from .allocation import EVID,HERE,write
from .policy import ACTIONS, ARMS, decide
from .service import image, library, quote, serve
from .source import acquire

HORIZONS = (1,64,1024)


def read(folder,name):
    return load(folder/(name+".json"))


def freeze(folder):
    # This function has no reserved-outcome input. The policy only sees quotes and public metadata.
    panels, histories, jobs = [read(folder,n) for n in ("sources","history","public")]
    sources = acquire(panels)
    write(folder,"discoveries",sources)
    contexts = list(dict.fromkeys(j["context"] for j in jobs))
    history = []
    training = dict(source=sum(sum(s["bill"].values()) for s in sources),labels=0,compilation=0,
                    verification=0,archive=0,code=image(["experiments/distinction_013b/"+s+".py"
                        for s in ("run","policy","compiler","machine","gate","service","source")]+
                        ["vce/checker.py","vce/engine.py","vce/contract.py","experiments/distinction_013a/tariff.py"]))
    for row in histories:
        prices = {}
        training["labels"] += 16*43
        for action in ACTIONS:
            # Model the exact single-horizon customer tariff, including its compiler invoice.
            prices[action]={}
            for h in HORIZONS:
                receipt = quote(row["table"],action,sources,[h])[str(h)]
                prices[action][str(h)] = receipt["price"]
                training["compilation"] += receipt["costs"]["planning"]
                training["verification"] += receipt["costs"]["release"]+receipt["costs"]["program"]
        history.append(dict(context=row["context"],quotes=prices))
    training["archive"]=sum(len(encode(x)) for x in [panels,histories,sources,history])
    write(folder,"history-prices",history)
    write(folder,"training",training)
    selections=[]
    for job in jobs:
        actions={}
        for arm in ARMS:
            action,scores,work=decide(job["context"],job["sweeps"],history,arm,contexts)
            actions[arm]=dict(action=action,scores=scores,work=work)
        selections.append(dict(job=job,decisions=actions))
    write(folder,"decisions",selections)
    files=("allocation","discoveries","history-prices","training","decisions","public")
    write(folder,"freeze",dict(design=(HERE/"DESIGN.sha256").read_text(),hashes={s:key(read(folder,s)) for s in files}))


def open_jobs(folder):
    seal = read(folder,"freeze")
    require(seal["design"]==(HERE/"DESIGN.sha256").read_text() and
            all(key(read(folder,n))==h for n,h in seal["hashes"].items()),"broken decision freeze")
    alloc=read(folder,"allocation")
    require(all(key(read(folder,n))==h for n,h in alloc.items()),"allocation drift")
    reserved=read(folder,"reserved")
    sources=read(folder,"discoveries")
    rows=[]
    for entry in read(folder,"decisions"):
        job=entry["job"]
        h=job["sweeps"]
        table=reserved[job["id"]]
        # Manufacture each distinct counterfactual deployment, including repeated source acquisition.
        offers={}
        for action in (*ACTIONS,"catalogue","raw"):
            local_sources = sources
            if action.isdigit():
                i=int(action)
                rebuilt=acquire([read(folder,"sources")[i]])[0]
                require(rebuilt==sources[i],"source reacquisition drift")
                local_sources={i:rebuilt}
            offers[action]=quote(table,action,local_sources,[h])[str(h)]
        executed={}
        for arm,choice in entry["decisions"].items():
            act=choice["action"]
            executed[arm]=serve(table,offers[act],library(act,sources)[0],h)
        rows.append(dict(id=job["id"],offers=offers,executed=executed))
    write(folder,"execution",rows)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=("freeze","open"))
    (freeze if parser.parse_args().phase=="freeze" else open_jobs)(EVID)
