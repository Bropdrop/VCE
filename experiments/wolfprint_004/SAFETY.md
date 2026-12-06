# What can safely be recovered?

A request timeout gives the same observation to the caller whether the witness received the message or its reply was lost. Retrying a protected effect cannot distinguish those histories. In 003 the external cut could already have advanced while the native transaction rolled back. An authentic old pair of native files could also arise from a later restore. Its contents alone carry no evidence about which history occurred. 004 requires a fresh enrollment and two durable kinds of witness evidence. Old 003 records lack this information.

## Effect and authority

A publication is one durable terminal journal decision for a stable logical operation ID. The register is a single serial history of proposals, each signed by the resource and bound to its parent, the preceding receipt, the policy and the projected native child. The terminal signed receipt binds that proposal, its operation ID and its actual outcome. A private candidate includes the value even if the publication is later cancelled. Clients must consume only the certified publication interface. Reading a previously published value returns the original receipt. Accounting for each such read as delivery to an external non-idempotent system would require another protocol at that system.

The abstract state is a sealed witness cut S, optionally one open successor P, and an authenticated local native cut L. The witness serializes mutations using one durable SQLite transaction. Native writers share a private inode-bound OS lock and two attached SQLite files. All participants use one pinned policy and enrollment. The gate authenticates holder, measured process, scoped grant, site, epoch and lifetime. One stable operation ID spans all fresh challenges and changed requests for the same logical operation. The application must preserve this ID across client restarts. Distinct operations may intentionally publish equal values.

The linearization point for any publication, move or revocation is the first terminal witness transaction for its proposal. Authorization also requires the exact installed native child checkpoint. Admission of a private candidate alone grants no external effect. A prepared move or revoke fences all new admissions until it settles. A signed revocation in transit or blocked by an earlier operation has not taken effect. A request still in flight can complete only its own slot. A committed revocation is absorbing. A historical lookup after revocation issues no new publication.

## Reconciliation rule

| Fresh witness statement | Authenticated local cut | Permitted action |
|---|---|---|
| Sealed S, no open edge | S | Report ready. Retrieve an existing receipt by operation ID. |
| Open S → P | S | Authenticate and install the exact stored candidate, checking the resulting native hash against P. Then resolve. |
| Open S → P | P | Check the event and signed native checkpoint. Resolve the same proposal. |
| Sealed or open | Any other cut | Block. Preserve the evidence for operator recovery. |
| No fresh authenticated statement | Any | Block. |

A resolver cancels an undecided publication permanently. Ordinary finish may publish only inside the authorization interval rechecked at the witness. Both methods complete an authenticated administrative change. A terminal result already present is returned unchanged. Seeing an empty slot or a missing operation at one instant cannot exclude an earlier message still in flight.

## Safety argument

Start with the enrolled empty journal. Induct on successful witness transactions. A reservation requires the exact latest sealed hash and receipt, the next sequence number and an unspent ID. A second reservation must be byte-equivalent to the first. A terminal transition must bind that proposal and carry the resource signature on its installed native checkpoint. The witness appends a unique sequence and operation ID and removes its reservation in the same transaction. It never overwrites a terminal decision. A request for an earlier terminal slot can only retrieve its matching receipt. By induction two terminal publications for the same operation cannot exist, including when finish and resolve arrive in either order.

Exclusive native admission checks the fresh witness state and refuses an open edge. Reconciliation reconstructs at most its single authenticated private successor. It has no operation that advances through a *sealed* edge to make an old journal look current. A delayed finish bearing an installation proof issued before local storage failed can still settle its original reservation at the witness. This leaves the recovered gate fenced if its installed cut no longer matches. The protected read checks the native history and matching receipt before returning the value.

Administration uses the same serialized history as publication. On a prepared revocation, an already admitted predecessor could have published earlier. No subsequent proposal can enter while that revocation remains open. Its terminal result requires its installed revoked child. At the resulting cut, the gate refuses all fresh admissions, including an otherwise valid grant at the current epoch. Retrieval of an old receipt does not change this reasoning.

## Conditional availability and finite check

Assume the actors and clocks are honest, native and witness transactions durable, the witness retains a single non-rollback history, the lock and files stay private and durable native reads use the same resource. Assume eventual communication, terminating retries of reconciliation, and a period without new faults or competing writers. From either endpoint of a single open edge, one status exchange, at most one native installation and one terminal exchange suffice. If a prior terminal reply was lost and the native cut matches, status and a receipt lookup recover the original outcome. A client that needs to publish after cancellation may create a separately authorized new operation. A stale local cut behind a sealed edge requires evidence or restoration outside the automatic protocol. Availability during a continuing partition is outside this guarantee.

The finite checker varies two publication IDs, one revocation, rollback to every earlier authentic local prefix, the order of separately issued finish/resolve messages and expiry at finish. Multiple issues of the same signed terminal request have the same state effect. Terminal replays, failed admissions and outages are observational stutters for the abstract stores. A network partition can delay a pending message indefinitely. The check enumerated 327 states and 916 distinct labelled transitions. When further faults cease and a resolver can complete, 178 states permit immediate or bounded recovery and 149 have a local prefix behind the sealed cut. Those are counts of abstract states, without a probability model. The abstraction omits site changes, cryptography, file contents and transport implementation. The native trial exercises these separately. The argument is written and the finite check is executable.

## Independent qualification

The development fixture controls all provisioning and pins. The operator can replace every trust root. Distinct services, keys, worker UIDs and CI replays cannot establish independent custody. A two-operator trial needs independently authenticated attestor and witness roots, independent control of provisioning and backup, separate release of evidence to an auditor, and an explicitly pinned 004 enrollment. Repeat the lost-reply, competing-resolution, rollback and revocation trials against that same enrollment. Record who can change both roots. Qualification remains **NOT_RUN**. [External custody procedure](../wolfprint_003/CUSTODY.md)

Both endpoints mediate one logical resource on one Linux kernel. The proof assumes an honest witness, exclusive gate, intact resource key, honest attestors and a reliable storage/clock contract. Compromise of a legitimately enrolled process can still produce policy-permitted harmful behavior. Compromise of an attestor can produce a false assertion under a genuine key. Independent writable resources, Byzantine consensus, operator compromise, correlated rollback of every trust anchor and exactly-once external network effects need separate evidence.
