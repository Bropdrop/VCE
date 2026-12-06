# WolfPrint 001 · Persistent identity across agent evolution

**Three synthetic instances produced nine authorized effects across two qualified VCE builds.** Alpha and Beta began with exactly the same executable and both published `B` on their first request. Their receipts identified different holders and different owner grants. Alpha then restarted, rotated its key, switched to model B and moved to the west logical site. Gamma inherited that specific state of Alpha and received its own identity. An independent verifier reconstructed the lineage, all nine published bytes, 14 denials and WolfAlibi’s signed terminal database state. [Verified trail](HISTORY.md) · [Claim ledger](claim_ledger.json)

## Follow one instance

From the VCE root on Linux with CPython 3.12 and the pinned signature dependency installed:

```bash
d=experiments/wolfprint_001/evidence
python -m experiments.wolfprint_001.verify --trust "$d/trust.json" \
  --checkpoint "$d/checkpoint.json" --bundle "$d/bundle.json" --agent alpha
```

Omit `--agent alpha` for the whole population. Add `--json` for the full instance URI, parent reference, build fingerprint, current key, credential validity, location, scope, approving key, signed request digest and receipt digest at each event. The reader verifies the entire history before displaying a selection. The trust roots and terminal checkpoint must be supplied by the relying party. For this published archive they are pinned by the repository manifest. For a new session, obtain and retain those two files through a trusted channel separate from delivery of the event bundle. [Public trust document](evidence/trust.json) · [Witness checkpoint](evidence/checkpoint.json) · [Portable event bundle](evidence/bundle.json)

## What the three identifiers mean

| Layer | What the checker can establish | Example |
|---|---|---|
| Instance | The registrar enrolled one URI in this trust domain. Each operation proves possession of the then-current holder credential. | Alpha kept its URI through a restart and a dual-signed rotation. Beta’s independently registered key could not authorize Alpha’s request. |
| Evolution | A build publisher signed the executable, model, configuration and qualification digests. A hash of the complete credential event links each successor to its predecessor. | A and B have different qualified images. Gamma’s descent includes Alpha’s exact current state hash, parent consent, registrar approval and Gamma’s own proof of possession. |
| Behavior | The trace counts mediated publications, their scopes and outcomes. A fixed rule flags three consecutive publications by one instance, ignoring lifecycle events. | Alpha and Gamma each triggered the rule once. Flagged publications still required all ordinary approvals. The flag supplies no evidence of malice, cloning or identity. |

Every protected request binds one operation ID, instance state, build, site, one allowed action, public fixture and validity interval. Both the owner and holder sign it. WolfAlibi’s native admission routine rechecks the resource measurement and effective revocation under its signed SQLite transaction. The resource runs the qualified image on behalf of the holder and commits its byte with a signed receipt. Authorization for a future effect always uses current state. Beta’s old receipt still verified after revocation; both a pending pre-revocation request and a new one were refused. A fresh registration requires a distinct key, and a rotation cannot reuse a past key. [Gate and transitions](gate.py) · [Independent verifier](verify.py)

The effect in this trial is publication **inside the resource journal**. The two builds come from 014K’s model A and B contracts. At horizon 8 and price 75, A produces buy (`B`) and B produces harvest (`H`). The local build publisher issues new attestations over those archived artifacts. The registered actor proves possession in a separate worker process. The broker executes the program, so the receipt attributes authorization and service on behalf of that actor. [Original VCE qualification](../distinction_014k/README.md) · [Pinned WolfAlibi admission code](https://github.com/Bropdrop/WolfAlibi/blob/5b0319e141dfc83b32a232399578096165b302af/wolfalibi/education_target.py) · [Upstream signed journal](https://github.com/Bropdrop/WolfAlibi/blob/5b0319e141dfc83b32a232399578096165b302af/wolfalibi/history_authority.py)

## Results and exclusions

| Observed in one fresh-key trial | Count |
|---|---:|
| Registered instances / holder keys / qualified builds | 3 / 4 / 2 |
| Signed lifecycle entries / protected receipts | 8 / 9 |
| Alpha / Beta / Gamma publications | 5 / 1 / 3 |
| Wrong-key, missing approval, stale authority, lineage, scope and replay requests denied with unchanged journal | 14 / 14 |
| Offline evidence controls rejected | 7 / 7 |

The verifier recomputes the expected protected output independently, checks signatures against role-specific keys, replays all credential states, re-evaluates each denied request at its recorded position, and reconstructs the actual WolfAlibi checkpoint over the resource schema, decision rows and revocations. A correctly signed historical receipt presented twice fails the sequence check. The six other evidence controls cover a changed output, deleted interior record, truncated tail, substituted grant, bad native head signature and untrusted root. Full replay repeats the observations under fresh keys. [Request-level reasons and controls](claim_ledger.json) · [Frozen protocol](PROTOCOL.md)

## Assurance boundary

The guarantee concerns a registered credential and an effect committed by this local resource. Two processes with the same valid private key can produce identical valid signatures on the same message. A verifier given those public inputs has no test that can distinguish the processes. In the restart fixture the harness observed a process exit, a fresh process and continuity of the key. The portable transcript proves the registrar-approved transition and holder signature. Hardware identity, key non-exportability, unique physical process continuity and physical migration require separate evidence.

All roles share one operator and trusted OS. The resource head and journal use separate local databases, and the final witness has a separate key. Detecting a coordinated rollback or replacement of the entire trust package requires a separately retained head and roots. Expiration uses the next event index in the serialized journal; it does not implement wall-clock expiry. Ordinary records contain synthetic URIs, logical sites, operation identifiers, public build references, signatures and one-byte synthetic outputs. Persistent URIs allow correlation within the governed domain. No prompts, network addresses, customer payloads or private keys are published.

The URI layout follows SPIFFE’s trust-domain/path convention. Native SVID issuance, SPIRE attestation, OpenTelemetry export and a live WolfTrap integration remain untested. An observability exporter could carry these references, subject to telemetry access and retention policy. Independent administrative custody and independent-family CEI remain **NOT_RUN**. [SPIFFE ID specification](https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE-ID.md) · [SPIRE concepts](https://spiffe.io/docs/latest/spire-about/) · [OpenTelemetry GenAI agent conventions](https://opentelemetry.io/docs/specs/semconv/gen-ai/gen-ai-agent-spans/)

## Reproduce

From the repository root:

```bash
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
bash experiments/wolfprint_001/reproduce.sh
```

With the pinned dependency and WolfAlibi objects already available, pass the local checkout for an offline replay:

```bash
bash experiments/wolfprint_001/reproduce.sh /path/to/WolfAlibi
```

The script exports the pinned upstream commit into a temporary directory and checks its Python source digests. The verifier can audit the archive without a WolfAlibi checkout using `python -m experiments.wolfprint_001.replay --audit-only`. The archived event bundle occupies 35,602 bytes, plus 937 bytes for trust roots and the terminal checkpoint. A new run changes keys, identifiers, signatures and digests. Replay compares independently verified outcomes and counts across runs. Machine timings and peak RSS are separate observations. No experimental model calls, paid inference or performance comparison took place. [Work and size measurements](runtime.json) · [Source preservation](preservation.json)
