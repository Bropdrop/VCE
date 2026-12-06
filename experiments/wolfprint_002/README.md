# WolfPrint 002 · When two processes possess the same credential

Two live processes ran the same executable, under the same worker UID, with the same Ed25519 private key and the same scoped grant. Both signed fresh requests correctly. On both the source and destination machines, only the launcher-enrolled process could publish. The enrolled process authorized a staged handoff. The destination recovered the same instance under a fresh key after checking a checkpoint issued on a third machine. [Hosted experiment](https://github.com/Bropdrop/VCE/actions/runs/47665162356) · [Public decisions and recovery](evidence/) · [Frozen protocol](PROTOCOL.md)

| Question | Observation |
|---|---|
| What distinguished the two valid signatures? | The resource checked a separately signed measurement of the live socket peer. The worker PID had to match the one enrolled by the launcher. The image, UID, host, holder key, public grant, requested action and head were otherwise matched in each comparison. |
| What happened with a coordinated rollback? | At source sequence 1, both the journal and its local head were internally consistent. The destination received these genuine earlier files together. The external checkpoint required sequence 2 with the signed handoff. The resource refused recovery before any mutation. |
| Could delivery supply an old checkpoint too? | The witness signed both historical cuts. Substituting its authentic earlier signature failed the separately delivered current digest. Withholding the checkpoint also blocked recovery. |
| What migrated? | The registered fixture instance, approved handoff and protected application history. The source committed `published:B` and `sealed:destination`. A fresh destination worker received an epoch-2 grant, activated the handoff and committed `published:H`. The destination rejected the genuine epoch-1 grant. |
| What physically ran? | GitHub allocated four Ubuntu runner VMs to four ordered jobs. Three distinct salted Linux boot IDs were observed at source, witness and destination. The fourth runner verified the resulting public archive. Physical server placement is unknown. [Provider record](provider.json) |

## Where the authorization happens

The credential issuer and resource run under the ordinary service UID. A trusted launcher runs the two compiled workers without supplementary groups under a separate unprivileged UID. Both receive the disposable key through a private pipe and an empty environment. The launcher obtains peer credentials from the Linux kernel with `SO_PEERCRED`, reads the digest of the live executable from procfs and checks that its direct child is still alive. It signs the observation, holder proof and digest of the resource challenge with a separate key. A second process under the worker UID received `EACCES` on all eight read/write probes across the two hosts. The development-mode replay exposes the weaker same-UID permissions explicitly. [Launcher](attest.py) · [Workload](worker.c) · [Isolation protocol](ISOLATION.md)

Inside a SQLite write transaction the resource checks the expected journal tip, one-use challenge, attestor and holder signatures, live enrollment, instance, host, epoch, audience, grant scope and clock. A grant is valid on the half-open wall-clock interval from issuance through the next 60 seconds. The expiry control supplies an authentic grant whose interval has already elapsed. The positive control uses a currently valid grant. Successful publications and the updated head commit to two attached databases in the same transaction. The receipt describes a fixture effect in the journal. WolfPrint 001 separately tested admission through the pinned WolfAlibi resource. [Resource checks](resource.py) · [WolfPrint 001](../wolfprint_001/README.md)

The witness first verifies the source's public enrollment pin, signed decisions, SQLite contents and terminal fence. It signs both cuts and sends its public key and current checkpoint digest to the destination through GitHub job outputs. The staged databases travel by immutable artifact ID through a separate delivery path. Both paths depend on GitHub. Each destination admits the handoff under the exclusive destination role for that run. The resource checks the recovered tip again at publication. [Workflow](../../.github/workflows/wolfprint-002.yml) · [Independent verifier](verify.py)

## What passed and what remains outside the test

Twelve resource decisions produced four commits and eight denials. The eight covered a sibling with a shared key at each host, replay, wrong scope, wrong audience, expired authority, publication after sealing and the retired source epoch. Three recovery attempts were denied with unchanged file bytes. Four evidence mutations were independently rejected. The accepted history contains exactly two published fixture values. The checker independently validates both siblings' signatures and matches each denial against the journal. [Claims and costs](claim_ledger.json) · [Audited counts](evidence/verified.json)

The distinguishing evidence comes from the kernel and trusted launcher. Someone who controls the enrolled process or attestor is outside the experiment. The main executable is measured at admission; dependencies, the kernel and runner provisioning remain trusted. The attestation is software-based. A valid signature alone remains compatible with either holder. An external checkpoint establishes freshness only up to its pinned cut. At recovery the trust calculation needs a current pin from a channel outside the rollback set. If every copy of the anchor can be restored along with the databases, the older world and a genuine earlier execution present the same evidence.

This was a single-writer, stop-and-resume migration with separate VM kernels, a trusted clock and a GitHub-mediated handoff. Continuous distributed fencing during a network partition, live process-memory migration, resistance to a compromised administrator, hardware identity, independently administered custody and CEI family transfer remain untested. All actors used synthetic identities and disposable credentials. The recorded costs cover work counts, public artifact bytes and hosted job times. No inference calls or performance comparison took place.

## Reproduce

On Linux with Python 3.12, a C compiler, OpenSSL headers and libcrypto, run from the repository root:

```bash
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
bash experiments/wolfprint_002/reproduce.sh
```

This checks the prior 1,874 tracked files, source and evidence hashes, verifies the hosted archive and runs the credential-sharing and rollback tests with fresh local keys. For a new multi-VM run use the repository's `Verify WOLFPRINT-002` workflow. Local replay reports one boot. For an independent online comparison, the following reads the provider's records and compares the downloadable ZIP and every member against the committed evidence. GitHub keeps the downloadable artifact for 30 days. The repository retains the bytes needed for offline replay.

```bash
python -m experiments.wolfprint_002.provenance --online
id=$(python -c 'import json; print(json.load(open("experiments/wolfprint_002/provider.json"))["artifact"]["id"])')
gh api "repos/Bropdrop/VCE/actions/artifacts/$id/zip" > /tmp/wolfprint-002-audit.zip
python -m experiments.wolfprint_002.provenance --zip /tmp/wolfprint-002-audit.zip
```

The initial workflow definition failed YAML parsing before a job started. The corrected shared-UID development workflow passed. The archived trial used the subsequently frozen, stricter hosted UID boundary. [Parse failure](https://github.com/Bropdrop/VCE/actions/runs/47664806871) · [Development run](https://github.com/Bropdrop/VCE/actions/runs/47664932740)
