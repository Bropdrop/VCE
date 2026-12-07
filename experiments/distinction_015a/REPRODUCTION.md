# Replay and query an index

Use Python 3.12 on Linux. The experiment uses the standard library, one CPU process per measured arm and public, SHA-256-pinned BEIR ZIP files. The first replay downloads about 9 MB. A cache containing the three verified ZIPs permits fully offline replay. The cache filenames are `arguana.zip`, `nfcorpus.zip` and `scifact.zip`. [Archive URLs, revisions and caps](contract.json)

From the repository root run

```sh
bash experiments/distinction_015a/reproduce.sh
```

To keep index files and run-specific timing, choose an empty working directory and pass an optional cache location.

```sh
bash experiments/distinction_015a/reproduce.sh --work /tmp/vce-015a-run --cache /tmp/beir-cache
```

The replay checks historical files and source and evidence manifests. It re-creates the two authorized development packets, reruns every method, checks the freeze, indexes fresh documents, seals all indexes, ranks the new queries, seals those rankings, then scores them. Each method gets the same documents, query batch and recorded judgments. Reported output hashes bind the full orders and integer scores. Top-100 IDs and scores are stored for every method/query. Every deterministic evidence file must match the committed bytes. Timing and RSS are sampled separately.

## Retrieval CLI

This example deploys the fixed BM25 channel against a permitted development collection. A document file maps a string ID to a two-element JSON array of title and body. Use the printed seal digest from the trusted indexing step. A caller that accepts a replacement index and a replacement pin from the same untrusted source loses the binding guarantee.

```sh
docs=/tmp/vce-015a-run/delivery/source/nfcorpus/docs.json
index=/tmp/vce-015a-demo.index
pin=$(python -m experiments.distinction_015a.retrieval index \
    --documents "$docs" --index "$index" --scope nfcorpus-demo --expr '[["bm25",1]]')
python -m experiments.distinction_015a.retrieval search \
    --documents "$docs" --index "$index" --scope nfcorpus-demo --pin "$pin" \
    --query 'diet and blood pressure' --limit 10
```

The output contains IDs and integer ranking scores. For a deployed trial policy, use the literal expression for that method in `freeze.json`. The optional `--qid` excludes a document with that ID, as in the campaign. All text passes through a tokenizer. The index and expression are bounded JSON data.

## Developer holdout

The trusted partitioner reads all three original archives to select packets. It groups on full normalized document body or query text and retains explicit judgments on the active documents. The investigator reads only source/update payloads authenticated against public development pins. The final index, rank and grade workers receive stage-specific release records. The final audit checks normalized body/query overlap across roles and corpora. The split addresses exact normalized duplicates. Paraphrases, common scientific terminology, prior public exposure and near duplicates can persist.

The original freeze was pushed before reserved indexing. On reproduction the material is public, including the evaluation rankings. The separation is an auditable program/data-flow boundary under one developer. A malicious process with unrestricted filesystem or network access could read the public archives directly. A fresh independently controlled trial needs new materials, custody and an external audit. Independent-family CEI evaluation remains **NOT_RUN**.

## Cost interpretation

Each arm's invoice includes its shipped program, document and query payloads, feedback, attempted synthesis, feature extraction, index installation, validation, incremental or full reconstruction, rank computation, verification, repeat service and generation retirement. The per-document sparse payload can be retained. Posting lists and collection statistics are compiled again at load. Retiring an index removes it from the serving generation. The research archive keeps a copy for inspection. All arms pay the common corpus-steward and audit tariff. [Tariff and metric contract](PROTOCOL.md)

Logical ticks price specified byte and operation units. CPU and wall time give separate empirical views of work the tariff approximates. The timing sample includes process startup, independent verification, retrieval latency and Linux per-process peak RSS. RSS values are high-water marks, not summed resident fleet memory. Query latency measures ranking after the index is loaded, excluding independent replay and CLI startup. The final batch is served twice; only the direct-cold arm reconstructs the index on the repeat. The second service is a cost exposure, not a second independent query sample. Timing is sensitive to host, caches, system load and interpreter version. Human engineering time, development of BEIR, original assessor labor and running the entire repository's historical CI are outside the deployment invoices. There is no GPU or paid inference workload.
