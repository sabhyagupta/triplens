# TripLens AI | Why we chose this stack

[Project overview](../README.md) · [Architecture and data flow](DESIGN.md) · [Issues and fixes](ISSUES.md) · [Evaluation reports](../reports/)

TripLens has two jobs. A traveler who enters December 25–31 and $3,000 expects seven dated entries and a budget that adds up. A traveler who asks for a hike and restaurant in the same national park expects evidence connecting both places. The first job depends on arithmetic. The second depends on finding and verifying sources. That distinction explains why the planner works offline and where a language model can help.

Decisions 1–10 describe the original Python design. Decisions 11–12 cover the browser edition and generative planner. See the [AI guide](AI.md) for the current request paths. Alternatives below illustrate trade-offs. Only comparisons with linked results describe measured outcomes.

## Original Python search and planning stack

| Job | Default path | Optional hosted path |
|---|---|---|
| Enter a trip and edit the plan | HTML, CSS, JavaScript and browser storage | Same interface |
| Validate and route a request | FastAPI, Pydantic and LangGraph | Same router |
| Calculate dates and spending | Python calendar arithmetic and Decimal | Same local calculations |
| Decide which sources qualify | Reviewed JSONL, SQLite and local eligibility checks | Same eligibility checks |
| Find passages | LangChain BM25 | BM25 plus Pinecone dense search, rank fusion and reranking |
| Produce cited answers | Extract source sentences locally | OpenAI selects sentence IDs through LangChain |
| Verify behavior | pytest, Ruff and local evaluation reports | Provider benchmark and separate opt-in LangSmith traces |

## 1. Keep itinerary calculations local

**Decision.** Use Python dates and decimal arithmetic for duration and spending. Build the schedule from reviewed outings, travel days and flexible slots. Route recognized date ranges to this code before checking for a generic budget question.

**Why.** The original Hawaii request exposed two distinct failures. The app asked for dates it had already received, then returned a daily average without an itinerary. A dedicated planner makes the requested output testable. December 25–31 has seven spending days and six hotel nights. Dividing a $1,200 lodging allowance by seven would understate the nightly cap by $28.57.

**Trade-off.** A free-form model could handle more phrasing and suggest a wider variety of activities. The current parser recognizes a limited range of expressions, and longer trips can exhaust the outing list. The 30/40/20/10 split is an editable planning assumption. A claim that $3,000 will cover the trip would require actual quotes.

**Revisit when** supported requests regularly fail to parse. A model could extract dates and amounts into validated fields while Python retains responsibility for arithmetic. Live weather and price decisions would require dated provider data.

[Budget parser](../trip/budget.py) · [Itinerary builder](../trip/itinerary.py) · [Regression tests](../tests/test_trip.py)

## 2. Use Python, Jupyter and uv for a shared learning and runtime environment

**Decision.** Explore each stage in Jupyter, move reusable behavior into Python modules and pin the dependency resolution with uv.

**Why.** The team can inspect a failed split or retrieval ranking in a cell, then exercise the same Python functions through the API and pytest. A second backend language would require maintaining another implementation or calling a separate service. The lockfile helps reproduce the imports used by the combined notebooks.

**Trade-off.** A running kernel can retain old variables and saved outputs. Earlier exercises appeared complete even when later cells were unfinished. Use a fresh kernel with live switches disabled for notebook checks. Treat the modules and tests as the reference for app behavior.

**Revisit when** notebook dependencies make deployment heavy. Build a smaller runtime environment and keep the learning tools in a separate development group.

[Notebook sequence](../notebooks/) · [Dependency groups](../pyproject.toml) · [Lockfile](../uv.lock)

## 3. Separate review authority from search storage

**Decision.** Keep the complete reviewed snapshot in JSONL. Use SQLite for revision history and active records. Derive the hosted search namespace from the eligible section IDs and text hashes.

**Why.** A reviewer can inspect a JSONL change in Git. SQLite can apply the complete update in one transaction and preserve the prior version if validation fails. A vector can remain searchable after a review expires, so the app checks local eligibility before trusting a result. This also explains why the 5,000-record research snapshot cannot simply replace the nine reviewed sections.

**Trade-off.** Three representations create coordination work. Removing a section can invalidate a hosted namespace even when the remaining records are unchanged. The maintainer must prepare a matching index. A single shared database with vector support could simplify publication, at the cost of operating that database.

**Revisit when** multiple editors need concurrent publication, or manual index replacement causes outages. Add a verified snapshot switch and rollback procedure before increasing the publishing frequency.

[Publication transaction](../trip/storage.py) · [Reviewed source file](../corpus/hawaii.jsonl) · [Issue history, D05–D08 and E06](ISSUES.md)

## 4. Retrieve whole sections before adding chunk complexity

**Decision.** Index each short reviewed section as a unit. Keep token-bounded and heading-aware splitting in the research notebook.

**Why.** The research audit found a median of 45 tokens and a 95th percentile of 169. Only 219 of 5,000 sections exceeded 200 tokens. Whole sections keep a trail heading near its distance and give citations a straightforward source identity. The splitting exercises also exposed token-limit overruns and ambiguous offsets in repeated text.

**Trade-off.** A long page with several unrelated attractions could dilute search matches. The research length distribution alone cannot establish retrieval quality for the reviewed collection.

**Revisit when** long documents enter the reviewed set. Compare whole sections and heading-aware chunks on the same queries. Measure required source coverage in the top three, duplicate parents and exact span recovery.

[Chunking experiment](../notebooks/03_chunking.ipynb) · [Measured split failures, C01–C05](ISSUES.md)

## 5. Start with BM25 and make Pinecone optional

**Decision.** Use LangChain’s BM25 retriever locally. For hosted searches add Pinecone with `multilingual-e5-large`, 1,024 dimensions and cosine similarity.

**Why.** BM25 provides a low-cost baseline for distinctive terms such as Waimoku. A dense embedding gives paraphrases another route to the same passage. Pinecone was the requested managed vector database and integrates with LangChain for embeddings, metadata filters and persistent search. The model and vector settings match the existing index. Changing the embedding model would require rebuilding compatible vectors.

**Trade-off.** For nine sections, local BM25 is easy to inspect and avoids provider calls. A local vector store could run dense experiments without a managed index, but the project would have to supply an embedding runtime and persistence strategy. Hosted search adds network dependencies, credential handling and potential charges. The multilingual model name alone establishes no Hawaiian-language quality guarantee.

**Revisit when** the corpus grows. Compare BM25 alone, dense alone and hybrid retrieval on the same eligible sections. Include paraphrases, diacritics, named landmarks and wrong-island distractors. Retain hosted search where it measurably improves coverage at acceptable latency and cost.

[Retrieval experiments](../notebooks/04_06_pinecone_retrieval.ipynb) · [Hosted adapter and filters](../trip/engine.py)

## 6. Combine rankings before paying for a second relevance check

**Decision.** In hosted mode, combine the two top-three lists using reciprocal rank fusion. Then rerank candidates with Pinecone’s `bge-reranker-v2-m3` and keep up to three.

**Why.** BM25 scores and cosine similarities have different scales. Fusion uses each passage’s position in each list. A passage ranked second in both lists earns `2/62`, more than a passage ranked first in just one list at `1/61`. The reranker then considers the question and each candidate together. The small candidate limit bounds the work per lookup.

**Trade-off.** Three results can miss evidence. Reranking cannot recover a passage absent from both lists. A reranker timeout keeps the fused order. The choice of three results and the fusion constant of 60 are starting settings.

**Revisit when** the evaluation set can distinguish fusion alone from fusion plus reranking. Compare complete evidence coverage, first relevant rank, tail latency and calls per answer.

[Ranking implementation](../trip/engine.py) · [Reranking exercises](../notebooks/07_08_reranking_rag.ipynb)

## 7. Use LangChain for integrations and LangGraph for dependent steps

**Decision.** Use LangChain’s document, retriever, prompt and structured-output components. Use LangGraph to manage explicit state and conditional transitions. Keep island matching, source eligibility and stopping rules in project code.

**Why.** Built-in integrations reduce the amount of provider-specific plumbing. A single prompt chain works for sentence selection. A question about a restaurant in the same park as a hike needs a second query whose constraint comes from the first result. LangGraph exposes that dependency in the trace and lets tests inspect how many rounds occurred.

**Trade-off.** A plain Python function would be simpler for one lookup. The graph adds state and dependency maintenance. The current two-round ceiling limits cost and prevents repeated searches, but excludes longer chains of dependencies. The LangChain Community BM25 import also emits a deprecation warning.

**Revisit when** a supported use case needs more than two rounds. Define a test for the missing relationship and a cost limit before extending the graph. Test a replacement BM25 integration against the current rankings before migrating.

[Graph and services](../trip/engine.py) · [Multi-hop exercises](../notebooks/09_10_langgraph_multihop.ipynb)

## 8. Use sentence IDs for hosted factual answers

**Decision.** The hosted LangChain prompt asks `gpt-4.1-mini` for integer sentence IDs. The app resolves them to local source text, URLs and review dates. Local mode selects passages directly.

**Why.** A real citation ID can accompany an invented claim. Selecting from supplied sentences limits what can enter the answer. The configured model supports the structured response used here. There is no comparative model benchmark behind the choice of this particular model.

**Trade-off.** Extracted sentences can feel abrupt or omit context. A valid quotation can still be irrelevant. The hosted path sends questions and evidence to external services. In the saved live run, expected passages were found for all three questions, but rate limits blocked every answer.

**Revisit when** hosted generation is reliable enough to compare with local extraction. Ask reviewers to score relevance, completeness and whether each passage supports the claim. Record failures separately from abstentions.

[Answer validation](../trip/engine.py) · [Live results](../reports/live.json)

## 9. Serve a browser journal and API from one application

**Decision.** Use FastAPI with Pydantic request validation, served by Uvicorn. Deliver the journal as HTML, CSS and JavaScript with browser storage and print support.

**Why.** One typed endpoint serves both the journal and API clients. The empty island selector once produced HTTP 422 before planning began. Normalizing that value at the API boundary protects older browser tabs too. Browser storage preserves edits without requiring a user account, and printing lets travelers take a plan offline.

**Trade-off.** A single page avoids a separate frontend build but concentrates interface logic in one file. Local storage is device-specific. Anyone with access to that browser profile may see saved plans. The service is designed for loopback use.

**Revisit when** users need shared trips, cross-device synchronization or public deployment. Define authentication, per-trip access control and retention before moving personal itineraries to server storage.

[API contract](../trip/api.py) · [Journal interface](../trip/index.html) · [Example itinerary](../reports/TripLens-Hawaii-plan.pdf)

## 10. Evaluate each stage separately

**Decision.** Use pytest for behavioral tests, Ruff for linting and JSON reports for labeled evaluation. Keep LangSmith trace export optional and limited to selected synthetic metadata.

**Why.** A single answer score cannot distinguish bad retrieval from failed generation. Stored evidence IDs, rounds, gaps and provider call counts let a reviewer locate the failing stage. For example, the linked live case found both required sources before the chat call failed.

**Trade-off.** The saved [development and regression run](../reports/offline.json) passed 15/15, the [holdout](../reports/holdout.json) passed 4/4 and the [live run](../reports/live.json) passed 0/3. These small suites establish behavior on specific examples. They cannot establish production reliability, prove a model is superior or assess whether travelers enjoyed a plan.

**Revisit when** adding destinations or providers. Expand the held-out questions, add human review and repeat browser tests for saved edits and print output. Compare alternatives on the same snapshot before changing the default path.

[Evaluation code](../trip/evaluate.py) · [Automated tests](../tests/test_trip.py) · [Outstanding issues](ISSUES.md)

## 11. Publish a browser edition on GitHub Pages

**Decision.** Build a separate JavaScript planner from the shared UI, reviewed travel data, date patterns and model contracts. Publish only the generated HTML, planner script and Pages marker.

**Why.** A traveler can try the journal from a link without an account or a running Python service. Browser storage keeps edits on the device. On-device inference can add personalized advice without putting a provider key in a public file.

**Trade-off.** Static hosting cannot run the Python graph. The editions have different ranking code and can disagree on ambiguous phrasing. The local model also depends on browser and device support. A hosted API could provide more uniform behavior but would require access controls and a budget.

**Revisit when** new features repeatedly diverge. Compare both editions on the same date, location, budget and citation fixtures. Check mobile layout and persistence after publishing.

[Browser planner](../pages/planner.js) · [Static build](../pages/build.py) · [Browser tests](../pages/test.cjs)

## 12. Limit generation to reviewed outings

**Decision.** Ask the model to interpret the trip, then give it a short list of eligible records. Let it choose an order and write brief suggestions. The app supplies the calendar, arithmetic and source links.

**Why.** A request for gentle cultural walks contains a preference that keyword parsing may miss. The model can translate that preference into a search and suggest pacing. Source IDs let the planner verify that each selected outing belongs to the retrieved set.

**Trade-off.** The catalog limits variety. An allowed ID can still accompany misleading advice. The app labels generated suggestions and rejects duplicate or unknown stops. A free-form itinerary would make dates, evidence and totals harder to check.

**Revisit when** reviewers can compare model suggestions against standard plans on the same requests. Evaluate unsupported statements, date and budget preservation, useful personalization, latency and fallback frequency separately.

[Model contracts](../trip/ai_schema.py) · [Python agent](../trip/agent.py) · [AI tests](../tests/test_agent.py)
