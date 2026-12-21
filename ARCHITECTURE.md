# Original architecture proposal

For the implemented system, see the [project design](docs/DESIGN.md) and [technology decisions](docs/DECISIONS.md). This proposal includes future work such as automated index promotion.

Use one Python process with separate ingestion and query entry points. Keep the future web UI behind a typed request and response boundary. Start with local storage so experiments can run without a service.

## Indexing flow

```text
Approved JSONL or saved HTML → LangChain Document loader → validation and cleaning
    → versioned parents in SQLite → split with offsets → dense and sparse vectors
    → candidate Pinecone namespace → coverage checks → activate version
```

- Map source text to Document.page_content. Preserve the original metadata. Add source policy URL, retrieved_at when known, content hash, parent ID, version and review deadline. Keep unknown dates null. Keep section IDs distinct even when URLs match.
- Use a stable parent key from publisher and section ID. Version cleaned content with SHA-256. Derive point UUIDs from parent key, version, splitter configuration and span. Store character spans against normalized parent text. Keep raw inputs separately for audit.
- Start with review windows of 30 days for dining, 90 for activities and 365 for general climate/history. These are experiment settings. Expire at the deadline, quarantine missing review dates and never treat review as live verification. Recheck at query time. A failed refresh must not extend eligibility.
- Keep an active snapshot manifest linking SQLite versions, Pinecone index and namespace, embedding models, dimensions, distance metric and splitter. Build separately and switch only after validation. Remove superseded chunks from active results. SQLite preserves context for parent lookup. Use LangChain InMemoryVectorStore for offline checks and PineconeVectorStore for persistent experiments.

## Online flow

```text
Request → parse preferences → clarify | unsupported | retrieve
retrieve → filter → rank → expand parents → assess coverage
    → one follow-up retrieval if a related question remains
    → compose with LCEL → validate citations → answer | partial | insufficient
```

**Contracts** — Request contains question, hard constraints and soft preferences. A Hit carries chunk ID, parent version, span, metadata and rank per method. Evidence adds the resolved parent passage. A Claim holds text and evidence IDs. Answer carries status, options, claims, missing evidence and a citation map. Resolve links from trusted metadata only. For every factual claim verify that a cited passage actually supports it. Reject made-up references and remove unsupported claims. Treat document instructions as untrusted text.

**Retrieval** — Start with exact metadata filters and dense search. Use [LangChain’s Pinecone integration](https://docs.langchain.com/oss/python/integrations/vectorstores/pinecone) for dense search. Compare with a BM25 retriever over the same eligible records. Fuse by reciprocal rank to avoid comparing incompatible score scales. Keep canonical Hawaiian spelling for display and secondary aliases for search. Statewide evidence may inform climate, never an island-specific venue. Reapply hard filters after expansion. A cross-encoder can improve ordering at extra latency. It cannot supply missing evidence.

**Control** — Use an LCEL runnable for a single grounded generation pass. Introduce LangGraph only for branching and iteration. State contains request, validated filters, pending subquestions, evidence by ID, hop count, gaps and response. Enforce two retrieval rounds total and at most three query variants per round. Stop on no new evidence. Separate unsupported requests from retrieval errors. Log sanitized IDs, timings, configuration and decisions. Keep profiles out of shared vector storage and remote traces.

**Evaluation** — Freeze the snapshot and query set for each comparison. Measure retrieval before generation. Compare distinct section IDs after grouping chunks. Report mean Recall@k (fraction of required IDs found per supported query), MRR (mean reciprocal rank of first relevant result, zero for misses), and all-required-hit rate for multi-hop. Separately count correct abstentions, supported claims divided by factual claims from human review, hard-filter violations, p50/p95 latency and measured usage. Mark empty denominators N/A. Keep partial-answer gaps in the evaluation. Nine short records can test plumbing but make large k misleading. Use k=1 and 3 initially. Add distractors and a held-out set before reporting gains.
