"""Inspect published evidence, regenerate it in isolation and compare deterministic bytes."""
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_013a.report import verify_preservation
from .allocation import allocate
from .controls import controls
from .run import check_design,freeze,opportunities,score
from .verify import audit
from .wire import EVID,HERE,ROOT,read,require,save


def ledger(r):
    a=r["totals"]["adaptive"]
    return dict(milestone="DISTINCTION-013C",contracts=r["contracts"],machine_clusters=r["clusters"],
                correct_packets_per_arm=r["answers_per_arm"],true_buys=a["tp"],false_buys=a.get("fp",0),
                true_refusals=a["tn"],missed_buys=a["fn"],passes_two_sided_threshold=r["two_sided_selection"],
                beats_always_and_never=r["beats_always_and_never"],beats_both_strong=r["beats_both_strong"],
                overall_net_advantage=r["overall_net_advantage"],complete_fleet_ticks={k:v["total"] for k,v in r["totals"].items()},
                independent_family_CEI="NOT_RUN",independent_administration="NOT_RUN",experimental_model_calls=0,paid_inference_calls=0)


def replay():
    inventory=read(HERE,"preservation")
    require(len(verify_preservation(ROOT,HERE,"BASELINE.sha256"))==inventory["unchanged"]==
            inventory["total"]-len(inventory["updated"]),"baseline inventory")
    check_design()
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    files=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(files=={"evidence/"+f.name for f in EVID.iterdir()},"unlisted evidence")
    require(audit(EVID)==read(EVID,"assessment"),"archived assessment")
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for k,v in allocate().items():
            save(p,k,v)
        require(read(p,"allocation")==read(EVID,"allocation"),"allocation drift")
        save(p,"opportunities",opportunities(read(p,"public"),read(p,"metadata")))
        freeze(p)
        require(read(p,"freeze")==read(EVID,"freeze"),"decision drift")
        score(p)
        results=audit(p)
        save(p,"assessment",results)
        save(p,"controls",controls(p))
        require(ledger(results)==read(HERE,"claim_ledger"),"claim ledger")
        require({f.name for f in p.iterdir()}=={f.name for f in EVID.iterdir()},"evidence scope")
        for f in p.iterdir():
            require(f.read_bytes()==(EVID/f.name).read_bytes(),"regeneration drift "+f.name)
    print("013C reproduced 36 contracts, both opportunity signs, 288 cold policy deployments, "
          "all 3,852 packet answers per arm, release certificates, invoices and controls.")


if __name__=="__main__":
    replay()
