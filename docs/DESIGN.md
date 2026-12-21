# TripLens AI | Project design

**Implementation review · 20 December 2026**  
[Run locally](../README.md) · [Technology choices and rationale](DECISIONS.md) · [Issue history](ISSUES.md) · [Original architecture proposal](../ARCHITECTURE.md) · [Sample plan as PDF](../reports/TripLens-Hawaii-plan.pdf)

TripLens helps a traveler turn dates and a budget into an editable Hawaiʻi itinerary, or ask a travel question and inspect the passages behind the answer. It runs as a local browser app and a FastAPI service. Hawaiʻi Island, Maui and Oʻahu are the supported planning destinations.

**The main design decision is to separate planning from factual lookup.** Counting nights, allocating money and ordering days need predictable calculations. Answering which park contains both a hike and a restaurant needs evidence. The router sends these tasks down separate paths. A traveler can still build a plan when hosted inference is unavailable.

## A request from start to finish

> I’m planning a trip to Hawaii between 25 Dec and 31 Dec. My budget is $3,000.

1. The browser sends the question to `POST /ask`. With **All islands** selected, the island is null. The API checks the local source snapshot and validates the request.
2. The router recognizes a date range before the generic budget rule. For a request on 20 December 2026 it resolves both dates to 2026. The planner proposes Hawaiʻi Island and lets the traveler change it.
3. The date difference gives **6 nights**. Including both travel days gives **7 dated entries**. The planner schedules arrival, four available outings, a flexible day and departure when all four outings qualify.
4. The calculator treats the amount as a party total in USD. The gross daily average is $428.57. The daily allowance for local spending is much smaller because the other categories use most of the budget.

| Suggested category | Share | Cap | How to check it |
|---|---:|---:|---|
| Flights | 30% | $900 | Compare with the entire party’s fare |
| Lodging | 40% | $1,200 | $200 per night for six nights |
| Local costs | 20% | $600 | About $85.71 per day for seven days |
| Reserve | 10% | $300 | Keep available for unexpected costs |

The traveler can enter expense estimates to see the balance. These caps cannot establish whether holiday travel is affordable. Seasonal guidance helps with planning, and links lead to location-specific NWS forecasts. TripLens does not fetch forecasts, check availability, price bookings or guarantee suitable conditions.

[View the planner screenshot](../reports/trip-planner-preview.png)

## Components and data flow

```mermaid
flowchart TD
    Browser["Browser journal or API client"] --> API["FastAPI /ask"]
    File["Complete reviewed JSONL"] --> DB["SQLite revisions and active sections"]
    DB -->|eligible today| API
    API --> Router{"LangGraph plan"}
    Router -->|dates| Days["Calendar and budget calculations"]
    Notes["Reviewed outing notes"] --> Days
    Router -->|missing details or unsupported| Reply["Response with status and gaps"]
    Router -->|travel question| Pool["Filter sections by island, topic and park"]
    Pool --> Local["Local BM25"]
    Pool -->|hosted only| Dense["Pinecone dense retrieval"]
    Dense --> Fusion["Rank fusion and reranking"]
    Local -->|hosted| Fusion
    Local -->|offline| Assess["Check evidence"]
    Fusion --> Assess
    Assess -->|one linked lookup| Pool
    Assess --> Select["Extract sentences locally or select IDs with OpenAI"]
    Select --> Reply
    Days --> Reply
    Reply --> Journal["Citations or editable day cards"]
```

| Boundary | Responsibility |
|---|---|
| [Browser](../trip/index.html) | Display answers, sources and daily cards. Reorder outings with their notes, track tasks and estimates, save and print. History retains up to 30 entries. Saved plans and edits live in this browser. |
| [HTTP](../trip/api.py) | Serve the UI at `/`, report mode and active count at `/health`, expose `/docs`, synchronize local data and create request-scoped services. |
| [Storage](../trip/storage.py) | Validate sources, normalize text, preserve revisions and publish the eligible set transactionally. |
| [Orchestration](../trip/engine.py) | Infer intent, constrain candidates, execute the graph, validate evidence and assemble cited answers. Each question starts fresh. |
| [Calendar and money](../trip/budget.py) · [Itineraries](../trip/itinerary.py) | Resolve dates and amounts, apply island defaults, check outing sources and fill the calendar. Requests over 60 days require clarification. |
| [Evaluation](../trip/evaluate.py) | Run labeled cases with a fixed review clock and record evidence, route, gaps, calls, timings and failures. |

## Data ownership, cleaning and freshness

| Collection | Scope and authority |
|---|---|
| [Reviewed corpus](../corpus/hawaii.jsonl) | Nine English sections from eight National Park Service and National Weather Service pages in the reviewed snapshot. The publishers own the facts. The project maintainer controls admission and renewal in JSONL. Multiple sections can cite the same page. |
| [Planner notes](../trip/itinerary.py) | Eight supplemental park notes with source links and review dates. Maintained separately in code, checked for eligibility and outside the Pinecone namespace. |
| Research data (local only) | 5,000 experimental records from OpenStreetMap, Hawaiʻi DBEDT, Wikivoyage, NPS and NOAA. The audit found 3,390 URLs and 4,924 distinct normalized texts. Missing qualifying reviews kept this collection out of app answers. |

**Preparation.** The ingestion and cleaning notebooks explore parsing JSONL, stripping navigation and scripts from HTML, decoding entities and normalizing Unicode and whitespace. The app consumes already curated JSONL. It checks publisher and host pairs, normalizes text and uses section IDs for identity. A text digest detects content changes while the stored raw revision preserves metadata changes.

**Publication.** Replace the complete reviewed file atomically. SQLite retains historical versions and switches active records in a transaction. An omission removes an active section. A failed import rolls back. An explicit `approved: false` revokes eligibility. A retrieval timestamp cannot renew a review.

**Freshness contract.** Startup, changed file metadata and the first request on a new UTC date trigger synchronization. Reads check eligibility again. Review age must be strictly below the applicable limit. Missing, invalid or future reviews are quarantined.

| Policy | Review window |
|---|---:|
| OpenStreetMap restaurant experiment | 14 days |
| Other restaurant and dining | 30 days |
| Hiking, attractions, culture and related activities | 90 days |
| History, climate and travel season | 365 days |

This bounds the age of eligible reviews. Upstream changes depend on manual review and there is no guaranteed delay from a publisher update to publication in TripLens.

## Retrieval and answer design

**Chunk choice.** [Notebook 03](../notebooks/03_chunking.ipynb) compared whole sections, token-bounded recursive splitting and heading-aware splitting. In the research snapshot the median section had 45 tokens, the 95th percentile had 169 and 219 of 5,000 exceeded 200. Whole sections preserve context and simplify citations for the small reviewed collection. Longer future documents warrant a new comparison.

| Stage | Local default | Hosted option with `TRIPLENS_LIVE=1` |
|---|---|---|
| Eligibility | Filter before ranking | Same local constraints and validation of returned content |
| Retrieval | LangChain BM25, up to three hits | BM25 plus up to three Pinecone dense hits using `multilingual-e5-large`, 1,024 dimensions and cosine similarity |
| Ranking | BM25 order | Combine ranks by summing each list’s `1 / (60 + rank)` contribution per section. Rerank with `bge-reranker-v2-m3` and retain up to three. A reranker timeout keeps fused order. |
| Answer | Extract sentences from matched sections | LangChain structured output asks `gpt-4.1-mini` for sentence indices. The app resolves valid indices to local text and URLs. |

BM25 is reproducible without keys and useful for place names. Dense retrieval adds a way to match paraphrases. Rank fusion avoids comparing raw scores from different scales. The live sample is too small to establish an improvement.

**Index consistency.** The app reads the existing `triplens-learning` index. Each point combines section ID, cleaned text digest and the whole-section strategy. A fingerprint of the point set identifies the namespace. The adapter checks readiness, dimensions, metric and count, then checks returned hits against local evidence. Rebuild and verify a matching namespace separately when eligible content changes. Automated index promotion remains a proposal.

**Linked evidence.** For “Find a Big Island rainforest hike and a restaurant in the same national park,” the first lookup establishes the hike and named park. The second searches dining in that park on that island. The graph stops after two rounds or earlier if it cannot progress. A nearby restaurant alone cannot satisfy the relationship.

## Interface and trust boundaries

Send a JSON object such as `{"question":"How far is the walk to Waimoku Falls?","island":"maui"}`. The trimmed question must contain 1–800 characters. The optional island accepts `hawaii_island`, `maui`, `oahu`, null and the legacy empty selection. Unknown fields fail validation.

Responses include status, message, claims, route, rounds, gaps and trace, plus planning data when applicable. Claims carry source ID, text, URL and review date. The UI should show partial coverage, clarification and unsupported requests distinctly. HTTP 422 indicates invalid input. HTTP 503 indicates a service failure.

Keep the unauthenticated server on loopback. Keep credentials out of browser code, notebooks, logs and commits. Hosted retrieval can send queries and candidate passages to providers and incur costs. Synthetic trace export is a separate opt-in. Browser storage persists on the device and provides no cross-device synchronization.

## Evidence and release limits

The saved reports use **18 December 2026** as the review clock. These timings describe individual runs.

| Suite | Passed | Median | p95 | Interpretation |
|---|---:|---:|---:|---|
| [Offline](../reports/offline.json) | 15/15 | 3.11 ms | 89.22 ms | Ten development cases and five regressions |
| [Holdout](../reports/holdout.json) | 4/4 | 3.08 ms | 33.01 ms | Small separate synthetic set |
| [Hosted](../reports/live.json) | 0/3 | 2,794.40 ms | 2,901.27 ms | Expected evidence retrieved, all three answer calls rate-limited |

The [test suite](../tests/test_trip.py) passed 29 tests at this review. The reports check expected evidence, source support and gaps mechanically. They do not measure human judgments of relevance, trip quality or actual holiday costs. The planner has separate API and calendar tests.

**Next release checks** are to confirm credential rotation, recover hosted answer generation, test index changes and add recurring browser checks. See the [issue log](ISSUES.md) for closure criteria. The original proposal also describes experiments such as multiple index variants and automated snapshot promotion that are outside the running service.
