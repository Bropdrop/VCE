# DISTINCTION-013C · Learning when to buy a byte instruction

**VCE bought six of eight profitable promotions and refused all 28 losses.** The decision policy beat always buying and always refusing after paying for observations, construction, proof, deployment and selection. The hand-written implementation and source-free optimizer both cost less. The overall net-advantage endpoint failed.

From a clean checkout, run `python -m experiments.distinction_013c.replay`. The replay regenerates the commitments and decisions, runs all eight policies and their counterfactual releases, compares every packet with an independent bit-level simulation and checks the deterministic records byte for byte. [Frozen protocol](PROTOCOL.md) · [Costs](TARIFF.md) · [Claim ledger](claim_ledger.json)

## A market with both gains and losses

In 013B the base compiler could always beat an installed call. In 013C a real 1,024-byte table can replace two nibble lookups with one byte lookup. The deployment learns both output bits of a streaming machine from eight exact local observations, verifies that definition and compiles it into the wider instruction. A hand implementation can build that same table from the original observations. The evaluator never supplies a future packet to the purchase policy.

Twelve distinct machines were allocated without performance screening. Each had three cold contracts for 1, 64 and 256 packets of 256 bytes each. For some machines the last nibble already determines the answer regardless of preceding bytes. Others require the whole packet. Four profitable long contracts and sixteen losing contracts were certified before target execution. Both signs occur at identical demand. Before buying, the investigator uses sixteen historical final nibbles to estimate how often a full scan will pay for its investment. The volume-only, uniform and rotated-history controls separate demand, structure and experience. Learned-byte installation has a different cost from making the same table directly. [Break-even and correctness proofs](THEOREM.md)

| Adaptive decision | Profitable contract | Loss or tie |
|---|---:|---:|
| Bought | 6 | 0 |
| Refused | 2 | 28 |

Sensitivity was 6/8 (75%); specificity was 28/28 (100%). All six purchases beat never buying even after charging each one's monitoring and decision overhead. The four long reversible contracts and two long intermittent contracts accounted for the six purchases. Two 64-packet reversible jobs were missed. Each required exactly 64 full scans; the conservative source-acquisition quote exceeded the gross saving even though the true setup left gains of 89 and 723 ticks. These were forecast failures. No release failed or exhausted its search budget. Local regret against the matched hindsight oracle was 812 ticks, before selector charges. [Every job and missed gain](evidence/assessment.json)

## What the deployments cost

| Policy | Complete logical ticks | Median measured fleet time (ms) |
|---|---:|---:|
| Source-free optimizer | 1,706,322 | 46.174 |
| Hand-written implementation | 1,957,380 | 58.843 |
| Adaptive learned promotion | 2,173,432 | 47.592 |
| Uniform suffix frequencies | 2,414,670 | 46.626 |
| Rotated history | 2,496,895 | 48.857 |
| Volume only | 2,513,798 | 58.801 |
| Never promote | 3,169,596 | 46.774 |
| Always promote | 3,682,750 | 104.190 |

The adaptive fleet paid 2,102,328 local ticks and 71,104 for policy code, monitoring, computation and decision receipts. It saved 996,164 against never and 1,509,318 against always. It cost 216,052 more than hand and 467,110 more than the source-free optimizer. The latter could decline a purchase, construct directly from the same paid observations, and use a stronger final-byte shortcut. These bundled differences limit attribution of its advantage. All eight arms produced the correct final state on all 3,852 packets. The 36 contracts are clustered by 12 machines; repeated packets and policies are not independent trials.

Host times are three descriptive repetitions of cold customer setup, learning when purchased, independent release checks, decision accounting and execution on one Linux x86-64 host. Inputs were in memory and the process and OS cache were shared; evaluator traffic generation and audit are separate. Never promoting had a slightly lower median time than adaptive promotion. No measured general speed advantage is established. [Timing records](runtime.json) · [Complete invoices and programs](evidence/execution.json)

## Scope and reproduction

The public protocol was committed at `593f102`, allocation at `af50deb`, and runnable method and tariff at `99fc24f`. All 288 choices and the two-sided opportunity certificates were committed and pushed at `46e17d6` before scoring. The allocation phase hashed the streams without measuring performance. An opportunity certificate proves the sign for its assigned stratum from public structural properties; those stratum labels do not enter the selector. The independent auditor reconstructs allocation, exact source programs, scan counts, bytes, decisions, answers and costs. The refusal controls cover corrupted observations' downstream certificates, unsafe shortcuts, forged acquisition records, altered choices, bogus prices and incomplete scope. [Controls](evidence/controls.json) · [Preservation](preservation.json)

The experiment tests common development workloads and a supplied compiler, transition representation and history-based decision rule. The larger instruction is a compiled composition of learned operations. These results do not establish invention of the execution substrate. Independent-family CEI and independently administered governance remain **NOT_RUN**. Experimental model and paid inference calls were zero.
