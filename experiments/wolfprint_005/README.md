# WOLFPRINT-005 · A witness and a separate protected inventory

**Independent-operator qualification is NOT_RUN.** No external operators were available. The engineering rehearsal gives the destination a resource it owns and can actually change. It starts with seven synthetic inventory units. An authorized redemption removes one. The destination stores the new balance, operation ID and signed result in one transaction. The witness holds its authorization history in a different database. [Frozen contract](PROTOCOL.md) · [Packet for two independent operators](OPERATORS.md)

The original hosted run used two concurrently active GitHub-hosted Linux instances with distinct signed, salted kernel boot IDs. A third runner audited the two public database exports. Their balance and settled receipts agreed. The evidence ZIP was retrieved unmodified and checked against its provider digest. Two earlier workflow submissions stopped during configuration validation before either participant ran. [Hosted run](https://github.com/Bropdrop/VCE/actions/runs/47680022531) · [Provider record and enrollment pins](provider.json) · [Retained failed attempts](claim_ledger.json)

## What the rehearsal checks

| Condition | Outcome |
|---|---|
| Destination dies immediately after decrement, before delivering a receipt | On restart the original receipt and a balance of six survive. Its return settles the original grant at the witness. |
| A genuine copy of the initial destination state is opened with a new process session | The original ticket fails there. The witness returns `UNCERTAIN` while the grant is outstanding. After settlement the same old cut returns `STALE_CUT`. |
| A revocation request arrives while the debit is outstanding | It cannot take effect early. The destination first completes its fence transaction. Only its signed receipt allows the witness to acknowledge revocation. |
| An old debit or fence is repeated, or a new debit is requested after revocation | Exact duplicates return their original receipts. The witness refuses fresh authority. The final inventory remains six. |
| An issued ticket was actually never delivered and the destination process dies | A separate local test leaves seven units and the witness still refuses reissuance. Without a trustworthy committed child the two possible histories cannot be distinguished. |

Each party keeps its signing key and live database on its machine. The courier carries six signed message documents plus public enrollments and final audit exports. An independent reader verifies 13 witness decisions, both databases, the original grant and receipt identities, the exact inventory change, and the revocation. Four modified-evidence controls cover a substituted trust root, a falsely reduced inventory, an omitted old-history case and a self-asserted custody qualification. Three additional local tests cover the lost unused grant, the expiry boundary and reuse against a foreign enrollment. The expiry test controls the clock. The campaign uses an actual process kill after commit. [Independent checker](verify.py) · [Scope and safety argument](SAFETY.md)

## Reproduce

On Linux with Python 3.12 and the repository's pinned cryptography dependency, run from the repository root

```sh
bash experiments/wolfprint_005/reproduce.sh
```

This checks the source, evidence and preservation manifests, verifies the provider ZIP offline, starts fresh local participants with disposable keys, and repeats the evidence controls. For a quick check of the original hosted result run `python -m experiments.wolfprint_005.archive`. The local rehearsal shares a kernel and reports that fact. Fresh keys, session challenges and signatures change on each run. [Source inventory](SOURCE.sha256) · [Evidence inventory](EVIDENCE.sha256)

## What changed from 004

004 established safe reconciliation for a *journal publication* at its native gate. In 005 the destination's own transaction changes inventory. The witness advances only after seeing the destination's receipt. That extra boundary creates an observable availability cost when a ticket may have been used and the destination has lost its current evidence. The two experiments use different effect and revocation linearization points. 005 has one synthetic principal per enrollment and a trusted local witness policy. The 004 process-attestation, migration and holder-admission path was reproduced separately. End-to-end delegation of a live 004 admission into 005 remains untested.

The hosted jobs and their initial key exchange share GitHub's administrative control plane. Distinct kernels establish execution separation within that rehearsal. They cannot establish independent key custody, resistance to a shared administrator, or consensus between independently writable replicas. Authorization checks assume an honest witness and resource. New grants require reachable current authority. The result covers the enrolled inventory and its operation-ID contract. Banks, mail delivery and other external systems each need their own transaction or durable idempotency interface. No deployment, access to real funds or external communications were exercised. [Qualification status](claim_ledger.json)
