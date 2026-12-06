# WOLFPRINT-004 · Recovering an uncertain witness outcome

Two clients tried to settle the same interrupted publication. One obtained a durable cancellation, the other found the journal ready. When the original finish request finally arrived, the witness returned the cancellation. For a different publication the witness had committed before its reply was lost. The resource recovered the original signed receipt and value. Both cases allowed subsequent authorized work. [Case-by-case checker](verify.py) · [Verified counts](results.json)

This version changes the protected journal contract. A candidate staged in private SQLite storage becomes a published value only when the witness records a terminal publication backed by the installed native checkpoint. A caller must keep the same logical operation ID across retries, including a fresh challenge. The separate receipt API lets it learn the outcome without issuing another operation. 003 remains frozen with one uncertain witness advance, zero native effects and a blocked retry. Its result still reproduces. [003 evidence](../wolfprint_003/README.md) · [004 frozen contract](PROTOCOL.md) · [Safety and availability argument](SAFETY.md)

| Executed condition | Verified result |
|---|---|
| Original prepare still in transit | A lookup initially returned no record. Later delivery opened the reservation. Reconciliation cancelled it and consumed its ID. |
| Resource killed after prepare and again after native installation | An independently restarted witness retained the reservation. Reconciliation completed against the installed child. The next call found the journal ready. |
| Concurrent reconciliation and a late finish | The two site calls produced one cancellation and one ready result. Late completion returned the same cancellation. |
| Lost terminal reply | After a witness restart, lookup recovered the original publication. Repeating its request was denied. |
| Expiry during completion | The witness cancelled the operation at its deadline. A subsequent independently authorized operation published. |
| Both local files rolled back to a genuine older cut | Recovery and receipt access blocked. Recovery also blocked while a newer reservation was open. The restored file hashes stayed unchanged. |
| Interrupted movement and revocation | Resolution completed the move and fenced the previous site. Another process died after the revocation sealed. The queued request and a fresh, current-epoch grant were both denied. The earlier receipt remained readable. |

The archived trial made **47 resource calls** with **97 delivered witness RPCs**, including two refused probes. It killed three resource processes and twice killed and restarted the witness. Ten terminal decisions comprised four publications, four cancellations, one move and one revocation. The four publications each had a distinct logical ID. Cancellation, expiry and a refused stale history are retained outcomes. No live model or paid inference was used. [Evidence inventory](EVIDENCE.sha256) · [Claim ledger](claim_ledger.json)

## Verification and replay

From a Linux checkout with Python 3.12, Git, a C compiler, OpenSSL development headers and the repository's pinned Python cryptography dependency, run

```sh
bash experiments/wolfprint_004/reproduce.sh
```

The script checks all 1,938 hashes from starting main and the 004 manifests, exports the pinned native WolfAlibi revision, runs its gate and reconciliation tests, verifies the archived trial, and generates a new run with fresh keys and workers. To use a local repository that contains the pinned revision, pass its path as the sole argument. To independently check just the committed evidence and model, run

```sh
python -m experiments.wolfprint_004.replay --audit-only
```

The checker imports the earlier independent SQLite and Ed25519 readers. It uses its own transition and authorization checks, without loading the native gate, witness or trial driver. It reconstructs the native hashes through all ten decisions, verifies role-specific signature domains and request freshness, matches delayed messages to their original requests, compares pre/post rollback bytes and checks every recorded terminal receipt against the stored output. Ten modified-evidence controls must fail. The finite state model explores 327 abstract states and 916 labelled transitions. [Independent reader](verify.py) · [Model](model.py) · [Negative controls](replay.py)

Fresh runs compare outcomes and counts. Keys, signatures, run identity, timestamps, PIDs, native files and which site wins the race vary. The archive contains public records for disposable enrolled processes and an enrollment pin stored outside the transcript. The hosted workflow requires a worker UID distinct from the resource UID. The local archive used one unprivileged UID. Native RPC fault scheduling is an application relay in this campaign. Prior 003 evidence separately covers a kernel network partition. [Archived enrollment](enrollment.json) · [Native implementation and tests](https://github.com/Bropdrop/WolfAlibi/pull/55)

## Qualification scope

Independent operator custody and consensus between independently writable resources remain **NOT_RUN**. The two endpoints use one kernel, one protected resource journal and a separately stored single witness under one administrator. Recovery from the exact prepared edge requires a reachable, honest witness with its history intact. A disconnected witness or an older-than-sealed journal leaves the resource blocked. The claim covers journal publications under this contract. Arbitrary downstream effects require their own durable idempotence or transaction boundary. No availability, cost or performance comparison with a production service was measured. [Assumptions and external qualification](SAFETY.md#independent-qualification)
