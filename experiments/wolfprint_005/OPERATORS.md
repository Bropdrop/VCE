# Independent operator qualification · NOT_RUN

No independently administered witness or destination has been enrolled for this milestone. The following packet can be executed by two external operators and a relying-party auditor. Use only the disposable inventory resource. It contains seven synthetic units and supports one redemption and one permanent fence in the campaign. The repository's archived enrollment, run IDs and keys belong to development.

## Before exchanging trial messages

1. The auditor assigns a fresh public run ID and publishes a timestamped commitment to the source revision, protocol, adverse schedule, destination, units, validity interval and authorized scope. Use Linux, Python 3.12 and the hashed cryptography dependency in `experiments/distinction_008c/requirements.txt`. Each service needs its own kernel, private disk and owner. The auditor records the public references establishing who can administer the machines, sign, rotate roots, redeploy software and restore backups.
2. Each operator on its own machine creates a fresh private enrollment as shown below. Authenticate its public key and the hash of its enrollment document to the auditor through a separately administered channel. The auditor pins both roots and the destination contract before any grant. The resource operator must have exclusive control of the inventory and its write path. The witness operator must retain its own non-rollback state independently. Check for shared organization administrators, hosting accounts, recovery credentials, signing services and automation able to substitute both roles or their pins. If an independence claim cannot be corroborated, record exactly which control is shared or unknown.
3. The auditor gives each party the independently confirmed peer key and its public enrollment. The parties arrange an authorized, bounded courier for the six named signed messages. Use separate local private directories. Exchange public documents by atomic rename after complete receipt. The two machines must not share a filesystem containing keys, the live databases, session memory or snapshots. Record actual placement and key custody separately from the protocol transcript. Keep observations and failures from every attempted run.

Run on each operator's machine, setting `ROLE` to `witness` or `destination`, and `RUN` to the auditor's fresh ID.

```sh
umask 077
python -m experiments.wolfprint_005.campaign enroll --role "$ROLE" --run "$RUN" --private private --mail public
```

The command refuses to initialize an existing private directory. Give only `public/$ROLE-enrollment.json` to the auditor and peer. After authenticating the peer's enrollment, place its document in `public/`. Use the peer key pinned through the separate channel as `PEER_PUBLIC`. Both operators then run

```sh
python -m experiments.wolfprint_005.campaign run --role "$ROLE" --run "$RUN" --private private --mail public --peer-key "$PEER_PUBLIC"
```

The destination sends `d1.json`, the witness returns `w1.json`, then the pairs exchange `d2.json`, `w2.json`, `d3.json` and `w3.json` in that order. A background courier should transfer each file promptly. Grants have a 180-second lifetime and each receive has a 190-second wait. Record expiration, lost sessions or unavailable evidence as outcomes. Each role sends only its final `public/<role>-audit.json` to the auditor through its own authenticated channel. These reports carry public SQLite exports for this synthetic resource. Never send the private directory.

## Auditor decision

Create `pins.json` from the precommitted roots. Its three string fields are `run`, `witness` and `destination`. Put the two final audit files in `evidence/`. Then run

```sh
python -m experiments.wolfprint_005.verify evidence --pins pins.json --require-distinct-kernels
```

Check the two enrollments against their independent endorsements. Review the source and verify the signed grants, receipts, per-party public exports, destination balance, refusal of the ambiguous restart and time of effective revocation. Retain the receipt from each role, timestamped trial record, independent placement evidence, admission/backup policy, custody review and any failed cases. Audit historical receipt lookup separately from new redemption. Check authority before any promotion to deployment.

The software reports a technical replay verdict. Its output always leaves independent custody at `NOT_RUN`. A separate auditor-issued qualification must identify its trust assumptions and attach public evidence of independent administration and actual execution. Signatures or distinct kernel IDs alone cannot decide who could replace the roots. If either party, its backup administrator or the courier can change both trusted installations, report the limitation. A full compromise of an enrolled authority, consensus among independently writable replicas and delivery to other external systems require separate contracts and trials.
