# Verified Concept Evolution (VCE)

**Can a learner turn something it discovers into an instruction for its next search?** Run the project's flagship demonstration from the repository root with Python 3.12. It learns both programs again and checks the result before printing it.

```bash
python -m vce.flagship
```

## Watch a concept become an instruction

**Learn.** The investigator sees eight observations from three switches. Inputs `000` and `011` have the same parity but counts of 0 and 2. Searching for the high bit of the count, it learns a test for “at least two switches are on.” Here adjacent letters mean AND.

```text
H(a,b,c) = ab XOR ac XOR bc
```

**Promote.** The checker verifies the definition on all eight inputs. The next search can call `H` on three wires of its choice. Both investigators keep the verified source program and receive the same 16 observations of four switches. Each output expression has four available terms.

| Investigator | What happened on the middle bit of the new count |
|---|---|
| **Carry** can call the discovery | Found `ab XOR ac XOR ad XOR H(b,c,d)`. The complete counter passed after 3,967 candidate expressions. |
| **Reset** keeps the discovery but cannot call it | Recovered the other two bits. The independent checker excluded all 2,517 allowed expressions for the middle bit. |

**Why the exclusion matters.** Expanding the middle bit gives six distinct pair products. The Boolean polynomial in the original language is unique, so no four of its allowed terms can do the job. One learned call expresses three of those products together. Allowing six terms in the original language also works.

**What it cost.** The learned meter matched the fixed optimizer on 18/18 development devices and all 144 reserved requests. It saved 155,444 tariff ticks against the fixed optimizer and cost 389,091 more than hand-written batching. The economic test failed. [013A proof and evidence](../experiments/distinction_013a/README.md) · [Train and deploy it yourself](../vce/README.md)

**When should it promote?** In the follow-on test, the investigator could purchase one of three discoveries or abstain. It declined all 24 purchases. Every choice was locally correct, but learning to choose cost 624,094 ticks more than always abstaining. An audit of every four-input Boolean function explains why these particular promotions could never earn their cost. [013B experiment](../experiments/distinction_013b/README.md) · [Economic proof](../experiments/distinction_013b/THEOREM.md)

**What if purchases really can pay?** In 013C, one byte instruction replaced two nibble lookups. Across 36 contracts the investigator bought six of eight profitable upgrades and refused all 28 losses. It saved 996,164 ticks against never buying, but a source-free optimizer was cheaper by 467,110. [Two-sided experiment and complete comparison](../experiments/distinction_013c/README.md)

**Does keeping a discovery pay?** With equal purchases and host slots, retaining byte instructions avoided 17 verified rebuilds across four changing fleets and saved 174,396 ticks. Directly constructing and retaining the same instructions was cheaper by 128,953 ticks. [013D reuse experiment](../experiments/distinction_013d/README.md)

**Can a concept reduce observations on a new task?** Across 64 unseen readouts, a certified source partition reduced each transfer to eight labels on a 256-input domain. Direct construction from the same history matched that reduction. Its retained packed representation had the lowest complete cost. [014A transfer experiment](../experiments/distinction_014a/README.md)

**Does compiling the learned concept pay?** On 64 fresh readouts, compiling the symbolic program saved 333,136 ticks over interpreting it. Direct construction from the same history produced identical packed code for 339,310 fewer ticks. Learning the partition from early target tables was cheapest in one of four fleets. [014B matched comparison](../experiments/distinction_014b/README.md)

**When should the system buy knowledge?** A planner could buy source panels, harvest completed work or defer. It beat both fixed strategies across 36 fleets, while the simpler direct decision-maker was 6,935 ticks cheaper overall. Changing a fourth observation changed whether the planner bought evidence for the fifth job. [014C prospective trial](../experiments/distinction_014c/README.md)

**When is thinking harder worth the call?** Run `python -m vce.deliberation decide --horizon 16 --price 90`. A generated 40-byte program decided when to load a deeper planner. It made seven calls on 54 fleets; a compiled alternative matched every deep-planner release with zero runtime calls. Both cost more than the simple controls. [Run the feature](../experiments/distinction_014d/README.md)

**Can the small program run inside the existing controller?** The embedded version matched all 522 deep-planner releases without shipping the planner or a separate decision runtime. It saved 1,282,862 ticks over the separate runtime. The published-history shortcut still cost 371,900 fewer ticks. [Run the standalone controller](../experiments/distinction_014e/README.md) · [Reproduce the result independently](../experiments/distinction_014e/OUTSIDE_REPRODUCTION.md)

**Can a paid calculation teach the next fleet a shortcut?** Run `python -m experiments.distinction_014f.demo`. Eight verified intervals replaced 118 forecasts, including 25 at previously unseen host prices. Keeping the rules saved 49,527 ticks against resetting them. The cheapest direct controller still saved 1,715,105 ticks over carry. [014F receipts and verification](../experiments/distinction_014f/README.md) · [Outside reproduction requested for 014E](https://github.com/Bropdrop/VCE/issues/59)

**Can the compiler leave after issuing a rule?** A disposable worker produced verified five-byte instructions and exited before service resumed. Seven launches served the fresh workload alongside 112 rule hits. Direct forecasting still saved 2,082,711 ticks after all charges. [Try the controller and inspect its lifetimes](../experiments/distinction_014g/README.md)

**Can the router and worker loader leave too?** VCE compiled a fixed deep forecast into the controller's ordinary purchase decision. It kept the planner's actions and beat unchanged direct forecasting by 28,551 and 23,210 ticks on two workloads of 144 fleets each. Compiling the shallow forecast with the same tool was cheaper overall on both. [Runnable images, matched controls and full costs](../experiments/distinction_014h/README.md)

**Can VCE decide when to replace its own compiled reasoning?** A chooser updating from completed invoices saved 288,026 ticks against its frozen-history control. Always compiling deep saved another 37,576. The issuer rejected stale authorizations, and actual deployments confirmed the earlier two- and three-cohort crossovers. [Version-aware compilation and replay](../experiments/distinction_014i/README.md)

**What does an extra behavioral check buy?** On 128 matched deployments, a probe caught 13 wrong actions and withheld 23 useful ones. An exact output check caught all 25 wrong actions at lower cost. Every policy kept the signed gate active through publication. [Full trial and prices](../experiments/distinction_014j/README.md)

**Can the verifier replace the controller?** VCE retired the old program on two fresh leases and used it as a fallback on two others. It delivered all 104 authorized answers. Building the readout directly did the same work for 13,291,466 fewer ticks. [014K deployment and full-cost comparison](../experiments/distinction_014k/README.md)

**Whose action was it after an update?** WolfPrint followed three registered synthetic instances through restart, key rotation, code revision, migration and descent. The checker verified nine protected publications and 14 refusals through a pinned WolfAlibi resource profile. [Follow the verified trail](../experiments/wolfprint_001/HISTORY.md) · [Reproduce the trial](../experiments/wolfprint_001/README.md)

VCE is a research prototype for proof-carrying concept discovery and bounded self-improvement. Researchers supplied this search language and promotion mechanism. Independent-family CEI evaluation remains open. [Research guide](../RESEARCH.md) · [Reviewer guide](../REVIEWER_GUIDE.md)

## Earlier flagship · Program identities that improve search

In **DISTINCTION-012A**, an investigator discovered that two action programs had identical effects on *every* starting state of one six-state apparatus:

```text
132  ==  03      (equivalent state transformations)
```

Because `03` is shorter, it could exclude candidates containing `132` while preserving the first shortest solution for each reachable transformation. Across four development devices, **25 learned identities eliminated 8,296 candidate executions** on 144 later requests. Every shortest solution and bounded exclusion matched an independent exhaustive checker. The learned cold-search implementation saved **52,090 fully charged experimental ticks** against the original cold-search baseline; a shared semantic catalogue was cheaper still.

Changing the proposal generator itself gave a different result. In **012C**, six of twelve lineages found a second improvement. Resetting just the generator found the same improvement in all six. [Paired intervention and costs](../experiments/distinction_012c/README.md)

[Read the experiment, proof, matched controls and costs](../experiments/distinction_012a/README.md) · [Inspect the substitution theorem](../experiments/distinction_012a/THEOREM.md)

## Selected verified findings

| Question | Bounded finding | Evidence |
| --- | --- | --- |
| Can a learner prove it needs a better computational resource? | **010D:** 12/12 fresh tasks needing upgrades received observed exclusions and repairs; 16/16 final functions passed complete 16-input checking. | [Proof and full audit](../experiments/distinction_010d/README.md) |
| Can it refuse concept transfer when meaning is uncertain? | **011C:** 590 correct releases, 154 refusals, **0 incorrect** across 744 finite counterfactual sessions. | [Ambiguity and cheapest resolving queries](../experiments/distinction_011c/README.md) |
| Can a discovered concept improve subsequent concept discovery? | **012A:** 25 verified program identities preserved shortest solutions and reduced charged cold-search cost. | [Search-preservation theorem](../experiments/distinction_012a/THEOREM.md) |
| Does an improved proposal generator compound the improvement? | **012C:** **0/12** preregistered paired causal meta-improvement successes. The fixed evolutionary archive was cheaper. | [Negative result and matched resets](../experiments/distinction_012c/README.md) |
| Does learning to propose several equations at once help? | **012D:** Across twelve fresh devices, carry and reset found the same qualifying policies on the same three devices. Reset found them sooner each time. A fixed generator succeeded on five. | [Frozen workloads, invoices and replay](../experiments/distinction_012d/README.md) |
| Can one cheap measurement approximate the fixed optimizer? | **012E:** On 24 fresh devices, a learned estimator recovered 84.76% of reserved execution savings and cost 4,878,087 more ticks overall. The fixed validation optimizer is the benchmark reference. | [Full comparison](../experiments/distinction_012e/README.md) · [Reference implementation](../benchmarks/README.md) |
| Can a discovery extend the next search language? | **013A:** Carrying a learned operation made a four-term meter reachable where reset was provably insufficient. On 18 devices it matched the fixed optimizer and cost 389,091 ticks more than the hand-written batched control. | [Experiment](../experiments/distinction_013a/README.md) · [Train and deploy it](../vce/README.md) |
| Can protected effects use separately verified authority decisions? | **008E:** VCE and a WolfAlibi-based development profile each governed 256 deployments; production independent administration remains untested. | [Assurance boundary and limitations](../experiments/distinction_008e/ASSURANCE.md) |

**These are distinct experiments, not independent replications by external research teams.** The word *independent* in experiment reports often refers to a separately implemented numerical checker, not organizational independence.

## Reproduce and challenge the claims

Use a clean checkout and Python 3.12 on Linux with GNU `sha256sum`. Run these commands from the repository root.

```bash
python -m vce replay
python -m experiments.distinction_013b.replay
python -m experiments.distinction_012a.replay
python -m experiments.distinction_012c.replay
python -m experiments.distinction_012d.replay
```

Each experiment publishes its own assumptions, frozen protocol, claims, proof or certificate, controls and reproduction commands. Some other experiments require additional pinned dependencies or host capabilities; follow their individual instructions.

**Reviewers:** Please attempt to falsify a theorem premise, reproduce an experiment on a clean machine, or supply a stronger matched baseline. See [REVIEWER_GUIDE.md](../REVIEWER_GUIDE.md) for a short review path and issue-reporting expectations.

## Scientific boundaries

- **Not established:** general AGI/CEI, unrestricted autonomous invention of the underlying computational substrates, or economically beneficial multi-generation recursive self-improvement.
- **Independent-family CEI evaluation:** **NOT_RUN**. No externally custodied hidden families have been tested. [Custody requirements](../experiments/distinction_011e/CUSTODY.md).
- **Independent administrative deployment:** **NOT_RUN**. Development keys and local fixtures do not prove independent governance. [Authority contract](../experiments/distinction_012b/GOVERNANCE.md).
- **Performance claims:** “ticks” are declared experimental work/accounting units, not measured money or hardware execution time. Negative results and implementation costs remain in scope.

## Software reuse and citation

Copyright © 2026 Verified Concept Evolution contributors. VCE’s original software and associated documentation are licensed under the Apache License, Version 2.0. Section 3 grants a patent license for contributor-licensable claims necessarily infringed by a contribution alone or in combination with the work to which it was submitted. It also specifies when filing a patent infringement claim terminates the filer’s patent licenses for that work. [Apache License 2.0](../LICENSE)

Copies previously distributed under MIT retain their MIT permissions. External dependencies retain their own terms. [Prior MIT license](https://github.com/Bropdrop/VCE/blob/c3ef44b7b8bc84873d741d3760421a4ca7ab5584/LICENSE)

When citing an experiment, please credit the **Verified Concept Evolution project** and identify the Git commit and DISTINCTION milestone you used. [Citation](../CITATION.cff)

## Explore the research

[Cite VCE](../CITATION.cff) · [Complete milestone index](../RESEARCH.md) · [Early New Language pilot](../README.md) · [Related research and attribution](../experiments/distinction_012b/SOURCES.md) · [Detailed overview through 012D](./MILESTONE_OVERVIEW_2026-12-05.md)

**We welcome scientific scrutiny.** The goal is not to count experiments; it is to establish exactly what a learner can construct, what those constructions prove, when transfer is justified, and where the approach fails.
