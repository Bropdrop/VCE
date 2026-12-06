# WolfPrint 003 · Two live sites and one witnessed WolfAlibi resource

The connected destination took over while the source remained live and its witness path was cut. A delayed request signed by the previously enrolled source failed when its path returned. A publication made while a signed revocation was still undelivered succeeded. Once revocation committed at the gate, both a previously prepared request and a fresh one failed. The protected effect was a row in WolfAlibi's signed resource journal. [Frozen protocol](PROTOCOL.md) · [Native WolfAlibi profile](https://github.com/Bropdrop/WolfAlibi/blob/b0a57b95ab041ae891f6b9be3d2c1aeb2dfb6142/wolfalibi/wolfprint_gate.py) · [Verified counts](results.json)

| Question | Evidence |
|---|---|
| Can different administrators establish the result? | **NOT_RUN.** The application uses separate attestor and witness keys, independent processes, a witness database and fresh signed exchanges. The local run used no GitHub control plane. All of its enrollment and custody belonged to one operator. [External qualification packet](CUSTODY.md) |
| Can the sites overlap? | Both site endpoints answered during the source cut. The source lost publication availability. Its signed old-epoch packet failed after healing. Competing submissions reached the same serialized resource. A separate controlled race held a durable witness reply while revocation arrived at the other endpoint. Neither operation had returned. The acknowledged publication preceded effective revocation. |
| Did the native gate enforce the checks? | The upstream profile calls WolfAlibi's protected admission routine inside its signed two-file transaction. It verifies an exact kernel peer, scoped owner grant, holder proof and resource-issued challenge, then binds the actual staged native state hash to a durable witness advance. The education and finance profiles keep their previous contracts. [Upstream research PR](https://github.com/Bropdrop/WolfAlibi/pull/54) |

## Observed boundary

Six publications and two administrative transitions committed in the main scenario. Eight requests were denied, four continuity checks or requests were blocked, two site pings returned and two current recoveries passed. The sibling had a valid holder signature and the same grant as the enrolled worker. The gate denied it on peer identity. An enrolled worker also requested the out-of-scope value X and was refused. Its in-scope H, labeled undesirable by the evaluator, was accepted. This supplies a concrete boundary on behavioral claims about an authenticated identity. [Main trial](evidence/primary/trial.json)

The independently signed witness history during the overlap contained a new cut while a separate database reader could still see only the previous six events. The publication raced with revocation at the actual native transaction. The owner had also committed to the exact pending packet in each signed fence order. A compromised network observer cannot upgrade an old packet to the new epoch from these public records. The trust model assumes the resource key, issuer, launcher, witness storage and kernel remain trustworthy.

The second scenario dropped the reply after the witness durably advanced. There were **zero committed native events** and one witness advance. Both sites blocked recovery and a retry was blocked. A matching older pair of local files in the main scenario also failed against the current witness. Automatic reconciliation of an uncertain advance remains unimplemented. [Lost-reply trial](evidence/uncertain/trial.json)

## Kernel partition with the listeners still running

A separate native trial put the two site-to-witness TCP paths in a fresh Linux network namespace with only loopback. Both TCP listeners kept the same socket inodes across installation and removal of a source-port filter. The filter counted one rejected 60-byte packet during the blocked source publication. Over the unaffected path the destination recovered, completed the handoff and published. After healing, the source could again verify the current head and its retired credential was refused. Two publications and one handoff committed. The kernel supplement brings the total to three fresh laboratory enrollments. It exercises transport isolation on one kernel. [Kernel protocol](KERNEL_PROTOCOL.md) · [Observed rule and counters](kernel_evidence/network.json) · [Supplement results](kernel_results.json)

## Why fencing holds under this contract

One protected resource owns the only publication effect. Every effective owner change and publication takes a native SQLite write transaction. The transaction authenticates its local head, obtains a nonce-bound response for that head and checks the active epoch. A successful mutation additionally requires the witness to durably compare the previous sequence and hash and advance to the **actual staged native hash**. The resource checks the authenticated response before committing. A blocked witness read cannot authorize a publication. Conflicting writers cannot both use the same previous witness cut. The native transaction serializes a pending publication with an arriving revocation. A later transaction sees the revoked state or fails continuity. The witness advance and the native commit are separate durability points, as the lost-reply test demonstrates.

An isolated resource seeing the same local history cannot distinguish a revocation still in transit from a world in which the owner sent no notice. Immediate sender-time revocation plus uninterrupted disconnected publication would require contrary answers to the same observed input. The guarantee here starts at the committed native revocation. Sites share one logical protected resource. Independently writable replicas during a network partition, consensus failover and instant remote revocation are outside this contract.

## Reproduction and scope

From VCE on Linux with a non-root operator, Python 3.12, a C compiler, OpenSSL headers, iproute2, iptables and permission to create a private user/network namespace:

```bash
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
bash experiments/wolfprint_003/reproduce.sh
```

Pass a WolfAlibi checkout containing the pinned revision as an argument for an offline fresh-key replay. To audit the archive alone run `python -m experiments.wolfprint_003.replay --audit-only`. The independent checker recomputes grant and peer proofs, case coverage, race order, witness compare-and-swap histories, native SQLite rows, used operations and upstream checkpoint signatures. Six altered-evidence controls must fail. The trust digests in enrollment.json are pinned by the repository for the archived run. An outside trial must deliver its enrollment pins independently. [Verifier](verify.py) · [Evidence manifest](EVIDENCE.sha256)

The simultaneous endpoints, two attestors and standalone witness communicate on one Linux host over local pipes, Unix sockets and cuttable TCP loopback paths. The archive records the actual same-UID local development run. CI repeats it using a separate unprivileged worker UID. The first trial cuts forwarding listeners. The supplement keeps them live and rejects TCP packets in the kernel. WolfPrint 002 separately established a staged handoff across different VM kernels. Neither result establishes simultaneous physical-host partition tolerance or independent organizational custody. No inference calls, behavioral safety guarantee or cost advantage is claimed.
