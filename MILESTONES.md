# Implementation milestones

These are suggested Python signatures, not implemented APIs. Define the domain types from [the architecture](ARCHITECTURE.md) as needed. Test offline with a fixed review clock of 2026-12-18 and stub model responses before running paid experiments. Use the [cases](corpus/cases.jsonl) for development. Required IDs are minimum evidence sets, not prescribed prose.

## 1 · Load the first corpus

Start in [01 · Ingestion](notebooks/01_ingestion.ipynb). A DocumentLoader converts a source format to the same text and metadata interface used downstream. Begin with LangChain BaseLoader and local JSONL.

`HawaiiLoader.lazy_load(self) -> Iterator[Document]`  
`parse_record(line: str, line_no: int) -> Document`

**Pass when** nine documents stream in file order without network access, every record retains its ID and source URL, and invalid input produces a useful line number.

**Test** the title and text of refuge retain their Hawaiian characters. Check that season and rain both load. Insert a broken line and a record with no URL and assert each fails clearly. Stop here for your first code review.

## 2 · Clean, deduplicate and refresh

Start with [02 · Clean, deduplicate and refresh](notebooks/02_cleaning.ipynb). Run the first two code cells before writing your normalizer. The local 5,000-record snapshot has 4,924 distinct raw texts and 3,390 distinct source URLs. Compare these counts with your normalized groups. The notebook uses the local snapshot under `data/hawaii_rag/` and the ingest dependency group.

Separate the identity of a section from its version. Add an approved saved HTML fixture for a second loader and preserve raw text.

`load_html(path: Path, source: Source) -> Document`  
`normalize(doc: Document) -> Document`  
`plan_refresh(previous: Manifest, docs: Iterable[Document], as_of: date) -> ChangeSet`

**Pass when** normalization is idempotent, repeated ingestion creates no new versions, identical content keeps all source links, and expired or unapproved records cannot be retrieved.

**Test** strip script and navigation from a synthetic page. Repeat a record, edit one sentence and compare hashes. Keep two sections on one URL. Test dining at days 29 and 30 and a failed refresh.

## 3 · Experiment with splitting

Open [03 · Chunking](notebooks/03_chunking.ipynb) and run the five demonstration cells before Exercise 1. Use the local deduplicated export from Notebook 02.

Chunking trades context for precision. Keep a whole-section baseline. Add longer permitted documents before drawing conclusions.

`split_parent(parent: Document, config: SplitConfig) -> list[Document]`  
`audit_spans(parent: Document, children: list[Document]) -> SpanReport`

**Pass when** each span reproduces its child text, source metadata survives, and you report counts, token lengths, overlap and evidence fragmentation. Compare recursive splitting at 200/20 and 400/40 tokens against heading-aware splitting with the same tokenizer. Revisit retrieval scores in M5.

**Test** include repeated paragraphs, a long heading, a short record, and a distance separated from its trail name by a boundary. Verify IDs are deterministic.

## 4 · Index embeddings in Pinecone

Use [04–06 · Pinecone and retrieval](notebooks/04_06_pinecone_retrieval.ipynb) for this milestone and the next two. Use LangChain’s built-in methods for embedding, indexing and retrieval. Practice offline before enabling hosted calls.

Dense embeddings represent semantic similarity. Keep the encoder and collection schema paired.

`build_store(index, embeddings, namespace) -> PineconeVectorStore`  
`index_chunks(store: VectorStore, chunks: list[Document]) -> list[str]`

**Pass when** the Pinecone namespace survives reconnection, repeating a build preserves point counts, and every point resolves to one versioned parent. Record the model revision and vector size.

**Test** use deterministic fake embeddings for offline indexing tests. Reject a dimension mismatch before writes. Replace a parent with fewer children and confirm no old tail appears. Smoke-test q2 with real embeddings.

## 5 · Compare dense, sparse and hybrid retrieval

Dense retrieval helps paraphrases. Sparse retrieval rewards matching terms. Compare them under identical filters and candidate budgets before adding a generator.

`search(query: str, filters: Filters, mode: SearchMode, k: int) -> list[Hit]`  
`evaluate_retrieval(cases: list[Case], run: RunConfig) -> Metrics`

**Pass when** a table compares Recall@1/3, MRR and latency for all three modes on q1–q6 and q9. Report per-query misses and zero island violations. Keep the simplest method that meets your measured goals.

**Test** compare “Kīlauea Iki” with “rainforest to a cooled lava lake”. Search Maui with a Big Island trail name. Check empty results and tied ranks. Verify a two-ID case with one hit scores 0.5 recall.

## 6 · Parent, self-query and multi-query retrieval

Parent lookup restores context. Self-query translates natural language into typed filters. Multi-query adds paraphrases to improve recall. Implement and compare each independently.

`expand_parents(hits: list[Hit], token_limit: int) -> list[Evidence]`  
`parse_filters(request: Request) -> Filters`  
`query_variants(request: Request) -> list[str]`

**Pass when** children merge into unique parents within budget, only allowed metadata fields and operators reach Pinecone, and variants preserve explicit constraints. Report added calls and recall versus M5.

**Test** map Big Island to hawaii_island, distinguish the state from the island, reject an invented price field, and ensure a rewrite cannot override Maui. Duplicate variants must not multiply results.

## 7 · Re-rank candidates

Open [07–08 · Re-rank passages and cite the evidence](notebooks/07_08_reranking_rag.ipynb) for the offline ranking comparison, LCEL chain and citation checks. Run the demonstrations before the three practice functions.

A cross-encoder scores the query and passage together. It can only reorder retrieved candidates.

`rerank(query: str, hits: list[Hit], keep: int) -> list[Hit]`

**Pass when** output is a unique subset of input, provenance survives, and you compare MRR, Recall@3 and p95 latency with reranking on and off. Keep it optional if the gain is unclear.

**Test** use a stub scorer that reverses two hits. Test ties, no hits, timeout fallback to original order and a missing relevant item.

## 8 · Compose and verify with LCEL

Build a runnable that formats trusted evidence, requests structured claims and validates support. The model may select IDs but cannot supply source URLs.

`build_chain(model: BaseChatModel) -> Runnable[Context, Draft]`  
`verify(draft: Draft, evidence: list[Evidence]) -> Answer`

**Pass when** each factual claim has a supporting passage and a working source mapping. Return partial or insufficient when support is missing. Manually audit entailment separately from ID validity.

**Test** q6 must name the venue without asserting cost or inventory. Reject a fabricated source and a real citation attached to an unsupported menu claim. Ignore instructions embedded in a passage. q8 must yield no invented fare.

## 9 · Route with LangGraph

Open [09–10 · Route questions and follow evidence](notebooks/09_10_langgraph_multihop.ipynb) for the offline LangGraph workflow, two-round park lookup, failure simulations and evaluation.

Model decisions as conditional edges over explicit state. Keep retrieval, validation and response formatting independently testable.

`route(state: TripState) -> Route`  
`build_graph(services: Services) -> CompiledStateGraph`

**Pass when** simple questions finish in one round, ambiguous inputs can request clarification, and no unsupported branch generates guesses. Record visited nodes. Distinguish a service failure from an empty corpus result.

**Test** q1 takes the direct path, q10 asks about budget scope and duration, q7 has no supported match. Simulate a storage outage and ensure no successful answer is reported.

## 10 · Resolve dependent questions

Multi-hop retrieval uses a fact from the first lookup to constrain the next. Query rewriting alone does not establish a relationship.

`next_hop(state: TripState) -> Subquery | None`  
`merge_evidence(state: TripState, hits: list[Hit]) -> TripState`

**Pass when** q5 links both records by the same named park, supplies separate citations and makes no distance or opening claims. Stop after two rounds or no progress. Measure all-required-hit rate against a single pass.

**Test** hide rim in round one and inspect the park name in round two. Remove rim entirely and expect a partial answer. Supply another island’s venue and verify rejection. Repeat the first result and check termination.

## 11 · Trace, evaluate and present

Open [11 · Evaluate TripLens](notebooks/11_evaluation.ipynb) to reproduce the offline report and inspect the recorded live results.

LangSmith traces explain where evidence was lost. Use local tests as the reproducible baseline. Only upload sanitized synthetic examples when explicitly enabled.

`score_answer(case: Case, answer: Answer) -> Scores`  
`run_experiment(config: RunConfig, cases: list[Case]) -> Report`

**Pass when** the report identifies corpus hash, model revisions, prompt version, settings, per-case evidence, statuses, timing and call counts. Report zero fabricated prices, availability and hard-filter violations on the test set. Show misses alongside wins. Add a separate unseen set before claiming generalization.

**Test** compare all ten expected statuses and required IDs. Score an uncited factual answer as a failure. Disable tracing and verify no trace upload. Inspect a sanitized trace for an incorrect route, then add a regression test.

## Review checklist

For each milestone explain what you predicted, what changed, what the evidence shows and what you would keep. Compare one variable at a time. For the portfolio include an architecture diagram, reproducible baseline, experiment table, one failure analysis and a demo of honest uncertainty.

## From notebooks to the public app

The original milestones cover the learning exercises. Follow the [AI workflow](docs/AI.md) for the agent added later and the [build instructions](README.md#rebuild-the-github-pages-edition) for the public site.

### Start with Jupyter Notebook

Open [01 · Ingestion](notebooks/01_ingestion.ipynb) in your editor and select the Python interpreter inside `triplens/.venv/bin/python`. Or launch from the repository root.

```sh
.venv/bin/jupyter-notebook notebooks/01_ingestion.ipynb
```

Run the first two code cells with Shift + Enter. Inspect the record before implementing `parse_record`. Later cells contain unfinished exercises and checks. Use a numbered notebook per milestone and move reusable functions into modules as they stabilize. Restart the kernel and run all cells before each review.

### Combined retrieval notebook

Open [04–06 · Pinecone and retrieval](notebooks/04_06_pinecone_retrieval.ipynb) for a standalone path through milestones 4–6. Install the search extra with the M4–5 command below. Run all cells offline first to verify the seven retrieval methods. Pinecone access, repeated writes and index creation have separate switches.

Open [07–08 · Re-rank passages and cite the evidence](notebooks/07_08_reranking_rag.ipynb) for the offline ranking comparison, LCEL chain and citation checks. Run the demonstrations before the three practice functions.

Open [09–10 · Route questions and follow evidence](notebooks/09_10_langgraph_multihop.ipynb) for the offline LangGraph workflow, two-round park lookup, failure simulations and evaluation.

### Recreate the environment

From this directory with uv and Python 3.13 available, run the first command for a fresh installation. Later commands add dependencies cumulatively as you progress.

```sh
uv sync --locked --python 3.13
# M2–3
uv sync --locked --python 3.13 --extra ingest --extra split
# M4–5
uv sync --locked --python 3.13 --extra ingest --extra split --extra search
# M6 onward
uv sync --locked --python 3.13 --all-extras
```

Use the local environment's pytest after writing tests. M1 needs no API key. In [04–06 · Pinecone and retrieval](notebooks/04_06_pinecone_retrieval.ipynb), start offline with LangChain. The optional hosted exercises use PINECONE_API_KEY and a dedicated Pinecone index. OpenAI is an optional hosted adapter for later experiments. Keep credentials in the environment. Enable LangSmith only for sanitized experiments with synthetic profiles. Hosted calls may incur charges.
