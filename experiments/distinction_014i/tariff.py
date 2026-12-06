"""Logical ticks. Keep governance and learning charges separate from matched 014H edge work."""
from .contract import HERE,wire


def tooling(adaptive):
    common=sum((HERE/n).stat().st_size for n in ("authority.py","contract.py","tariff.py","cashier.py","run.py"))
    selector=sum((HERE/n).stat().st_size for n in ("governor.py","client.py")) if adaptive else 0
    return common,selector


def startup(adaptive, registry, history_bytes):
    common,selector=tooling(adaptive)
    fees=dict(governance_tooling=2*common, key_generation=4096, key_registry=64,
              certified_registry_io=2*len(wire(registry)),authority_boot=256)
    if adaptive:
        fees.update(selector_tooling=2*selector,
                    source_invoice_reads=history_bytes)
    return fees


def host_fees(size,cert,grant,issue,replace,previous,work,report_size,state_bytes,receipt_bytes,registry_bytes,adaptive):
    # Use raw 64-byte signatures, charging hex-encoded delivery as it was actually transmitted.
    signed_size=len(wire([grant,"0"*128]))
    proof_bytes=len(wire(cert))
    checks=2+int(issue)
    return dict(control_code_rent=(sum(tooling(adaptive))+7)//8, master_rent=(size+7)//8, master_install=size if replace else 0,
        retire_old=int(replace and previous), certification_delivery=proof_bytes if replace else 0,
        key_and_registry_rent=(32+registry_bytes+7)//8, approval_rent=(signed_size+proof_bytes+7)//8,
        signature_issue=4096*issue, signature_checks=4096*checks,
        grant_io=signed_size*(checks+2*issue),binding_reads=checks*(size+proof_bytes),
        issuance_reads=issue*(size+proof_bytes+len(wire(grant))), admin_transitions=8+4*issue,
        accounting_work=work, private_bundle_hash=report_size, bundle_stage_publish=2*report_size,
        bundle_transient_rent=(report_size+7)//8,
        learner_state_rent=(state_bytes+7)//8, learner_receipt_io=receipt_bytes)
