# Verified Concept Evolution research guide

The DISTINCTION series follows a learner from detecting missing information and repairing predictions to selecting operators, retaining useful definitions and deciding when to switch away from stale memory. The current solver-search reference is the fixed validation optimizer. A one-profile learner reduced target measurement costs but missed the savings and total-cost thresholds on a fresh 24-device pilot. [Benchmark](benchmarks/README.md) · [012E results](experiments/distinction_012e/README.md)

A **witness** is a pair of states with identical starting measurements and different observed outcomes. A **repair** is a predictor checked beyond that pair. Proving that an operator is **necessary** requires excluding every predictor that could omit it under the same grammar and budget. The distinction matters: in 003A every fresh predictor was exact, yet neither investigator observed a witness.

## Flagship demonstration

Run `python -m vce.flagship` to watch the investigator learn a majority test, promote it into its next language, and independently exclude the matched reset. In the follow-on study, all 24 promotion decisions were correct abstentions. A simpler policy made the same decisions for 624,094 fewer ticks. [013A capability](experiments/distinction_013a/README.md) · [013B economic test](experiments/distinction_013b/README.md)

[013C · A two-sided break-even test](experiments/distinction_013c/README.md) precommitted 36 streaming contracts, including positive and negative cases at the same volume. The policy detected 6/8 profitable buys, rejected 28/28 losses and saved ticks against both fixed policies. The hand-written implementation and source-free optimizer both cost less. [Proof of opportunity](experiments/distinction_013c/THEOREM.md) · [Per-contract receipts](experiments/distinction_013c/evidence/assessment.json)

[013D · Retention versus reconstruction](experiments/distinction_013d/README.md) followed four fleets through churn, state renaming and host restarts. A central store paid for itself against 17 avoided rebuilds. Matched direct construction retained the same executable bytes for 128,953 fewer ticks; on-demand direct construction with a larger cache was cheapest overall. [Break-even conditions](experiments/distinction_013d/THEOREM.md)

[014A · Transfer of a verified source partition](experiments/distinction_014a/README.md) gave all source-aware constructors identical histories and reuse rights. Each used eight new labels per promised task. Compact learned programs tied direct interpolation in size, while the retained packed quotient beat both on cost. [Conditional guarantee](experiments/distinction_014a/THEOREM.md) · [Fleet invoices](experiments/distinction_014a/evidence/assessment.json)

[014B · Buying, compiling or recovering structure](experiments/distinction_014b/README.md) compared six policies on matched fleets. Compilation improved the learned backend, direct packing was cheapest overall, and a constructor using only earlier target tables beat source purchase in one fleet. [Component and prefix invoices](experiments/distinction_014b/evidence/assessment.json)

[014C · Adaptive structural acquisition](experiments/distinction_014c/README.md) froze a market where advance buying won 20 fleets and target bootstrap won 16. The planner beat both aggregate fixed bills, incurred 210,045 ticks of regret against their fleetwise hindsight minimum and lost to direct by 6,935 ticks. [Counterfactual intervention](experiments/distinction_014c/evidence/controls.json) · [Invoices](experiments/distinction_014c/evidence/assessment.json)

[014D · Paying for another forecast](experiments/distinction_014d/README.md) ships a usable cost-sensitive dispatch program and an inline backend. All 522 releases per strategy were exact. The guard suppressed 59 calls on its own trajectories but lost the complete-cost test. [Public CLI](vce/deliberation.py) · [Build certificate](experiments/distinction_014d/evidence/build.json)

[014E · Embedding certified reasoning](experiments/distinction_014e/README.md) deploys the original 40-byte procedure inside the existing controller. The 16,365-byte image matched the deep planner with zero calls. The inexpensive published-history shortcut still won, including on recurring cost alone. [Outside reproduction packet](experiments/distinction_014e/OUTSIDE_REPRODUCTION.md) · [Matched invoices](experiments/distinction_014e/evidence/assessment.json)

[014F · Retaining rules from paid reasoning](experiments/distinction_014f/README.md) tests a growing interval library on two frozen 72-fleet streams. The retained solver made 55 paid forecasts, the exact-price cache made 82 and resetting the library required 173. The matched retention gain survived its charges, while direct forecasting had the lowest total cost. [Correctness argument](experiments/distinction_014f/PROOF.md) · [Independent reproduction call](https://github.com/Bropdrop/VCE/issues/59)

[014G · Unloading a verified compiler](experiments/distinction_014g/README.md) retained only five-byte rules beyond the direct serving machinery. All eight workers on the locked streams and seven on the fresh streams exited and were reaped. Even with both backing rent and loading overhead waived, direct remained cheaper on each workload. [Fresh bills](experiments/distinction_014g/evidence/fresh_assessment.json) · [Fault controls](experiments/distinction_014g/evidence/controls.json)

[014H · Remove runtime routing and worker loading](experiments/distinction_014h/README.md) compiled the fixed acquisition decision into the serving image. The deep policy cleared the earlier 729,956-tick deficit and beat unchanged direct forecasting on both workloads. The matched compiled shallow policy won on total cost. [Locked comparison](experiments/distinction_014h/evidence/014g_fresh_assessment.json) · [New allocation](experiments/distinction_014h/evidence/new_assessment.json)

[014I · Version-aware reasoning compilation](experiments/distinction_014i/README.md) tests economic choices to compile, replace, renew and retire a single deployed policy. Actual repeats confirmed both 014H crossovers. Using completed receipts beat the frozen chooser but lost to fixed deep under separate local authorization. [Full invoices](experiments/distinction_014i/evidence/report.json) · [Authority controls](experiments/distinction_014i/evidence/controls.json)

[014J · Behavioral checks under signed authorization](experiments/distinction_014j/README.md) compares a priced diagnostic with a direct output check. Calibration selected checking on both channels. It caught 13 of 25 wrong actions, withheld 23 useful ones and lost to the exact validator on total cost. [Paired outcomes](experiments/distinction_014j/evidence/paired.json)

[014K · Certified controller retirement](experiments/distinction_014k/README.md) tests whether the verifier covers each public service contract. A horizon-two counterexample retained a fallback on the mixed leases. Both retirement and direct construction delivered all 104 fresh authorized answers. Direct was cheaper even with the earlier qualifications treated as sunk. [Receipts and per-lease bills](experiments/distinction_014k/evidence/report.json)

[WOLFPRINT-001 · Persistent identity across evolution](experiments/wolfprint_001/README.md) uses WolfAlibi’s signed journal and resource admission with two qualified 014K builds. Three synthetic registered instances produced nine verifiable protected receipts. Identical builds and identical first actions still carried distinct instance credentials. [Lineage and changes](experiments/wolfprint_001/HISTORY.md)

## Finding and repairing information loss

| Milestone | Verified result |
|---|---|
| [001 · Supplied-grammar pilot](THEORY.txt) | A known homometric pair has equal population and pair statistics but yields 4 and 8 ones after three updates. A parity count repairs prediction. The work saving from retaining counterexamples was effectively zero; the nonlinear control exhausted all 128 single-parity templates. [Research note](Missing_Distinction_Research_Note.pdf) · [Attribution](sources.json) |
| [002A · An author-supplied extension](experiments/distinction_002a/README.md) | Counting consecutive triples separates an eight-cell pair. An independent verifier checked the supplied one-step repair on all 131,070 states of lengths 1–16. |
| [002B · A second extension](experiments/distinction_002b/README.md) | Two six-cell states agree even after the triple count is added. A derived signed count of local patterns repairs prediction after two updates, with zero errors on the same 131,070-state domain. |

## Learning from observations

| Milestone | Verified result |
|---|---|
| [003A · Rule-withheld pilot](experiments/distinction_003a/README.md) | Each query strategy produced **4/4 exact fresh predictors and 0/4 investigator-certified extensions**. The independent review found that the pairs chosen by the guided policy had identical four-cell pattern counts, so no four-input rule could distinguish them by one-step population. [Review and replay](reviews/distinction_003a_2026-12-02/README.md) |
| [003B · Witness reachability](experiments/distinction_003b/README.md) | Selecting pairs by differences in public measurements earned certificates on **5/8** fresh worlds at length 12 and **7/8** at length 13 under each seed. All 160 submissions, including controls, predicted exactly. |
| [003C · Complete diagnosis](experiments/distinction_003c/README.md) | Under a shared linear coefficient assumption, checking pairs whose feature differences span all possible differences detects every representation failure in the domain. For a fixed four-input table, six length-14 observations suffice to diagnose one-step population loss at any positive initial ring length. |
| [003D · Complete prediction](experiments/distinction_003d/README.md) | Nine observations suffice to identify the all-length one-step population predictor for any of the 65,536 four-input rules. Two tables agree on the first eight queries of this schedule but require different predictors. Global query optimality remains open. |

## Extending the diagnosis to five inputs

| Milestone | Verified result |
|---|---|
| [004A · Challenge the inherited representation](experiments/distinction_004a/README.md) | With a supplied vocabulary of five-cell patterns, the investigator observed a contradiction and repaired prediction in **8/8 fresh worlds**. The three controls all admitted inherited-only predictors. |
| [004B · Make a negative diagnosis conclusive](experiments/distinction_004b/README.md) | Five-input AND passes every length-14 comparison yet has a witness at length 15. Twelve public population observations decide whether the inherited representation loses information anywhere for a fixed five-input rule. |
| [004C · Diagnose and identify the repair](experiments/distinction_004c/README.md) | Five further observations bring the total to 17 and identify the complete one-step population predictor. The coefficients apply across all positive initial lengths for the same rule. |

## Selecting operators under a budget

| Milestone | Verified result |
|---|---|
| [005A · Withhold the pattern vocabulary](experiments/distinction_005a/README.md) | Without the five-input motif list, the investigator diagnosed and repaired **8/8 fresh worlds**. All eight measurements were compositions of existing operators. |
| [005B · Charge for a new operator](experiments/distinction_005b/README.md) | On the deliberately chosen five-input AND task, registration gave a 35-bit predictor. Every base expression needs at least 45 bits; a 243-bit base expression succeeded. Neither arm found a 40-bit repair on the four fresh tables. |
| [005C · Select an operator on unfamiliar tasks](experiments/distinction_005c/README.md) | The first cohort selected zero operators. On a separate confirmation, better witness comparisons justified OR, AND and implication on **3/4 structured worlds**. On **4/4 uniform worlds** both 40-bit grammars were proved insufficient. Raising the base limit to 256 bits solved one of the four. |
| [005D · Exhaust all single operators and pairs](experiments/distinction_005d/README.md) | At 40 bits, target-specific selection solved **1/49** rules with the base grammar, **25/49** with at most one operator and **41/49** with at most two. Every positive case has an all-length certificate and an independently checked minimum price. [Per-target optima](experiments/distinction_005d/evidence/worlds.csv) · [Per-registry coverage](experiments/distinction_005d/evidence/registries.csv) |

In 005D, **certified impossible** means exhaustive coverage excludes every expression allowed by that budget. **Unresolved** is the outcome available when search or verification is incomplete. All 6,713 cases in the completed census were decided; deliberately capped controls exercise the unresolved outcome. The retrospective census leaves the original investigators' scores intact. [Protocol](experiments/distinction_005d/PROTOCOL.md) · [Controls](experiments/distinction_005d/evidence/controls.json) · [Claim ledger](experiments/distinction_005d/claim_ledger.json)

## Retaining and revising concepts across tasks

[006A · From word tasks to tree tasks](experiments/distinction_006a/README.md) follows the same investigator through two source-learning checkpoints before freezing its executable dictionary. On 64 hard related target tasks, restarting achieved 0 capped fits, the first checkpoint 19, the final checkpoint 30, and an argument-swapped control 29. Across all 128 target occurrences the final and swapped libraries tied at 78 capped fits. An independent audit tested every reassignment of the same eight libraries. The original matching scored above the counterfactual mean of 24.125 hard fits. This is evidence for reuse across two supplied recursive structures with a common local interface. The cost records distinguish shorter callable programs from increased underlying primitive work. [Primary protocol](experiments/distinction_006a/PROTOCOL.md) · [Counterfactual audit](experiments/distinction_006a/MEMORY_AUDIT.md) · [Claim ledger](experiments/distinction_006a/claim_ledger.json)

[006B · Decide when to install learned memory](experiments/distinction_006b/README.md) froze the next action before disclosing each task's answers. Its cost exceeded both static strategies at 32 tasks per stream. In the accompanying four-input development family, learned macros adapted to 932 of 960 grid rules in at least one library. Source-free controls adapted to 950. All positive repairs have local truth and all-shape certificates. A smaller base-only encoding also beat the six-bit callable encoding in total storage. [Proof and costs](experiments/distinction_006b/THEOREM.md) · [Long-term CEI acceptance standard](experiments/distinction_006b/CEI_ACCEPTANCE.md)

[006C · Measure the contribution of source experience](experiments/distinction_006c/README.md) froze all responses to an eight-probe transcript before evaluation. On the public development family the learned dictionaries exceeded the four matched controls by **0.5013 percentage points** in certified repairs. The privileged oracle attained 211 repairs versus 136 for learned memory. Search, execution, installation and full description cost are reported separately. The independent-family score remains unmeasured. [Custodian and timestamp requirements](experiments/distinction_006c/FUTURE_EVALUATION.md) · [Matched comparisons and oracle](experiments/distinction_006c/evidence/development.json)

## Choosing observations and correcting failures

[007A · Autonomous observation and measurement learning](experiments/distinction_007a/README.md) contrasts targeted representation tests with fixed and disagreement-only queries. At eight observations the three learned-memory variants produced 463, 136 and 235 repairs respectively on the same 7,680 comparisons. An independent verifier checked every conditional policy branch and the entire public four-input function domain. The portable investigator can be driven one answer at a time. The [verified deployment mode](experiments/distinction_007a/deployment/README.md) adds counterexample-driven synthesis of branching programs and requires complete evidence for exact release. The [same-budget memory test](experiments/distinction_007a/calibration/README.md) froze calibrated choices before scoring equivalence-class-disjoint tasks. It retains both the advantage over matched controls and the loss to a coverage-based choice. All studies are development evidence.

[007B · Certify restricted rules and isolate the value of experience](experiments/distinction_007b/README.md) proves a sharp ten-observation worst-case bound for four-input monotone rules under a program-backed contract. Every unrestricted table still needs sixteen observations. Relevant source experience saved 499 target observations against the optimal label-free workload mixture across 512 paired tasks. It cost 972 source observations. Independent-family transfer remains unmeasured. [Certificates](experiments/distinction_007b/THEOREM.md) · [Causal comparison](experiments/distinction_007b/evidence/report.json)

[007C · Govern the cost of query memory](experiments/distinction_007c/README.md) tests decisions to keep or replace a policy on changing workloads. At the predeclared 512-task horizon, the governor cost 1,336,626 fewer ticks than the label-free mixture and 2,170,732 fewer than launch learning. It switched to a cheaper policy after all 97 eligible changes. Eager updating beat it by 6,628 ticks overall. All eight arms retained correct releases within the monotone development family. [Cost protocol](experiments/distinction_007c/PROTOCOL.md) · [Evidence](experiments/distinction_007c/evidence/report.json)

[007D · Learn when to update](experiments/distinction_007d/README.md) compares thresholds learned from completed certificates with eager updating. Adaptive thresholds changed 214 times and saved 30,017 operating ticks on the primary cohort, but raised the fully charged cost by 402,169 ticks. The primary volatile test also failed. All releases passed; a written eager-relative excess-cost bound holds under the common-stream and tariff assumptions. [Proof](experiments/distinction_007d/THEOREM.md) · [Costs and controls](experiments/distinction_007d/evidence/report.json)

[007E · Decide whether to pay for additional learning](experiments/distinction_007e/README.md) compares a one-time admission decision with unchanged eager and always-active deployments. Six correct abstentions at the original price still cost 970,818 ticks more than eager. At a higher installation price the gate beat eager, but the label-free price rule and always activating were cheaper. [Frozen protocol](experiments/distinction_007e/PROTOCOL.md) · [Acquisition-inclusive invoices](experiments/distinction_007e/evidence/report.json)

[008A · Put a price ceiling on further information](experiments/distinction_008a/README.md) proves when a choice between two existing certified backends cannot repay the cost of more evidence. It rejected a 161,803-tick information quote on 3,443 of 6,144 contracts. On all six primary sites the proof added cost over price-only. On seven of ten secondary sites it reduced fully charged cost at the high tariff. Independent-family transfer remains unmeasured. [Bounds](experiments/distinction_008a/THEOREM.md) · [Paired invoices](experiments/distinction_008a/evidence/report.json)

[008B · Amortize proof-carrying deployment](experiments/distinction_008b/README.md) deployed eight version-bound certificates across 256 sites. Sharing saved 2,945,414 ticks against price-only. Regenerating the proof per site lost 2,795,763. The advantage depended on the mix of contracts, version lifetime and runtime trust. Both arms retained exact releases on the development family. [Cumulative costs](experiments/distinction_008b/costs.svg) · [Ledger](experiments/distinction_008b/claim_ledger.json)

[008C · Authorize a signed proof at both deployment boundaries](experiments/distinction_008c/README.md) tested revocation, expiry, measured runtime drift, delivery faults and interrupted commits. The authorized fleet reproduced all 24,576 task results. Signed enforcement cost 102,233,375 ticks more than price-only. A separately commissioned profile also checked four imported broker helpers. Independent-family transfer and WolfAlibi interoperability remain untested. [Written proof](experiments/distinction_008c/THEOREM.md) · [Public signed evidence](experiments/distinction_008c/evidence/authenticated.json)

[008D · Reduce the cost of protected decisions](experiments/distinction_008d/README.md) tested runtime read leases, reusable attestations, compact signed receipts and a shared journal. All sixteen configurations passed the same eligibility tests. Combining the four changes saved 63,444,069 ticks against 008C. The 512 required commits alone exceeded the original 008B savings by 1,379,962 ticks. The winning architecture reproduced 24,576 task results. [Proof and assumptions](experiments/distinction_008d/THEOREM.md) · [Paired invoices](experiments/distinction_008d/evidence/matrix.json)

[008E · Govern the same fleet with two authority implementations](experiments/distinction_008e/README.md) replicated the 256 deployments under VCE’s dedicated 008D gate and a new profile using WolfAlibi’s native admission and signed two-store transaction. Both preserved effective revocation and recovered at the tested commit boundaries, with independently verified signed results. The unmodified WolfAlibi counter gate has narrower scope. On this machine the two fleets made 3,116 and 8,573 sync calls respectively. [Machine measurements](experiments/distinction_008e/evidence/platform.json) · [Separate CEI requirements](experiments/distinction_008e/CEI_HANDOFF.md)

## Constructing an executable concept from observations

[009A · Learn what to remember about a word](experiments/distinction_009a/README.md) began with symbol counts, a generic register and no catalogue of target operators. Eleven of twelve source tasks yielded an observed contradiction, a minimum-state executable repair and an all-word certificate. Reuse solved 28 of 48 related development tasks versus 5 on average with size-matched controls. A source-free distribution model also solved 28 and surpassed learned memory on newly drawn graphs. Charging source acquisition erased the description saving over empty memory. [Proof and exclusion scope](experiments/distinction_009a/THEOREM.md) · [Claim ledger](experiments/distinction_009a/claim_ledger.json)

[009B · Choose the memory layout](experiments/distinction_009b/README.md) tested one investigator that constructed recursive relations and another that chose how many positions to track. The latter independently recovered two inward-moving coordinates on twelve known source assignments. The checker exhausted 104,085 programs and proved correctness of the accepted layouts on all finite graphs with the assigned walk semantics. Zero-label reuse solved 24/24 related graphs and 2/24 graphs with fresh matchings. The definition substrate was supplied. No independently withheld family was evaluated. [Proof](experiments/distinction_009b/THEOREM.md) · [Frozen custody packet](experiments/distinction_009b/CUSTODY.md)

[009C · Determine what word evidence identifies on graphs](experiments/distinction_009c/README.md) exhibited two admissible layouts with identical behaviour on every word and different predictions on a three-vertex graph. All 94 layouts fitting the example’s 341 observations yield four matrices. Three graph bits suffice in the worst case and are necessary on the identity branch. A separate audit recovered all 48 prior conditional matrices, including 22 failures on redrawn matchings. Independent custody remains outstanding. [Proof](experiments/distinction_009c/THEOREM.md) · [External numerical checks](experiments/distinction_009c/SCORING.md)

[010A · Choose what information to retain](experiments/distinction_010a/README.md) certified twelve learned partitions with two to five classes. Reuse was exact on 48/48 batches preserving the relation, 4/24 on independent redraws, and 24/24 on a nontransitive alternative with probes. Raw observations performed identically at lower cost. The learner constructed encoders in a supplied grammar. These development families do not satisfy the external custody requirement.

[010B · Construct an unnamed recognition mechanism](experiments/distinction_010b/README.md) synthesized cancellation and packet-marking programs. All twelve frozen programs passed finite evaluation and all-length proofs. Four packet proofs needed a supplemental reachable-prefix invariant. A parity control exhausted the rewrite budget while a two-state automaton solved it. The learners use a supplied symbolic substrate. [Proof](experiments/distinction_010b/THEOREM.md) · [Cost comparison](experiments/distinction_010b/evidence/report.json)

[010C · Diagnose and justify computational resources](experiments/distinction_010c/README.md) certified the cheapest resource classes in the specified ordering on 16 fresh assignments. Observational witnesses and affine dependencies separately justified eight measurement additions and eight nonlinear calls. Two out-of-class proposals were refuted. Complete raw memory tied the learner on transfer at lower cost. [Proof and exhaustive stopping audit](experiments/distinction_010c/THEOREM.md) · [Frozen records](experiments/distinction_010c/evidence/submissions.json)

[010D · Repair a failed language with checkable evidence](experiments/distinction_010d/README.md) repaired both 010C controls and all twelve fresh out-of-language assignments. All 44 short sessions declined release. The full-table audit covered the 32,768 admissible tables and 32,768 refusals. Proof carrying reduced the cold cost of explanatory release against enumeration, while raw prediction and catalogue synthesis remained cheaper. [Proof](experiments/distinction_010d/THEOREM.md) · [Invoices](experiments/distinction_010d/evidence/costs.json)

[011A · Select among heterogeneous mechanisms](experiments/distinction_011a/README.md) tested chronological state, graph connectivity, scheduling and inherited counts on the same input interface. The worker repaired 10/16 fresh tasks, kept count alone on two, and proved all available executable programs failed on four. Raw memory served all tasks at lower total cost. Independent-family evaluation remains **NOT_RUN**. [Reproduction](experiments/distinction_011a/README.md#reproduction) · [Custody](experiments/distinction_011a/CUSTODY.md)

[011B · Construct and reuse a missing readout](experiments/distinction_011b/README.md) recovered an executable readout for the 011A component-size control. It solved eight aligned queue and bracket profiles up to 20 bits. An equally source-accurate alternative failed on all eight. The catalogue and source-free population routine matched the learned operation at lower cost. Independent-family evaluation remains **NOT_RUN**. [Proof](experiments/distinction_011b/THEOREM.md) · [Invoices](experiments/distinction_011b/evidence/report.json)

[011C · Certify the meaning needed for reuse](experiments/distinction_011c/README.md) kept every source-compatible program and checked every attainable reply before buying a calibration observation. Across the full and sparse lanes it made 590 correct releases and withheld 154; first fit was wrong 212 times. Equal source fits can agree everywhere for one target and disagree for another. [Proof](experiments/distinction_011c/THEOREM.md) · [Frozen plans](experiments/distinction_011c/evidence/plans.json)

[011D · Infer an unknown environment relationship](experiments/distinction_011d/README.md) retained 64 joint interpretations and resolved every unanchored, observable two-pin mapping with at most three calibration measurements. The adaptive policy certified 128 additional requests. At equal service its cheaper readings did not recover its higher planning, checking and receipt costs. [Proof](experiments/distinction_011d/THEOREM.md) · [Itemized invoices](experiments/distinction_011d/evidence/invoices.json)

[011E · Monitor a calibrated relationship](experiments/distinction_011e/README.md) observed 30 of 36 changes with one open challenge per epoch, versus 20 for fixed coverage. Twelve changes were undetectable under ordered-only access. An unchanged reading at one epoch could still leave incompatible forecasts. The independently controlled family evaluation remains **NOT_RUN**. [Release proof](experiments/distinction_011e/THEOREM.md) · [Frozen handoff](experiments/distinction_011e/CUSTODY.md)

[012A · Improve concept discovery with discovered identities](experiments/distinction_012a/README.md) learned device-specific equations and certified that skipping redundant word factors always preserves the least executable solution. Against repeated cold search the change repaid its total cost. Shared indexing was cheaper on this workload. [Theorem](experiments/distinction_012a/THEOREM.md)

[012B · Governed evolution of task and meta policies](experiments/distinction_012b/README.md) retained a branching archive and demonstrated eight changed descendant proposals. Fixed-generator search used less reserved work. Three of four policies met the publication condition in a two-key development authority. [External operator handoff](experiments/distinction_012b/GOVERNANCE.md)

[012C · Test compounding discovery](experiments/distinction_012c/README.md) matched the inherited solver and reset only the generator across twelve trajectories. Six found an additional G2 improvement; none exceeded its generator-reset counterpart. Three reduced post-discovery exploration costs. The fixed archive spent least overall. [Workload commitment](experiments/distinction_012c/evidence/workload-commitment.json) · [Paired results](experiments/distinction_012c/evidence/comparison.json)

[012D · Constructive generator edits](experiments/distinction_012d/README.md) held solver ancestry and budgets fixed across twelve new devices. The learned constructor reached the same material proposals as reset, more slowly on all three successful devices. A fixed validation optimizer succeeded on five and spent least. [Invoices and failure records](experiments/distinction_012d/evidence/comparison.json) · [Independent governance and custody handoffs](experiments/distinction_012d/HANDOFF.md)

[012E · Approximating optimizer costs](experiments/distinction_012e/README.md) compared learned, shuffled and source-free estimates with exact validation and the inherited solver. Source training cost 5,815,157 ticks. The fixed reference preserved the full 012D decision receipts. [Evidence and cost components](experiments/distinction_012e/evidence/comparison.json)

[013A · Two-generation executable instruction learning](experiments/distinction_013a/README.md) promoted a certified three-input operation into the next search. Carry solved the four-term task in 3,967 candidates. An independent polynomial check excluded every reset expression. Sham and wider-budget controls also succeeded. The fixed optimizer was matched on 18 devices, while hand-written batching remained cheaper. [Use the investigator](vce/README.md) · [Bounded proof](experiments/distinction_013a/THEOREM.md)


## Replays and proposed work

Run these from the repository root on Linux with Python 3.12 and GNU `sha256sum`. The milestone pages above give their individual reproduction commands and evidence.

```sh
# Verify the committed 001 pilot evidence
python verify.py

# Replay both 005C cohorts and the raised-budget comparison outcomes
python -m experiments.distinction_005c.replay

# Regenerate and independently check the 005D operator census
python -m experiments.distinction_005d.reproduce

# Rebuild both learning checkpoints and certify held-out concept reuse
python -m experiments.distinction_006a.replay

# Rebuild pre-label decisions and certify four-input adaptations
python -m experiments.distinction_006b.replay

# Rebuild the matched-memory study and test the independent custody protocol
python -m experiments.distinction_006c.reproduce

# Rebuild the active learner and independently verify both correction tests
python -m experiments.distinction_007a.replay

# Rebuild and certify conditional releases and the paired source-cost comparison
python -m experiments.distinction_007b.replay

# Verify memory governance, drift response and paired cumulative costs
python -m experiments.distinction_007c.replay

# Refit thresholds and independently verify costs, bounded excess and releases
python -m experiments.distinction_007d.replay

# Rebuild verified cost receipts and check priced admissions and abstentions
python -m experiments.distinction_007e.replay

# Recompute ex ante value bounds and replay paired purchase decisions
python -m experiments.distinction_008a.replay

# Regenerate the versioned certificates and paired fleet invoices
python -m experiments.distinction_008b.replay

# Install the pinned Linux crypto provider and verify the signed deployments
python -m pip install --only-binary=:all: --require-hashes -r experiments/distinction_008c/requirements.txt
python -m experiments.distinction_008c.replay
python -m experiments.distinction_008d.replay
bash experiments/distinction_008e/reproduce.sh

# Reconstruct source updates and verify every development reuse outcome
python -m experiments.distinction_009a.replay

# Check both memory-construction studies and their frozen transfer outcomes
python -m experiments.distinction_009b.replay

# Replay the word-to-graph ambiguity certificate and conditional score audit
python -m experiments.distinction_009c.replay
```

The proposed blinded study would test a single model on hidden worlds, with equal-budget comparisons and whole world families held out. The deterministic milestones establish results for particular rules, grammars and budgets. No experimental model calls or paid inference were used. [Study specification](NEXT_EXPERIMENT.json) · [Fresh-session packet and isolation requirements](experiments/distinction_003a/RUN_MODEL.md)

GitHub displays the [current project overview](.github/README.md). The [original README](README.md) and [early roadmap](ROADMAP.md) are historical records whose bytes are checked by the experiment manifests.
