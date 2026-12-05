"""Rebuild the public demo, allocation, blind-to-target decisions, invoices and releases."""
from pathlib import Path
from tempfile import TemporaryDirectory
from vce.contract import require
from vce.flagship import demo
from experiments.distinction_013a.report import verify_preservation
from .allocation import EVID,HERE,ROOT,allocate,write
from .controls import controls
from .dominance import census
from .run import freeze,open_jobs
from .verify import HISTORY,POLICIES,read,verify


def claims(results):
    arms=results["arms"]
    total=arms["select"]["total"]
    return dict(milestone="DISTINCTION-013B",unit="development deployment contract",jobs=len(results["verdicts"]),
                source_panels=3,calibration_tables=16,verified_answers_per_arm=arms["select"]["answers"],
                profitable_contracts=sum(r["best"]!="none" for r in results["verdicts"]),
                promoted=arms["select"]["promoted"],complete_economic_endpoint=all(
                    total<arms[a]["total"] for a in POLICIES if a not in HISTORY),
                contextual_advantage=all(total<arms[a]["total"] for a in HISTORY[1:]),
                cost={a:c["total"] for a,c in arms.items()},experimental_model_calls=0,paid_inference_calls=0,
                independent_family_CEI="NOT_RUN", independent_administration="NOT_RUN")


def replay():
    inv=read(HERE,"preservation")
    require(len(verify_preservation(ROOT,HERE,"BASELINE.sha256"))==inv["unchanged"]==inv["total"]-len(inv["updated"]),"inventory")
    verify_preservation(ROOT,HERE,"DESIGN.sha256")
    verify_preservation(ROOT,HERE,"INTEGRATION.sha256")
    verify_preservation(HERE,HERE,"SOURCE.sha256")
    evidence=verify_preservation(HERE,HERE,"EVIDENCE.sha256")
    require(evidence=={"evidence/"+f.name for f in EVID.iterdir()},"unlisted evidence")
    require(verify(EVID)==read(EVID,"results"),"archived audit")
    demo()
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        for name,v in allocate().items():
            write(p,name,v)
        require(read(p,"allocation")==read(EVID,"allocation"),"roster drift")
        freeze(p)
        require(read(p,"freeze")==read(EVID,"freeze"),"decision drift")
        open_jobs(p)
        result=verify(p)
        write(p,"results",result)
        write(p,"posthoc-census",census())
        write(p,"controls",controls(p))
        require(claims(result)==read(HERE,"claim_ledger"),"claims")
        require({f.name for f in p.iterdir()}=={f.name for f in EVID.iterdir()},"scope")
        for f in p.iterdir():
            require(f.read_bytes()==(EVID/f.name).read_bytes(),"regeneration drift "+f.name)
    print("013B verified 24 frozen decisions per policy, nine fleets, complete invoices, "
          "139,392 answers per arm and the supplementary 65,536-function audit.")


if __name__=="__main__":
    replay()
