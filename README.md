# TripLens AI

[Open the planner](https://sabhyagupta.github.io/triplens/) · [Try a seven-day trip](https://sabhyagupta.github.io/triplens/#planner) · [Watch the 68-second demo](https://raw.githubusercontent.com/sabhyagupta/triplens/main/reports/TripLens-Demo.mp4) · [Read the 38-page combined guide](docs/TripLens-Complete-Guide.pdf)

TripLens turns dates and a budget into an editable itinerary for **Hawaiʻi Island, Maui or Oʻahu**. It also answers travel questions using reviewed passages. You can move outings, add notes, enter costs, save trips in this browser and print a plan.

![TripLens journal showing a seven-day Hawaiʻi Island itinerary, weather guidance and spending limits](reports/trip-planner-preview.png)

## Try it without an account

> Plan a trip in Jan 26-jan31 and budget is 4000$

The planner interprets this as the next January 26–31, **six days and five nights**. With no island selected it suggests Hawaiʻi Island. The $4,000 party budget gives suggested caps of $1,200 for flights, $1,600 for lodging ($320 per night), $800 for local costs and $400 in reserve. Enter actual estimates under **Adjust costs & travelers** to see what remains.

Weather advice describes seasonal patterns. Follow the forecast links for current conditions. TripLens cannot verify fares, hotel inventory, trail openings or accessibility. Saved trips and the last 30 searches stay in the current browser profile. Other users of that profile can see them.

## Choose how to run it

| Path | What it does | What you need |
|---|---|---|
| Public standard planner | Parses explicit dates, builds day cards and searches bundled passages by keyword | [GitHub Pages](https://sabhyagupta.github.io/triplens/), no sign-in |
| Public on-device AI | Interprets preferences and suggests an order for reviewed outings | Compatible [Chrome Prompt API](https://developer.chrome.com/docs/ai/prompt-api), opt-in and possibly a large download. No paid inference calls. |
| Local Python | FastAPI, LangGraph, BM25 and a linked park lookup | Python 3.13 and uv |
| Python AI planner | OpenRouter or OpenAI structured output and up to two local retrieval rounds | Server flag `TRIPLENS_AI=1`, request field `"ai": true` and the selected provider key |
| Hosted factual search | Pinecone dense retrieval, BM25, rank fusion, reranking and provider-based sentence selection | `TRIPLENS_LIVE=1`, matching index and both provider keys |

**Verification status.** Standard planning works without AI. The automated AI checks use simulated model responses. A live OpenRouter free-route itinerary succeeded. The earlier OpenAI planner check stopped at HTTP 429 and the test browser could not confirm a ready on-device model. A successful standard itinerary alone does not demonstrate AI generation. Look for **AI suggestion** on an outing or a fallback notice.

## How the agent works

Try “Six days from January 26 on Hawaiʻi Island. Two adults, $4,000 total. We prefer cultural sites and gentle coastal walks.” Select the AI checkbox if available. Use explicit start and end dates with the standard planner.

1. The model extracts dates, location, budget scope, party size, mobility preferences and search terms.
2. The planner filters the reviewed catalog and retrieves up to three records. It can retrieve once more if the trip has room for more outings.
3. The model selects source IDs and writes short suggestions. The app checks those IDs, supplies source links and calculates the calendar and spending limits.
4. On failure, the standard planner can take over. Questions about facts follow a separate evidence lookup.

The [AI guide](docs/AI.md) explains the graph, request fields and fallback behavior. The GitHub Pages app runs JavaScript. LangGraph runs in the Python service.

## Run locally

From the repository root with Python 3.13 and uv installed, run

```sh
uv sync --locked --python 3.13 --all-extras
.venv/bin/python -m uvicorn trip.api:app --host 127.0.0.1 --port 8765
```

Open [the app](http://127.0.0.1:8765/), [API explorer](http://127.0.0.1:8765/docs) or [health status](http://127.0.0.1:8765/health). Keep the unauthenticated development service on loopback.

```sh
curl -H 'Content-Type: application/json' \
  -d '{"question":"Find a Big Island rainforest hike and a restaurant in the same national park."}' \
  http://127.0.0.1:8765/ask
```

With both records eligible, the first search identifies the trail and park. The second looks for dining inside that park. Inspect `rounds`, `claims` and `gaps` to see what the evidence supports.

### Optional Python AI

The Python app reads `.env` from the project root at startup. Shell variables take precedence. For [OpenRouter](https://openrouter.ai/settings/keys), set these values locally and restart the server.

```dotenv
TRIPLENS_AI=1
LLM_PROVIDER=openrouter
OPENROUTER_MODEL=openrouter/free
OPENROUTER_API_KEY=replace-with-your-key
TRIPLENS_LIVE=0
```

```sh
.venv/bin/python -m uvicorn trip.api:app --host 127.0.0.1 --port 8765
```

Open [TripLens](http://127.0.0.1:8765/), select **Use OpenRouter** and submit a trip. API clients can instead add `"ai": true` to the request. Check for an AI label and outing suggestions. A fallback notice means the standard planner handled the request.

- The [free router](https://openrouter.ai/openrouter/free) can select different models. Availability, response quality and rate limits vary. OpenRouter and its selected provider receive the question and retrieved text. Other model IDs can incur charges.
- To switch back, set `LLM_PROVIDER=openai` and provide `OPENAI_API_KEY`. OpenAI is the default when the provider setting is absent. Failures never trigger a switch to another configured provider.
- `TRIPLENS_AI=0` and `TRIPLENS_LIVE=0` disable external inference for the app. Keep credentials out of Git, notebooks, browser code and the static build. The public GitHub Pages edition does not connect to your local process.
- The [health endpoint](http://127.0.0.1:8765/health) displays the provider and whether its key is present. It does not test the key or check remaining quota.

## Documentation map

| If you want to… | Read |
|---|---|
| Read the handbook and walkthrough together | [Complete guide PDF](docs/TripLens-Complete-Guide.pdf) · Technical walkthrough starts on page 29 · Interview script on page 38 |
| Explain the project in an interview | [Technical walkthrough, diagrams and two-minute explanation](docs/TECHNICAL-WALKTHROUGH.md) |
| Present the project | [Handbook PDF](docs/TripLens-Handbook.pdf) · [Editable Word](docs/TripLens-Handbook.docx) · [Example itinerary](reports/TripLens-Hawaii-plan.pdf) |
| Trace a request through both editions | [System design](docs/DESIGN.md) · [AI workflow and troubleshooting](docs/AI.md) |
| Understand the trade-offs | [12 technology decisions](docs/DECISIONS.md) · [Original proposal](ARCHITECTURE.md) |
| Investigate a failure | [60 development issues](docs/ISSUES.md) · [Regression tests](tests/) |
| Explore the experiments | [Learning milestones](MILESTONES.md) · [Eight notebooks](notebooks/) · [Saved results](reports/) |

## Verify changes without paid calls

```sh
.venv/bin/python -m pytest -q tests
.venv/bin/ruff check trip pages tests
.venv/bin/python -m pages.build
node pages/test.cjs
```

The latest review passed 42 Python tests and 19 browser question cases plus planner and simulated AI checks. The saved [offline](reports/offline.json) and [holdout](reports/holdout.json) results cover the original retrieval system. The [hosted benchmark](reports/live.json) found the required passages but completed zero of three answers. The [video](reports/TripLens-Demo.mp4) demonstrates the standard planner.

## Refresh sources and regenerate evaluation reports

The source of truth is the complete reviewed file `corpus/hawaii.jsonl`. The API checks for file changes on each request, synchronizes on startup, after changes and on the first request of each UTC day, and checks expiration at read time. A new file must be a complete snapshot. Omitted sections lose active status. Replace the file atomically after review. Publisher and URL checks accept only the configured NPS and NWS sources. Use `approved: false` to revoke an entry. Historical revisions remain in SQLite under `data/`. A malformed or failed refresh cannot advance review dates. There is no automatic web crawling or human review renewal. The 5,000-record experimental snapshot stays separate.

```sh
.venv/bin/python -m trip.storage
.venv/bin/python -m pytest -q tests
.venv/bin/python -m trip.evaluate
.venv/bin/python -m trip.evaluate --holdout
```

The evaluation commands overwrite their corresponding saved reports. Open [Notebook 11](notebooks/11_evaluation.ipynb) to inspect [offline](reports/offline.json), [holdout](reports/holdout.json) and [live](reports/live.json) results. Evaluation uses a fixed 2026-12-18 clock and temporary databases. The web app uses today's UTC date. Reports contain synthetic test data only. The small cases check behavior and cannot establish general accuracy. Live models are tracked by configured aliases where the provider does not expose an immutable revision.

### Optional hosted services

Set `PINECONE_API_KEY` and the selected chat provider’s key in the ignored `.env`. The service reads the existing `triplens-learning` index and derives the namespace from the eligible whole sections. It requires the matching 1,024-dimensional cosine snapshot. If content changes, use Notebook 04–06 to populate the matching reviewed namespace before switching to hosted mode. The service does not create or delete remote records. Hosted inference transmits questions and approved passages and can incur charges.

- `.venv/bin/python -m trip.evaluate --live` runs q2, q5 and q6, replacing the local live report. It uses Pinecone embeddings, reciprocal rank fusion, Pinecone reranking and a structured sentence selector on the configured provider. A provider failure counts as a failed answer. The recorded OpenAI live run found the relevant sections but OpenAI rate-limited all three generations.
- Start the server with `TRIPLENS_LIVE=1` only when hosted inference is intended. Retrieval and generation failures are separate from an empty result.
- Tracing is off by default. To send only sanitized evaluation metadata, configure LangSmith credentials in the shell and deliberately use `.venv/bin/python -m trip.evaluate --trace-synthetic`. No production prompts or passages are included in that export.

## Corpus and scope

[hawaii.jsonl](corpus/hawaii.jsonl) contains nine short TripLens paraphrases across eight source pages. Each line gives a stable section ID, title, publisher, source URL, review date, island, topic and text. Review dates refer to our review, not dates of publication or guarantees of current service. Preserve attribution in every derivative. These are unofficial summaries with no government endorsement.

- NPS means National Park Service. Use agency-authored factual text under the [NPS disclaimer](https://www.nps.gov/aboutus/disclaimer.htm). Exclude credited third-party material, logos and media.
- NWS means NOAA National Weather Service. Follow the [NWS disclaimer](https://www.weather.gov/disclaimer). Keep the original source linked and label adaptations clearly.
- Store traveler preferences separately from destination facts. The [evaluation prompts](corpus/cases.jsonl) use fictional requests. Never index the questions or answer labels.

This is a small offline test set. It supports one dining lead and broad climate comparisons. It cannot rank restaurants or establish the cheapest month. Before comparing chunk sizes, add longer reviewed pages from the same agencies. Expand dining using explicitly licensed records or venue-supplied data with permission to index and display. Record allowed uses, source terms, attribution, retrieval date and any expiry before import. Check automated access rules separately. Skip unclear sources, reviews and copied menus. Track coverage per island and topic including empty cells.

## Rebuild the GitHub Pages edition

With the Python environment installed, build the static files from the repository root. Node.js runs the browser logic checks against the December 2026 review snapshot.

```sh
.venv/bin/python -m pages.build
node pages/test.cjs
```

Open `site/index.html` to preview. GitHub Pages serves the root of the separate `gh-pages` branch. After reviewing changes, copy only `site/index.html`, `site/planner.js` and `site/.nojekyll` into a checkout of that branch, then commit and push. Updates to `main` alone do not redeploy the site.

The build omits ineligible corpus sections and the browser checks dates again at query time. Renew source reviews only after checking the material. Rebuild and republish after review changes. Review the dated test fixtures when the reference snapshot changes.
