# TripLens AI | Development issues and fixes

[Project design](DESIGN.md) · [Setup](../README.md) · [Tests](../tests/test_trip.py) · [Milestones](../MILESTONES.md)

**Reviewed 20 December 2026.** This retrospective reconstructs issues from development discussions, notebook checks, code, tests and saved reports. It groups repeated attempts by underlying problem. Earlier notebook versions and temporary browser scripts are incomplete, so some entries describe observations without a reproducible original failure.

**Fixed** means a change exists in the project. **Mitigated** means a guard or workaround limits the problem. **Open** means follow-up is required. The last column gives a check to run or a recorded result. This review reran Python tests, lint and browser logic tests offline. Provider and Chrome observations come from earlier runs.

## Why the Hawaii request seemed to do nothing

> i sm plsnning st trip to Hawaii, between 25 dec to 31 dec my budget is 3000$

Three separate problems affected this request. The browser could send an invalid island value, the router could ask for a duration already present, and the calculator could return a daily number without a trip. Fixing the first problem only made the second visible. The acceptance test now checks **seven actual day entries**, including both endpoints, plus the spending plan and weather guidance.

See P01–P07 below for the individual changes. The exact typo-filled request is preserved in [the API and budget tests](../tests/test_trip.py).

## 1 · Ingestion, cleaning and eligibility

[01 ingestion](../notebooks/01_ingestion.ipynb) · [01b audit](../notebooks/01b_corpus_audit.ipynb) · [02 cleaning](../notebooks/02_cleaning.ipynb) · [Storage implementation](../trip/storage.py)

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| D01 · Fixed | Counting URLs as documents collapsed distinct sections. Duplicate text also inflated counts. | Separate section identity, URL and normalized digest. The 5,000 records yielded 3,390 URLs and 4,924 distinct texts. Retain source mappings. |
| D02 · Fixed | Malformed records, blank content and missing provenance made some rows unusable. | Validate parsing and source identity. Check malformed fixtures and confirm ineligible rows cannot become active. |
| D03 · Fixed | Markup, entities, repeated whitespace and different Unicode representations affected text comparisons. | Clean HTML during preparation and normalize NFC and paragraph whitespace. Compare equivalent Hawaiian text and preserve paragraph breaks. |
| D04 · Fixed | Notebook 02 exported cleaned data while three later exercises still raised `NotImplementedError`. | Implemented `review_date`, `status` and `plan_refresh`. Run their assertions through the end of the notebook. |
| D05 · Mitigated | Download dates looked recent even when review dates were absent. All 5,000 research records lacked qualifying reviews. | Accept `reviewed_at` or legacy `reviewed`. Quarantine missing, invalid and future reviews. Use the small reviewed corpus until more records are checked. |
| D06 · Fixed | A stale section could survive a deadline or disappear from a file without being removed from results. | Check age at read time and publish complete snapshots. Test dining at ages 29 and 30 days. Removing the restaurant changes a linked answer to partial. |
| D07 · Fixed | A failed refresh risked leaving a partially updated active set. | Keep raw revisions and active IDs in one SQLite transaction. See `test_expiry_and_rollback` for the failed-import check. |
| D08 · Open | Local synchronization cannot discover changes on publisher websites. | Assign review responsibility before expanding coverage. Verify a publisher change through review, local replacement, expiration and hosted reindexing. |

## 2 · Chunking and parent reconstruction

[03 chunking and span checks](../notebooks/03_chunking.ipynb)

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| C01 · Fixed | Recursive splitting exceeded token limits because fragments can tokenize differently when combined. | `bounded_preview` remeasures and shrinks oversize passages. Compare the measurements below. |
| C02 · Fixed | Searching for the next chunk with a single forward `find` could select the wrong repeated passage. Individual substrings matched while coverage failed. | `locate_parts` considers alternate matches and seeks complete coverage with overlap close to the target. The failing repeated-text fixture had 200 missed non-whitespace characters and 226 overlapping characters. |
| C03 · Fixed | Exact token overlap failed on the Lanai Airport example after whitespace trimming changed token boundaries. | Keep the size ceiling strict. Treat overlap as a target and check actual source spans. |
| C04 · Fixed | The audit counted the space in “abc def” as lost content. Searching again also hid bad offsets. | `audit_spans` validates stored offsets against the parent, counts uncovered non-whitespace and measures duplicate coverage. Check split words, overlapping spans and invalid metadata. |
| C05 · Fixed | A heading-aware exercise was unfinished. Small recursive chunks separated the Example Trail heading from its distance. | Preserve headings with their sections when they fit and split oversized sections with offsets. Check the synthetic trail at all three sizes and compare stable child IDs across runs. |

| Target / overlap in tokens | Original maximum | Original oversize count | Bounded chunk count |
|---|---:|---:|---:|
| 64 / 6 | 66 | 143 | 7,715 |
| 200 / 20 | 201 | 8 | 5,205 |
| 400 / 40 | 400 | 0 | 4,973 |

The bounded runs covered all non-whitespace content in the recorded audit. This measures preservation of text. Choosing the best retrieval strategy still requires question-level evaluation.

## 3 · Environment, credentials and Pinecone

The switch from Qdrant to Pinecone was a user design choice. [Notebook 04–06](../notebooks/04_06_pinecone_retrieval.ipynb) combines persistence and retrieval exercises using LangChain integrations.

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| E01 · Mitigated | Restricted cache access and different package versions interrupted environment setup. | Use the project’s locked uv environment and its Python kernel. Check imports from a fresh kernel before diagnosing notebook logic. |
| E02 · Open | A Pinecone credential was pasted into chat. Hiding a local file cannot undo disclosure. | The project ignores `.env`. Revoke the exposed key, replace it locally and confirm the old credential is disabled in Pinecone. Rotation remains unconfirmed. |
| E03 · Fixed | An empty OpenAI setting and then a rejected credential produced authentication failures. | After configuration was corrected, a read-only model lookup returned HTTP 200. This check established authentication at that time. See A05 for generation failures. |
| E04 · Fixed | `repeat_and_reopen` wrote once, reused an existing connection and returned a list. Later code failed on `as_retriever`. | Repeat the same IDs, reconnect to the namespace and return the vector store. Check count and fetched parent/hash metadata after propagation. A read of nine existing points alone cannot verify repeated writes. |
| E05 · Fixed | An undefined `INDEX_NAME` conflicted with the configured `INDEX`. Immediate statistics could lag writes. | Use the configured index consistently and wait for expected records before persistence assertions. Keep creation and writes explicitly gated. |
| E06 · Mitigated | Shortened or expired parents could leave old vectors searchable. | Use a content-specific namespace and check schema, count and returned points. The app reads only. A maintainer still needs to build matching snapshots. |
| E07 · Mitigated | Fixes appeared to disappear after saves. A stale editor copy was suspected but never confirmed. | Consolidated 04–06 into one active notebook. Earlier copies are archived locally. Reopen the active path and verify from a clean kernel. |

## 4 · Retrieval experiments

[Combined retrieval exercises](../notebooks/04_06_pinecone_retrieval.ipynb) · [Runtime search](../trip/engine.py)

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| R01 · Fixed | Dense retrieval was incomplete. Passing a Pinecone filter dictionary to the in-memory store raised `dict object is not callable`. | Use a local predicate or a hosted metadata filter as appropriate. Exercise both unfiltered and island-specific queries. |
| R02 · Fixed | BM25 returned an empty pool when an unspecified island was treated as a literal filter. | Apply constraints only when supplied. Compare an unrestricted query with an island restriction and an empty candidate set. |
| R03 · Fixed | Hybrid search mixed incompatible result types and repeated parents. | Normalize ranked document lists, combine by reciprocal rank and deduplicate by parent. Check that repeated hits contribute to one result. |
| R04 · Fixed | Evaluation returned a dictionary where callers expected three values and credited ranks beyond three. | Align the exercise return contract and apply the top-three cutoff before scoring. Test a relevant document in fourth place. |
| R05 · Fixed | Parent retrieval failed on an unavailable import and undefined child store and parent splitter. | Use compatible LangChain imports and construct dependencies before invoking the retriever. Check that child matches resolve to their parent within the context budget. |
| R06 · Fixed | Self-query lacked a query constructor and filter definitions. Combining Maui and Big Island could create contradictory constraints. | Validate allowed fields, operations and values. Respect explicit filters in the exercise. The app separately rejects conflicting location requests. |
| R07 · Fixed | Multi-query repeated the filter error and introduced duplicates or lost the original question. | Preserve the original query, reuse filter handling and deduplicate. Use predictable offline query variants for checks. |
| R08 · Open | Fake vectors and scripted responses can pass wiring tests without establishing semantic quality. | Compare retrievers on a larger reviewed labeled set before promoting experimental methods such as MMR, self-query or multi-query. |

## 5 · Reranking, citations and hosted services

[07–08 reranking and RAG](../notebooks/07_08_reranking_rag.ipynb) · [Hosted report](../reports/live.json)

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| A01 · Fixed | `my_rerank` referenced an undefined `fn` copied from test code. The offline overlap score could also be mistaken for trained inference. | Separate exercise scoring from the test harness. The hosted adapter uses Pinecone’s trained reranker. Check the provider call counts separately. |
| A02 · Fixed | The draft prompt was missing and a fake chat model lacked the structured-output method. | Use a compatible prompt and parser in the demonstration. Check the hosted chain’s typed sentence selection separately. |
| A03 · Fixed | Drafts used different field names and statuses from the validator. A real document ID could accompany an invented menu claim. | Align the exercise schema and verify source text. The runtime resolves selected indices against local sentences. Check unsupported statements and out-of-range selections. |
| A04 · Mitigated | Passage instructions or missing provenance could undermine citations. | Treat passages as data, check text and source identity and build URLs locally. Test altered evidence. A valid quotation can still be irrelevant. |
| A05 · Open | All three live answers failed with `OpenAIRateLimitError` despite successful retrieval. The underlying account or throughput limit is unknown. | Check provider limits and available quota. Once authorized for new charges, rerun q2, q5 and q6. Require correct status, evidence and gaps for all three. |
| A06 · Mitigated | The live cell lacked an `os` import. Saved output could reflect a different flag value. | The import was corrected. Notebook 07–08 now defaults to `LIVE_CHAT = False`. Inspect live switches before running all cells. |
| A07 · Open | Importing LangChain Community’s BM25 retriever emits a deprecation warning. | Evaluate a maintained replacement against the same rankings, filters and regression cases before changing the dependency. |

The saved live run made four BM25, four dense, four reranking and three chat calls. The linked query needed two retrieval rounds.

| Case | Retrieved IDs | Expected behavior | Observed answer |
|---|---|---|---|
| q2 | `falls` | Answer the waterfall question | Rate-limited |
| q5 | `crater`, `rim` | Link a hike and dining in the same park | Rate-limited |
| q6 | `rim` | Give partial evidence and disclose missing details | Rate-limited |

Zero unsupported claims in this run is inconclusive because no answers completed.

## 6 · Graph routing and evaluation

[09–10 graph](../notebooks/09_10_langgraph_multihop.ipynb) · [11 evaluation](../notebooks/11_evaluation.ipynb) · [Regression questions](../corpus/regression.jsonl)

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| G01 · Fixed | The first ten cases passed while a Lānaʻi request could receive a restaurant on another island. A named landmark could also conflict with Maui. | Add location normalization and conflict checks. Both `lanai` and `conflict` require insufficient evidence. |
| G02 · Fixed | A trail description was used for current opening status and a restaurant description for wheelchair access. | Return partial answers with explicit missing fields. Check `open` and `access`. |
| G03 · Fixed | “Same national park” bypassed the linked route. A shared island alone was too broad. | Recognize both phrasings and use the named park from the first result. Verify `linked` returns two sources in two rounds. Remove dining and expect a partial result. |
| G04 · Mitigated | Broad matching added unrelated climate citations and could repeat evidence. | Constrain topics, deduplicate evidence and stop on no progress or after two rounds. Check extra IDs as well as missing IDs. Rule-based wording coverage remains limited. |
| G05 · Fixed | A service outage could look like a legitimate lack of evidence. | Separate provider errors from an empty pool. The API returns 503 for service failure. A reranker timeout can retain fused ranking. See `test_citation_and_failure` and `test_hosted_mock`. |
| G06 · Mitigated | Passing development examples overstated coverage. Standalone notebook logic could diverge from the app. | Extract reusable Python modules, keep five regression questions and four separate holdout questions. The small synthetic suites still need broader human review. |
| G07 · Open | Trace export has privacy implications and the external path has limited verification. | Keep tracing off by default. Test opt-in export with synthetic metadata only and inspect the destination before wider use. |

## 7 · Planner, API and browser

[API](../trip/api.py) · [Budget parser](../trip/budget.py) · [Itinerary](../trip/itinerary.py) · [Browser UI](../trip/index.html)

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| P01 · Fixed | **All islands** sent an empty string and FastAPI rejected it with HTTP 422 before routing. | The browser sends null and the server normalizes the legacy empty string. `test_all_islands_text_input` covers both and rejects a bogus island. |
| P02 · Fixed | The typo-filled Hawaii question triggered a generic budget clarification despite having dates. | Route recognized dates first and accept both `3000$` and `$3,000`. The original wording now has a regression test. |
| P03 · Fixed | The amount parser could capture the year 2026 or the day 2 beside a dollar sign. | Remove date spans before interpreting money. Test explicit years, cross-year dates, party scope, conflicting amounts and per-night inputs. |
| P04 · Fixed | The calculator returned $428.57 per day and stopped. The traveler wanted a plan matching the duration. | Build a dated itinerary. Check seven days, six nights, both endpoints, a spending split and zero hosted searches for the December example. |
| P05 · Mitigated | A daily average gave little guidance about lodging, flights or weather suitability. | Show category caps, a balance calculator, seasonal advice and local forecast links. Live fares, lodging availability and forecasts remain outside the implementation. |
| P06 · Fixed | Adding the itinerary branch exposed missing URL metadata in notebook documents and caused `KeyError`. | Preserve source metadata when adapting documents. Check that itinerary claims carry review dates and links. |
| P07 · Mitigated | A small set of outings could leave dates empty or imply new recommendations every day. | Fill remaining dates with flexible days. Test each supported island, date-only requests and the 60-day limit. Fresh sources are still needed for more variety. |
| P08 · Fixed | The first sample used “dine,” which missed the dining topic. | Reword the sample with “restaurant.” Verify the sample triggers two lookups. Synonym coverage remains a broader routing limitation. |
| P09 · Fixed | Text-heavy results were hard to scan or revise. | Introduced a journal with day navigation, movable outings, notes, checklist, editable costs and print layout. Verify notes follow moved outings and fixed travel days stay in place. |
| P10 · Fixed | A duplicate shuffle identifier interfered with a control and an SVG overflowed narrow screens. | Corrected the identifiers and responsive sizing. Manual browser checks covered widths from 320 to 1,366 pixels. |
| P11 · Mitigated | Local server restrictions and Node 16 compatibility interrupted browser testing. | Used an approved loopback server and compatible temporary Playwright setup. Browser checks remain manual until a repeatable suite is added. |
| P12 · Open | Saved trips and notes depend on one browser profile. | Explain local persistence to users. Test save, reload, history eviction and PDF export. Account sync would require a separate design. |

## 8 · Public deployment and generative planning

| ID · State | Symptom and cause | Change and verification |
|---|---|---|
| B01 · Fixed | The original page called FastAPI endpoints that static hosting cannot serve. | A separate browser build handles requests locally. Chrome checks covered the sample, editing, saving, reopening and two-source answers without API calls. |
| B02 · Fixed | The browser returned unrelated summit evidence for a statewide climate question. | Restrict climate sources by geography. The browser check for q3 requires exactly the season and rain sections. |
| B03 · Fixed | “Jan 26-jan31” triggered clarification because the date parser required a space. | Shared patterns now accept compact dates. Verify January 26–31 gives six days, five nights and $666.67 gross per day for $4,000. |
| B04 · Mitigated | The real browser model availability check stalled in headless Chrome. | The UI stops waiting after ten seconds and keeps the standard planner usable. Test a genuine on-device generation on supported hardware. |
| B05 · Open | The OpenAI itinerary check returned HTTP 429 on the first call. This is separate from the earlier factual benchmark. | The agent can fall back to standard planning. Confirm provider capacity and obtain a successful authorized run before reporting live model quality. |
| B06 · Mitigated | Simulated drafts can select another island, a filtered hike or an invented price. | Validate IDs and screen generated advice. Automated rejection checks pass. Human review is still needed for plausible unsupported prose. |

The register contains **60 issues** across both editions. **39 are fixed, 13 mitigated and 8 open.** B06 is a regression scenario. B04 and B05 describe observed provider checks.

## Verification and follow-up

From the project root with dependencies installed, run the local checks below.

```sh
.venv/bin/python -m pytest -q tests
.venv/bin/ruff check trip pages tests
.venv/bin/python -m pages.build
node pages/test.cjs
```

This review reproduced **38 passing Python tests** and **clean lint**, with the A07 warning during pytest. The [offline](../reports/offline.json), [holdout](../reports/holdout.json) and [live](../reports/live.json) figures come from saved runs. The following optional offline commands regenerate the first two reports and replace their timings.

```sh
.venv/bin/python -m trip.evaluate
.venv/bin/python -m trip.evaluate --holdout
```

**Priorities**

1. Confirm revocation and replacement of the disclosed Pinecone credential (E02). Review live notebook switches (A06).
2. Resolve the hosted rate limit and repeat the bounded live evaluation with authorization (A05).
3. Exercise the full refresh and index replacement process with an expired and a removed record (D08, E06).
4. Add browser regression tests for the original Hawaii request, edits, saved trips and print output (P01–P12).
5. Expand reviewed coverage, evaluate natural paraphrases and plan the BM25 dependency migration (D05, R08, G04, A07).
