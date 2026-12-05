# Run a two-generation VCE investigator

From the repository root, use Python 3.12 and the standard library. Learn the first meter from its eight observations, promote its checked output, learn a second executable meter, and independently check it.

```bash
D=experiments/distinction_013a
python -m vce learn "$D/evidence/panel3.json" > /tmp/vce-source.json
python -m vce learn "$D/evidence/panel4.json" --mode carry \
  --parent-panel "$D/evidence/panel3.json" --parent /tmp/vce-source.json > /tmp/vce-meter.json
python -m vce check "$D/evidence/panel4.json" /tmp/vce-meter.json \
  --parent-panel "$D/evidence/panel3.json" --parent /tmp/vce-source.json
python -m vce optimize "$D/example-device.json" /tmp/vce-meter.json --parent /tmp/vce-source.json
python -m vce replay
```

`learn` also accepts your own JSON observation panels. Set `width` to 1–4, `bits` to 1–3, and `observations` to distinct [input mask, nonnegative output integer] pairs within those widths. The base grammar uses XOR over AND monomials. Try `--terms 4` and `--terms 6` without a parent to reproduce the capacity comparison. The fuel cap is 50,000 candidates. An incomplete panel preserves any observed contradiction and reports insufficient observations. Fuel exhaustion and complete bounded exclusion have distinct statuses. A checked exclusion is a valid record with `installable=false`.

A model includes its panel hash, complete atom list, binding, output indices, witnessed contradiction and first-fit search counters. The checker uses algebraic normal form to independently reproduce the first match for each bit. The optimizer accepts only a complete certified four-input population meter bound to its service contract. Each device supplies four transitions on six states and four goal transformations in each of `cal` and `val`. The output includes the selected rules, complete bounded-solver certificate digest and service bill; the experiment separately reports full installation, verification and fleet costs. This local research tool reads public files. Its isolation and scientific scope are described in the [experiment](../experiments/distinction_013a/README.md).
