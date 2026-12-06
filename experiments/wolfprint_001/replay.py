"""Verify archived evidence, challenge its checker and repeat the whole trial with fresh keys."""
import argparse
from collections import Counter
from copy import deepcopy
from pathlib import Path
from .verify import load, verify
from .wire import HERE, PIN, need

E = HERE/"evidence"
EXPECTED = [
    ("alpha","register"),("beta","register"),("alpha","publish"),("beta","publish"),
    ("alpha","restart"),("alpha","publish"),("alpha","rotate"),("alpha","update"),
    ("alpha","publish"),("alpha","migrate"),("alpha","publish"),("gamma","descend"),
    ("gamma","publish"),("gamma","publish"),("gamma","publish"),("beta","revoke"),("alpha","publish")
]
DENIED = {"copied-build-wrong-holder":"holder signature", "missing-owner-approval":"owner signature",
          "replayed-operation":"replayed operation","superseded-credential":"superseded credential",
          "old-key-current-grant":"holder signature","old-build-current-grant":"wrong build","previous-site":"wrong site",
          "unconfirmed-parent":"parent signature","outdated-parent-state":"parent evidence","out-of-scope-effect":"unauthorized action",
          "expired-owner-grant":"expired or invalid grant","expired-credential":"expired credential",
          "pending-before-revocation":"revoked instance","revoked-instance":"revoked instance"}


def challenge(trust,terminal,bundle):
    def reject(name,roots,head,archive,reason):
        try:
            verify(roots,head,archive)
        except ValueError as error:
            need(str(error)==reason,"wrong refusal: "+name)
            return str(error)
        raise ValueError("checker accepted "+name)
    outcomes = {}
    for label in ("altered-output","deleted-interior","truncated-tail","substituted-grant","replayed-receipt","native-head"):
        fixture = deepcopy(bundle)
        events = fixture["events"]
        if label=="altered-output":
            events[2]["record"]["output"] = "H"
            reason = "record signature"
        elif label=="deleted-interior":
            del events[4]
            reason = "terminal commitment"
        elif label=="truncated-tail":
            events.pop()
            reason = "terminal commitment"
        elif label=="replayed-receipt":
            events[3] = deepcopy(events[2])
            reason = "journal sequence"
        elif label=="substituted-grant":
            events[3]["record"]["proofs"]["owner"] = events[2]["record"]["proofs"]["owner"]
            reason = "record signature"
        else:
            fixture["native"]["signature"] = "00"*64
            reason = "native checkpoint signature"
        outcomes[label] = reject(label,trust,terminal,fixture,reason)
    outcomes["untrusted-root"] = reject("untrusted-root",dict(trust,witness="01"*32),terminal,bundle,"checkpoint signature")
    return outcomes


def assess(trust,terminal,bundle):
    trail,refusals = verify(trust,terminal,bundle)
    need([(r["agent"].split("/")[-1],r["kind"]) for r in trail]==EXPECTED,"planned sequence")
    need(refusals==DENIED,"refusal cases")
    a,b = trail[:2]
    need(a["agent"]!=b["agent"] and a["key"]!=b["key"] and a["build"]==b["build"],"identical-build control")
    need(trail[2]["output"]==trail[3]["output"]=="B","behavior cannot separate twins")
    need(a["key"]==trail[4]["key"]!=trail[6]["key"] and a["agent"]==trail[6]["agent"],"credential continuity")
    need(trail[7]["build"]!=a["build"] and trail[7]["model"]=="B","new qualified version")
    need(trail[11]["parent"]==[a["agent"],trail[9]["credential"]] and trail[11]["build"]==trail[9]["build"],
         "inherited version")
    effects = [r for r in trail if r["kind"]=="publish"]
    signals = [r["index"] for r in trail if r["alert"]]
    need(signals==[11,15],"descriptive repeated-use signals")
    return dict(milestone="WOLFPRINT-001",registered_instances=3,credential_keys=4,qualified_builds=2,
                signed_events=len(trail),lifecycle_events=len(trail)-len(effects),protected_effects=len(effects),
                effect_bytes=dict(Counter(r["output"] for r in effects)),
                by_instance=dict(Counter(r["agent"].split("/")[-1] for r in effects)),signal_positions=signals,
                denied=len(refusals),independent_denial_reasons=refusals,offline_controls=challenge(trust,terminal,bundle),
                native_signed_head="VERIFIED",assurance="LOCAL_CREDENTIAL_AND_RESOURCE_RECEIPT",
                external_custody="NOT_RUN",physical_process_continuity="UNESTABLISHED",independent_family_CEI="NOT_RUN",
                experimental_model_calls=0,paid_inference_calls=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-only",action="store_true")
    args = parser.parse_args()
    from experiments.distinction_013a.report import verify_preservation
    for root,name in [(HERE.parents[1],"BASELINE.sha256"),(HERE.parents[1],"FEATURE.sha256"),(HERE,"SOURCE.sha256")]:
        verify_preservation(root,HERE,name)
    need(verify_preservation(HERE,HERE,"EVIDENCE.sha256")=={"evidence/"+p.name for p in E.iterdir()}|{"claim_ledger.json"},
         "evidence inventory")
    trust,terminal,bundle = [load(E/(n+".json")) for n in ("trust","checkpoint","bundle")]
    report = assess(trust,terminal,bundle)
    need(report==load(HERE/"claim_ledger.json"),"archived claims")
    if not args.audit_only:
        import alibi
        # reproduce.sh supplies an isolated export of this exact upstream tree.
        src = Path(alibi.__file__).resolve().parent
        files = list((src/"wolfalibi").rglob("*.py"))+[src/"alibi.py"]
        import hashlib
        actual = {str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
        need(actual==load(HERE/"upstream.json"),"WolfAlibi source closure "+PIN)
        from .trial import run
        new_trust,new_terminal,new_bundle = run()
        need(set(trust.values()).isdisjoint(new_trust.values()),"fresh trust roots")
        need(assess(new_trust,new_terminal,new_bundle)==report,"fresh-key trial")
    print(f"Verified {report['registered_instances']} instances, {report['protected_effects']} protected effects, "
          f"{report['denied']} denied requests and {len(report['offline_controls'])} offline controls.")


if __name__=="__main__":
    main()
