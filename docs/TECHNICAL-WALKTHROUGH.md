# TripLens AI | Technical walkthrough and interview guide

[Open TripLens](https://sabhyagupta.github.io/triplens/) · [Watch the demo](../reports/TripLens-Demo.mp4) · [Project handbook](TripLens-Handbook.pdf) · [Two-minute explanation](#12-two-minute-interview-explanation)

## 1. The problem

A traveler asks, “Can I spend six days in Hawaiʻi on $4,000, enjoy cultural sites and avoid strenuous hikes?” Answering that well requires three kinds of work. The planner must calculate the duration and spending limits, find relevant information about places, and turn the results into a useful schedule. A traveler also needs to know which assumptions to check before booking.

TripLens separates these responsibilities. Application code handles arithmetic and source links. Retrieval finds reviewed passages. Optional generative AI interprets preferences and suggests how to arrange the outings. The traveler can edit the resulting journal.

## 2. Features to demonstrate

| Feature | What the traveler sees | Implementation |
|---|---|---|
| Dated itinerary | One entry per calendar day, including travel days and flexible time | [Itinerary builder](../trip/itinerary.py) |
| Budget planning | Suggested category limits and a balance that changes when estimates change | [Budget calculations](../trip/budget.py) and [journal UI](../trip/index.html) |
| Weather guidance | Seasonal suitability and links to local National Weather Service forecasts | Reviewed climate passages and location-specific links |
| Evidence lookup | Source text, review dates and links, with missing details identified | [Search and answer graph](../trip/engine.py) |
| Linked questions | A trail and restaurant tied to the same named park | A second lookup constrained by the first result |
| AI personalization | Suggested outing order and labeled advice on selected days | [Python agent](../trip/agent.py) or [on-device planner](../pages/planner.js) |
| Travel journal | Reorder outings, move notes with them, check off tasks, save and print | Browser storage and print layout |

The planner covers Hawaiʻi Island, Maui and Oʻahu, one island per itinerary. It cannot confirm current prices, availability, trail access or daily weather. The [video](../reports/TripLens-Demo.mp4) shows the standard planner. One live OpenRouter itinerary succeeded. Browser model generation remains unverified.

## 3. High-level architecture

The public website and the Python service share a journal interface. They run independently. A visitor to GitHub Pages can use the planner without contacting a Python server.

```mermaid
flowchart TD
    Public["GitHub Pages"] --> Browser["JavaScript planner"]
    Browser --> Rules["Calendar rules and keyword search"]
    Browser -->|Optional| Device["On-device model and bundled evidence"]
    Local["Local journal or API client"] --> API["FastAPI /ask"]
    API -->|Standard request| Router["LangGraph router"]
    Router -->|Dates| Calendar["Calendar and budget engine"]
    Router -->|Facts| Search["BM25 or optional Pinecone hybrid search"]
    API -->|AI enabled and selected| Agent["Provider interpretation and LangGraph"]
    Agent -->|Trip| Pool["Local BM25 over reviewed outings"]
    Pool --> Draft["Generate and validate stop IDs and suggestions"]
    Draft --> Calendar
    Agent -->|Facts| Facts["Local evidence graph"]
    Rules --> Result["Journal or cited answer"]
    Device --> Result
    Calendar --> Result
    Search --> Result
    Facts --> Result
```

The Python server has two independent flags. With `TRIPLENS_AI=1`, a request containing `"ai": true` can use the OpenRouter or OpenAI planner. With `TRIPLENS_LIVE=1`, standard factual searches can use Pinecone and the selected chat provider. The AI itinerary path retrieves locally. See the [request matrix](AI.md#python-request-routing) for the interaction between flags.

## 4. Why these technologies?

| Choice | Reason | Trade-off |
|---|---|---|
| Python, Jupyter and uv | Inspect experiments in notebooks and reuse tested modules in the service | A clean kernel and locked dependencies matter for reproducibility |
| FastAPI and Pydantic | Validate request fields and define typed model outputs | Schema validation cannot establish factual accuracy |
| LangChain | Reuse document, prompt, retriever and structured-output integrations | Integration upgrades can change imports or behavior |
| LangGraph | Track evidence, gaps and retrieval rounds across conditional steps | More state to maintain than a single search function |
| SQLite and reviewed JSONL | Preserve historical revisions and publish active records transactionally | Review and publication are manual |
| BM25 and Pinecone | Support exact landmark names and semantic matches | Hosted calls add cost, latency and index maintenance |
| Rank fusion and reranking | Combine unlike score scales and reconsider relevance | Reranking can only reorder retrieved candidates |
| OpenRouter, OpenAI or a browser model | Interpret less structured requests and personalize a short list | Provider capacity or device support limits availability |
| HTML, CSS, JavaScript and GitHub Pages | Offer an account-free public journal with local edits | Browser storage does not synchronize across devices |

The [decision record](DECISIONS.md) covers alternatives and criteria for revisiting each choice.

## 5. From raw data to retrieval

**Ingestion and cleaning.** The research notebooks explored 5,000 records from OpenStreetMap, Hawaiʻi DBEDT, Wikivoyage, NPS and NOAA. The audit found 3,390 URLs and 4,924 distinct normalized texts. Preparation included removing markup and boilerplate, decoding entities, normalizing Unicode and preserving section identities.

**Review gate.** Those experimental records lacked qualifying reviews. The app uses [nine reviewed sections](../corpus/hawaii.jsonl) from eight NPS and NWS pages, plus eight separately maintained [planner notes](../trip/itinerary.py). Eligibility can expire. Dining, activity and climate records have different review windows. SQLite retains revisions while the active set changes. The static site needs a rebuild after source changes.

**Chunking.** [Notebook 03](../notebooks/03_chunking.ipynb) tested recursive splitting with token size and overlap pairs of 64/6, 200/20 and 400/40. The median research section contained 45 tokens. Only 219 of 5,000 exceeded 200. Whole sections keep related details together and simplify citations for the current small corpus. A larger corpus would need another retrieval comparison.

**Hosted factual retrieval.** The existing Pinecone index uses `multilingual-e5-large`, 1,024 dimensions and cosine similarity. The application checks the namespace and returned evidence against the eligible local snapshot.

```mermaid
flowchart LR
    Filter["Eligible sections"] --> Sparse["BM25 top 3"]
    Filter --> Dense["Pinecone top 3"]
    Sparse --> Fusion["Reciprocal rank fusion"]
    Dense --> Fusion
    Fusion --> Rank["bge-reranker-v2-m3"]
    Rank --> Select["Select sentence IDs"]
    Select --> Cite["Resolve local quotations and URLs"]
```

Each result contributes `1 / (60 + rank)` per ranked list. A passage ranked second on both lists receives `2/62`, more than the `1/61` earned by a passage ranked first on one list alone. This avoids comparing raw keyword and cosine scores directly. The original benchmark used `gpt-4.1-mini`. The selector now supports OpenRouter too.

## 6. What makes the retrieval agentic?

> Find a Big Island rainforest hike and a restaurant in the same national park.

The second query depends on evidence from the first. The user has not supplied the park name.

```mermaid
flowchart TD
    Q["Identify a linked request"] --> Trail["Retrieve a matching hike"]
    Trail --> Park{"Does the passage identify a park?"}
    Park -->|No| Gap["Report missing evidence"]
    Park -->|Yes| Dining["Search dining on the same island and in that park"]
    Dining --> Match{"Matching dining evidence?"}
    Match -->|Yes| Both["Return both cited passages"]
    Match -->|No| Partial["Return the hike and flag missing dining evidence"]
```

With the reviewed snapshot, the first result is `crater`, which identifies Kīlauea Iki in Hawaiʻi Volcanoes National Park. The second search can return `rim`, describing The Rim at Volcano House. Removing the dining section should turn the answer into a partial result. The [API regression test](../tests/test_trip.py) checks that behavior.

The [graph](../trip/engine.py) tracks the pending query, evidence by ID, progress, gaps and round count. It stops after two rounds or earlier when it cannot make progress. This is a bounded workflow. It does not retain conversation memory between requests.

## 7. How generative itinerary planning works

> Plan six days on Hawaiʻi Island starting January 26, 2027. Two adults, $4,000 total. We prefer cultural activities and easy coastal walks. No strenuous hikes.

An example interpretation following the [Intent schema](../trip/ai_schema.py) would look like this. It illustrates the expected contract, not a recorded model response.

```json
{
  "kind": "trip",
  "island": "hawaii_island",
  "start": "2027-01-26",
  "end": "2027-01-31",
  "usd": 4000,
  "travelers": 2,
  "per_person": false,
  "avoid_hikes": true,
  "search": "Hawaiian culture and gentle coastal walks"
}
```

1. **Interpret the request.** Extract preferences and dates. Recognized explicit date ranges take priority over an inferred span.
2. **Filter the catalog.** Check review eligibility and island. The hiking exclusion removes the crater outing.
3. **Retrieve evidence.** Rank up to three eligible records. Retrieve again if open slots and remaining candidates justify it.
4. **Generate a draft.** Ask for unique source IDs and one short suggestion per selected outing. For example, the model might choose `refuge` and suggest a slower visit to the Royal Grounds.
5. **Validate and assemble.** Reject unknown IDs, duplicates and excess selections. Add travel days, flexible slots, source links and spending calculations. Label generated advice separately.
6. **Recover.** If generation fails, the standard planner can take over. A duration-only request may require the traveler to supply explicit dates.

The [Python implementation](../trip/agent.py) permits up to two model calls per itinerary. The [browser implementation](../pages/planner.js) uses a compatible on-device model when available. Their rankings and phrasing may differ.

## 8. Walk through the budget

January 26–31 includes **six calendar days and five nights**. The planner divides local expenses by six and lodging by five.

| Category | Share | Group cap | Spending guide |
|---|---:|---:|---|
| Flights | 30% | $1,200 | Compare against the entire party’s fare |
| Lodging | 40% | $1,600 | $320 per night |
| Food, transportation and activities | 20% | $800 | $133.33 per day for the group |
| Reserve | 10% | $400 | Set aside for unexpected expenses |
| **Total** | **100%** | **$4,000** | **$666.67 gross per calendar day** |

The gross average includes the money reserved for flights and lodging. Only the local allocation is intended for everyday spending. These are proposed limits. Actual affordability requires quotes.

## 9. Reliability, privacy and cost controls

| Failure mode | Control and remaining limitation |
|---|---|
| Fabricated place or citation | Resolve selected IDs to reviewed evidence and construct links locally. A valid ID cannot guarantee that a suggestion is accurate. |
| Wrong island or park | Filter by location and require the same named park for linked requests. |
| Stale information | Check review dates at read time. Publisher changes still need manual review. |
| Unsupported claims | Flag missing facts and screen suggestions for risky text. Human review remains necessary. |
| Incorrect arithmetic | Compute day counts, category limits and balances in application code. |
| Repeated calls | Cap retrieval at two rounds. The optional Python AI planner allows ten attempts per rolling hour per process. This limit resets on restart and excludes hosted factual searches. |
| Provider interruption | Show a fallback notice for failed AI planning. A failed hosted factual lookup can return HTTP 503. |
| Personal information | Keep keys server-side. The public journal saves history and notes in the browser profile. Users sharing that profile can see them. |

## 10. Evaluation and limitations

| Check | Recorded result | What it establishes |
|---|---|---|
| [Python tests](../tests/) | 42 passed | Application behavior, including simulated AI responses |
| [Browser checks](../pages/test.cjs) | 19 question cases passed, plus planner and simulated AI checks | Client-side behavior on specified inputs |
| [Offline evaluation](../reports/offline.json) | 15/15 | Development and regression cases |
| [Holdout evaluation](../reports/holdout.json) | 4/4 | A small separate synthetic set |
| [Hosted factual benchmark](../reports/live.json) | Required evidence found in 3/3, answers completed in 0/3 | Retrieval succeeded, then rate limits blocked generation |
| Generative trip checks | OpenRouter completed a live itinerary after an initial parse failure. OpenAI returned HTTP 429. Chrome readiness timed out. | One successful example cannot establish model quality |

The suites overlap, so adding the counts would overstate coverage. The [issue register](ISSUES.md) tracks 60 issues and verification scenarios. The [AI guide](AI.md) explains how to distinguish model output from fallback results.

## 11. Next engineering priorities

1. Complete a real model run in each supported environment. Compare suggestions with the standard planner for the same inputs.
2. Expand reviewed destination coverage and measure retrieval quality with more distractors and natural paraphrases.
3. Add current weather, airfare and hotel integrations with explicit timestamps and coverage gaps.
4. Explore multi-island routing, map-based travel times and conversational trip revisions.
5. Before hosting the Python service publicly, add authentication, persistent quotas, privacy controls and cost monitoring.

## 12. Two-minute interview explanation

> I built TripLens AI to help travelers turn dates, preferences and a budget into an editable Hawaiʻi itinerary. My main design decision was to separate the tasks that need reliable calculations from the tasks where a language model can help.
>
> For example, January 26 through 31 is six days but only five hotel nights. The app calculates that directly. A model can help interpret “gentle coastal walks” and suggest how to arrange the day.
>
> I explored 5,000 travel records and found that they lacked the review history needed for reliable recommendations. I kept that research collection separate and built the app around a small set of reviewed passages with source links and expiration rules.
>
> For factual search, I implemented BM25 and an optional Pinecone pipeline with rank fusion and reranking. The most interesting query asks for a hike and a restaurant in the same national park. LangGraph first finds the hike, extracts the park name and uses it to constrain a second search. If the restaurant evidence is missing, the user gets a partial answer.
>
> For generative planning, the model selects from eligible outings and writes suggestions. The application checks the selections, builds the calendar and attaches citations. I published a browser edition on GitHub Pages and kept the Python service available for the full retrieval experiments.
>
> One important result came from testing each stage separately. The hosted search found the expected evidence in three cases, but rate limits blocked all three answers. That told me where the failure occurred. The next step is to validate real model output and measure whether personalization improves the trip.
