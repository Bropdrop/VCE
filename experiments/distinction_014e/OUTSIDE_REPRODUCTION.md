# Independent reproduction request

Can another operator rebuild the exact 40-byte program inside the controller, recover the same protected decisions, and reproduce the economic loss against history? Successes, discrepancies and blocked attempts are equally useful. This packet can be run by one person on a clean Linux machine with Git and CPython 3.12, without accounts, credentials, model calls or third-party Python packages.

## From a fresh checkout

```bash
git clone https://github.com/Bropdrop/VCE.git vce-outside
cd vce-outside
revision=$(git log -1 --diff-filter=A --format=%H -- experiments/distinction_014e/SOURCE.sha256)
git switch --detach "$revision"
git rev-parse HEAD
python3.12 -m vce.flagship
python3.12 -m experiments.distinction_014e.replay --receipt /tmp/vce-014e-receipt.json
git status --porcelain
cat /tmp/vce-014e-receipt.json
```

The revision selector pins the commit that introduced the scientific manifest. The flagship is a separate, short demonstration of program promotion and bounded exclusion. The 014E command verifies the preservation inventory, rebuilds the qualified archives and runs the matched benchmark. The final status should be empty; the receipt is intentionally outside the checkout. No network is needed after cloning. Public development data are supplied. Source-line tariffs assume CPython 3.12. Wall time and memory can vary.

## Try to falsify the deployment claim

```bash
study=experiments/distinction_014e
sha256sum "$study/evidence/embedded.pyz"
python3.12 -m zipfile -l "$study/evidence/embedded.pyz"
python3.12 -I -S "$study/evidence/embedded.pyz" 16 90 --first
```

The digest should be `4704aa90efc611766b4067db34c0b848e7e80ba42ccc4d34f0d335aaa4e31019`, and the action should be `harvest`. Inspect the member list for a planner, decision bridge, separate guard runtime or external program. None should be shipped. For a separate arithmetic check, inspect the five independently reconstructed bills in `evidence/assessment.json`. Subtracting history's total from embedded's should give **371,900** ticks. Subtracting history's recurring bill alone should give **97,708**. If the archived fleet is repeated, that recurring disadvantage remains even when preparation has already been paid.

## Return the evidence

Use the public reproduction form to report the exact revision, Python version, operating system, command and your relationship to the implementation. Paste your receipt or first failing check. You can also retain the receipt privately. A receipt documents a run. Independent authorship and custody require separate evidence. The maintainer's CI and clean-clone replay do not supply an outside operator. [Report a reproduction or discrepancy](https://github.com/Bropdrop/VCE/issues/new?template=outside-reproduction.yml)
