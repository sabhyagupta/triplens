# TripLens AI — Personalized Travel Intelligence Platform

TripLens turns travel dates and a budget into an editable Hawaiʻi itinerary. It also answers travel questions with links to reviewed sources. The planner runs locally, with optional Pinecone and OpenAI integrations for factual questions.

## [Open TripLens online](https://sabhyagupta.github.io/triplens/)

[Start a sample seven-day trip](https://sabhyagupta.github.io/triplens/#planner) or type your own dates and budget. No sign-in or API keys are needed. The GitHub Pages edition runs in your browser and keeps notes and saved trips in this browser profile. Other people with access to the same profile can see those entries.

The Python edition below provides FastAPI, LangGraph, BM25 and optional hosted integrations. The browser edition shares the journal UI, reviewed corpus, date patterns and outing definitions. Search rankings and phrasing can differ between editions. Weather is seasonal and costs are illustrative.

## Generative AI and agentic retrieval

Try “Six days from January 26 on Hawaiʻi Island. Two adults, $4,000 total. We prefer cultural sites and gentle coastal walks.”

- **Public site** — Select on-device AI under the question box on a compatible desktop browser. The first use may download a large model. The [Chrome Prompt API](https://developer.chrome.com/docs/ai/prompt-api) runs on the device without paid inference calls. If unavailable, the standard browser planner still works. The standard path uses rules and keywords.
- **Local Python app** — Optional OpenAI structured output, LangChain BM25 and a LangGraph workflow. Set `OPENAI_API_KEY` in the ignored local `.env` and run the following command after installing the dependencies below.

```sh
TRIPLENS_AI=1 .venv/bin/python -m uvicorn trip.api:app --host 127.0.0.1 --port 8765
```

Select **Use OpenAI** for a request or include `"ai": true` in the JSON sent to `POST /ask`. This sends the question and selected evidence to OpenAI and can incur charges. The standard planner remains the default. The separate `TRIPLENS_LIVE` switch enables the older Pinecone factual lookup path. Leave it off to avoid those calls.

[AI workflow, constraints and test results](docs/AI.md)

## Video demo

[**Watch or download the TripLens demo**](https://raw.githubusercontent.com/sabhyagupta/triplens/main/reports/TripLens-Demo.mp4) · 1 min 08 sec · Captioned MP4 · No audio

Follow a $3,000 trip to Hawaiʻi Island for December 25–31. The demo uses the local planner and sample costs.

| Time | What happens |
|---|---|
| 0:00 | Enter dates and a budget, then save the seven-day itinerary. |
| 0:16 | Review seasonal weather guidance and forecast links. |
| 0:21 | Add a note and move an outing to another day. |
| 0:35 | Enter flight and lodging estimates for two travelers and check the remaining balance. |
| 0:51 | Check off a task and reopen the saved trip. |

## Project documentation

**TripLens project handbook** · [Read the 23-page PDF](docs/TripLens-Handbook.pdf) · [Download the editable Word document](https://github.com/sabhyagupta/triplens/raw/main/docs/TripLens-Handbook.docx)

The handbook follows a seven-day Hawaiʻi trip through the planner, explains ten technology decisions and collects all 54 development issues. It includes the data model, evaluation results, operating costs, limitations and setup instructions.

### Individual references

- [Project design and data flow](docs/DESIGN.md) walks through the seven-day Hawaii example, architecture and evaluation results.
- [Technology choices and design decisions](docs/DECISIONS.md) explains ten decisions, their trade-offs and when to reconsider them.
- [Development issues and fixes](docs/ISSUES.md) records the failures, fixes and remaining work.
- [Original architecture proposal](ARCHITECTURE.md) describes the initial goals and planned experiments.

## Run the app

From `triplens/` with Python 3.13 and uv installed, run

```sh
uv sync --locked --all-extras
.venv/bin/python -m uvicorn trip.api:app --host 127.0.0.1 --port 8765
```

Open [TripLens](http://127.0.0.1:8765) or [FastAPI docs](http://127.0.0.1:8765/docs). The default mode is local. Each question starts a fresh search. Try “Find a Big Island rainforest hike and a restaurant in the same national park.” The chat page uses the same `POST /ask` endpoint as an API client.

```sh
curl -H 'Content-Type: application/json' -d '{"question":"How far is the walk to Waimoku Falls?","island":"maui"}' http://127.0.0.1:8765/ask
```

The response includes source sentences, links, review dates, gaps and a route trace. Service failures return HTTP 503. This is a local development server with no public authentication. Keep it bound to loopback.

## Plan a dated trip

[Open the sample planner](http://127.0.0.1:8765/#planner) or view the [printable itinerary](reports/TripLens-Hawaii-plan.pdf). Select a date to jump to it. Use the arrows to swap outings, leaving arrival and departure in place. Notes move with their outing. The checklist, notes and budget inputs are stored in this browser. Use **Save trip** to keep the plan beyond the 30-entry history. **Edit trip** starts a new request. Choose **Print** to print your plan or save a PDF.

Try “Plan a trip to Hawaii, December 25 to 31, budget $3,000.” The local itinerary route interprets unqualified dollar amounts as USD for the whole party. It proposes Hawaiʻi Island if no island is specified. The UI can switch the same dates to another covered island, show seasonal guidance, link to point forecasts and recalculate the balance from your own expense estimates.

The planner uses a small set of curated outings and [supplemental park notes](trip/itinerary.py) with review dates and source links. These stay separate from the Pinecone namespace. Longer itineraries include flexible days when the relevant outings run out. The spending split is an example allocation, with 30% for flights, 40% for lodging, 20% for local costs and 10% for a reserve. It cannot establish affordability. Weather guidance is seasonal. Forecast links open the National Weather Service for a specific location and may not cover the trip dates.

## Refresh and evaluate

The source of truth is the complete reviewed file `corpus/hawaii.jsonl`. The API checks for file changes on each request, synchronizes on startup, after changes and on the first request of each UTC day, and checks expiration at read time. A new file must be a complete snapshot. Omitted sections lose active status. Replace the file atomically after review. Publisher and URL checks accept only the configured NPS and NWS sources. Use `approved: false` to revoke an entry. Historical revisions remain in SQLite under `data/`. A malformed or failed refresh cannot advance review dates. There is no automatic web crawling or human review renewal. The 5,000-record experimental snapshot stays separate.

```sh
.venv/bin/python -m trip.storage
.venv/bin/python -m pytest -q tests
.venv/bin/python -m trip.evaluate
.venv/bin/python -m trip.evaluate --holdout
```

Open [Notebook 11](notebooks/11_evaluation.ipynb) to inspect [offline](reports/offline.json), [holdout](reports/holdout.json) and [live](reports/live.json) results. Evaluation uses a fixed 2026-12-18 clock and temporary databases. The web app uses today's UTC date. Reports contain synthetic test data only. The small cases check behavior and cannot establish general accuracy. Live models are tracked by configured aliases where the provider does not expose an immutable revision.

### Optional hosted services

Set `PINECONE_API_KEY` and `OPENAI_API_KEY` in the ignored `.env`. The service reads the existing `triplens-learning` index and derives the namespace from the eligible whole sections. It requires the matching 1,024-dimensional cosine snapshot. If content changes, use Notebook 04–06 to populate the matching reviewed namespace before switching to hosted mode. The service does not create or delete remote records. Hosted inference transmits questions and approved passages and can incur charges.

- `.venv/bin/python -m trip.evaluate --live` runs q2, q5 and q6, replacing the local live report. It uses Pinecone embeddings, reciprocal rank fusion, Pinecone reranking and a structured OpenAI sentence selector. A provider failure counts as a failed answer. The recorded live run found the relevant sections but OpenAI rate-limited all three generations.
- Start the server with `TRIPLENS_LIVE=1` only when hosted inference is intended. Retrieval and generation failures are separate from an empty result.
- Tracing is off by default. To send only sanitized evaluation metadata, configure LangSmith credentials in the shell and deliberately use `.venv/bin/python -m trip.evaluate --trace-synthetic`. No production prompts or passages are included in that export.

See [milestones](MILESTONES.md) for the learning path.

## Product specification

Help a traveler choose where and when to visit Hawaiʻi, then find activities and dining that fit their preferences. Start with Hawaiʻi Island, Maui and Oʻahu. Only recommend places supported by the indexed evidence. Treat other islands as coverage gaps.

A traveler enters a question, optional island, month or date range, interests, party size, preferred pace, mobility needs, dietary requirements and budget with currency and scope (per person or group, daily or whole trip). Distinguish required constraints from preferences. Clarify ambiguous requirements when they change the answer. Never silently relax a requirement.

Return up to three options with a concise reason each fits, seasonal trade-offs, claim-level links, review dates and unresolved constraints. Distinguish inferences from reported facts. A user who prefers short cultural walks could see the [Royal Grounds route](https://www.nps.gov/thingstodo/selfguidedtour.htm) with its distance and surface. A user requiring confirmed wheelchair access needs more evidence for that route.

**Evidence policy** — For a required price ceiling, unverified options cannot be presented as matches. For a soft budget, show cost unknown and explain what to check. No live prices, openings, reservations, safety assurances, forecasts, guaranteed conditions or bookings in this release. Do not infer affordability from venue type, dietary suitability from a name, or accessibility from distance. Prefer partial answers with explicit gaps when independent parts are supported.

## Start with Jupyter Notebook

Open [01 · Ingestion](notebooks/01_ingestion.ipynb) in your editor and select the Python interpreter inside `triplens/.venv/bin/python`. Or launch from the repository root.

```sh
.venv/bin/jupyter-notebook notebooks/01_ingestion.ipynb
```

Run the first two code cells with Shift + Enter. Inspect the record before implementing `parse_record`. Later cells contain unfinished exercises and checks. Use a numbered notebook per milestone and move reusable functions into modules as they stabilize. Restart the kernel and run all cells before each review.

## Combined retrieval notebook

Open [04–06 · Pinecone and retrieval](notebooks/04_06_pinecone_retrieval.ipynb) for a standalone path through milestones 4–6. Install the search extra with the M4–5 command below. Run all cells offline first to verify the seven retrieval methods. Pinecone access, repeated writes and index creation have separate switches.

Open [07–08 · Re-rank passages and cite the evidence](notebooks/07_08_reranking_rag.ipynb) for the offline ranking comparison, LCEL chain and citation checks. Run the demonstrations before the three practice functions.

Open [09–10 · Route questions and follow evidence](notebooks/09_10_langgraph_multihop.ipynb) for the offline LangGraph workflow, two-round park lookup, failure simulations and evaluation.

## Recreate the environment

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

## Corpus and scope

[hawaii.jsonl](corpus/hawaii.jsonl) contains nine short TripLens paraphrases across eight source pages. Each line gives a stable section ID, title, publisher, source URL, review date, island, topic and text. Review dates refer to our review, not dates of publication or guarantees of current service. Preserve attribution in every derivative. These are unofficial summaries with no government endorsement.

- NPS means National Park Service. Use agency-authored factual text under the [NPS disclaimer](https://www.nps.gov/aboutus/disclaimer.htm). Exclude credited third-party material, logos and media.
- NWS means NOAA National Weather Service. Follow the [NWS disclaimer](https://www.weather.gov/disclaimer). Keep the original source linked and label adaptations clearly.
- Store traveler preferences separately from destination facts. The [evaluation prompts](corpus/cases.jsonl) use fictional requests. Never index the questions or answer labels.

This is a small offline test set. It supports one dining lead and broad climate comparisons. It cannot rank restaurants or establish the cheapest month. Before comparing chunk sizes, add longer reviewed pages from the same agencies. Expand dining using explicitly licensed records or venue-supplied data with permission to index and display. Record allowed uses, source terms, attribution, retrieval date and any expiry before import. Check automated access rules separately. Skip unclear sources, reviews and copied menus. Track coverage per island and topic including empty cells.

## Design and delivery

Read the [architecture](ARCHITECTURE.md) and [milestone contracts](MILESTONES.md). A realistic first checkpoint is a reproducible M1–5 baseline. Then add one experiment at a time. For review, bring the smallest working change, test output and one example that failed or surprised you. Keep a results table and a short demo showing a grounded answer and a refusal to guess.


## Rebuild the GitHub Pages edition

With the Python environment installed, build the static files from the repository root. Node.js runs the browser logic checks against the December 2026 review snapshot.

```sh
.venv/bin/python -m pages.build
node pages/test.cjs
```

Open `site/index.html` to preview. GitHub Pages serves the root of the separate `gh-pages` branch. After reviewing changes, copy only `site/index.html`, `site/planner.js` and `site/.nojekyll` into a checkout of that branch, then commit and push. Updates to `main` alone do not redeploy the site.

The build omits ineligible corpus sections and the browser checks dates again at query time. Renew source reviews only after checking the material. Rebuild and republish after review changes. Review the dated test fixtures when the reference snapshot changes.
