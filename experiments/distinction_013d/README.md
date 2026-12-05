# DISTINCTION-013D · Is a previously discovered instruction worth retaining?

**Retention paid. Learning the instruction was more expensive than constructing and retaining it directly.** A two-entry store eliminated 17 verified rebuilds and saved **174,396 ticks** across four changing deployment streams. With the same source information, purchases, cache and execution, direct construction cost **128,953 ticks less** than learned acquisition.

Reproduce from the repository root with Python 3.12:

```bash
python -m experiments.distinction_013d.replay
```

## What happened during reuse

Four separately addressed fleets each had two optional source offers and 24 production contracts. Demand changed across a stable phase, churn with renamed states, and a return phase. Hosts restarted at both phase boundaries. One initially offered instruction in each fleet never returned. Each new immutable revision exposed eight paid local queries; all policies could remember the answers and certified nibble intermediate. They could recover an earlier semantic identity by testing state renamings. On four newly measured revision encounters the learned policy fetched previously checked canonical bytes centrally. Namespace changes did not invalidate a valid semantic proof. [Protocol](PROTOCOL.md) · [Allocation and packet commitments](evidence/allocation.json)

The primary comparison reset only the central **byte** store. Even the reconstruction arm retained its learned intermediate, could use either live host and could rebuild by two-nibble composition. Of 54 production purchases in the learned plan, 14 reused the caller's slot and eight reused a peer in both arms. Central retention supplied another 17, leaving 15 production rebuilds versus 32. Including the eight initial source builds, the totals were 23 and 40. The acquisition bill was counted from the first source, including unused and evicted entries.

| Learned minus reconstruction, expressed as savings | Four-fleet ticks |
|---|---:|
| Rebuilds avoided | +283,560 |
| Extra file traffic, management and teardown | −75,504 |
| Extra storage rent | −33,660 |
| **Net saving** | **+174,396** |

Retention started 12,284 ticks behind over the four fleets combined. It led after the first production round and stayed ahead through round 24. The individual lasting break-even rounds were 1, 2, 1 and 1. Final fleet savings were 86,197, 10,637, 40,081 and 37,481 ticks. A long idle period or higher rent can reverse the result. [Break-even derivation and price sensitivity](THEOREM.md)

## Complete comparison

| Policy | Four-fleet ticks | Byte builds including source | Median local time (ms) |
|---|---:|---:|---:|
| Direct on demand, six-entry store | 4,355,120 | 15 | 113.82 |
| Direct on demand, two-entry store | 4,479,182 | 22 | 118.51 |
| Direct with matched source, actions and two-entry store | 4,523,197 | 23 | 124.34 |
| Learned on demand, two-entry store | 4,535,003 | 19 | 123.73 |
| Direct on demand, rebuild centrally | 4,561,172 | 32 | 116.04 |
| Direct with prepaid source, autonomous decisions | 4,576,781 | 26 | 120.77 |
| Hand-written native implementation with its own cache | 4,629,900 | 32 | 118.29 |
| **Learned with prepaid source, two-entry store** | **4,652,150** | **23** | **135.85** |
| Learned with same acquisitions and actions, rebuild centrally | 4,826,546 | 40 | 134.64 |
| Never promote, reusable nibble code | 9,947,572 | 0 | 167.04 |

The matched constructor comparison required 320 actual source-label queries on each side. On-demand direct construction needed 288 by skipping unused source offers. With admissions and cache placement locked, the entire learned premium consists of 43,428 ticks for additional controller code, 72,226 for source work and proof records, and 13,299 for additional storage rent. Direct construction with a six-entry store beat the primary learned policy by **297,030**. The independent on-demand direct rebuilder also beat retained learning by **90,978** ticks despite having no central byte cache. The retained learned policy never overtook that rebuilder at any aggregate production prefix. Even the learned on-demand policy was **117,147** ticks cheaper than prepaying for the two source offers. These comparisons separate the benefit of a cache from the acquisition method and the choice to prepay. [Per-arm invoices, all prefixes and amortization](evidence/assessment.json) · [Claim ledger](claim_ledger.json)

All ten arms returned all 7,932 final packet states correctly. Outcomes span 96 production jobs, with four longitudinal fleet units. These are changing workloads within one supplied family. The independent audit checks every scalar answer, state translation, release blob, frozen choice, cache transition, query, file operation and invoice. The learner uses the actual executable source model to produce the intermediate. The direct path may construct the same bytes from raw observations. [Instruction catalogue](evidence/artifacts.json) · [Full traces](evidence/execution.json)

## How costs were measured

Central and destination slots use actual files. The primary learned arm read 104,480 and wrote 84,640 payload bytes across 121 reads and 98 writes; it transferred 53,920 bytes to destination slots. Rebuilding shipped exactly the same 53,920 bytes. Central retention traded extra local I/O for fewer compiles and certificates. The listed times are three local repetitions, with fresh stores and actual setup, proof, file I/O, execution and teardown. The matched learned-retention median was slightly slower than reconstruction. The logical saving therefore does not establish an elapsed-time advantage. No physical network or durable distributed registry was benchmarked. [Tariff](TARIFF.md) · [Host measurements](runtime.json)

Protocol `6a8a3f2`, allocation `899830f`, operational code and tariff `f0b6342`, and all admissions `a2198b0` were committed and pushed before scoring. Deterministic reproduction reconstructs the records in temporary stores and checks them byte for byte. Mutation controls reject a wrong byte composition, stale semantics, damaged destination, rebinding and forged financial or decision evidence. Hash checking assumes a trusted register of immutable versions and trusted build receipts. Experimental model and paid inference calls were zero. Independently custodied family evaluation and independent governance remain **NOT_RUN**. [Controls](evidence/controls.json) · [Preservation](preservation.json)
