# TripLens | Generative planning and retrieval

[Public planner](https://sabhyagupta.github.io/triplens/) · [Run locally](../README.md) · [System design](DESIGN.md)

A traveler can ask for a trip in natural language, including preferences such as a slower pace or avoiding strenuous hikes. The AI option interprets the request, chooses among reviewed outings and writes suggestions for selected days. The app controls calendar dates, spending calculations and citation URLs.

## Where it runs

| Decision | GitHub Pages | Local Python service |
|---|---|---|
| Model | Browser Prompt API, when available | OpenRouter or OpenAI through LangChain with structured output |
| Activation | Check the on-device option before submitting. A model download may be required. | Start with TRIPLENS_AI=1 and explicitly select AI on a request. |
| Retrieval | Browser keyword matching over bundled records | BM25 over eligible records with a LangGraph retrieval loop |
| Privacy | Model input stays on the device. Opening links visits external sites. | The question and selected text can leave the machine. Never put the key into the browser. |
| Failure | Use the existing browser planner | Use the existing local planner without provider retries |

The GitHub Pages app has no Python server. It implements the workflow in JavaScript and shares the Python prompt definitions, schema, reviewed sections, supplemental notes and outing catalog through the [static build](../pages/build.py).

## Decisions in one request

1. **Interpret.** Structured output identifies the request type, destination, dates, budget, travelers, mobility preferences and search terms. Explicit date ranges take priority. For a duration request, confirm that the dates interpreted by the model match the intended trip.
2. **Route.** Unsupported or conflicting islands stop the plan. For factual questions, the model supplies search terms. The existing retrieval logic returns original passages and can perform a linked park lookup.
3. **Retrieve.** Filter the itinerary catalog by island, review eligibility and mobility exclusions. Retrieve up to three matching passages. If the itinerary has room and candidates remain, expand the pool once. Supplemental notes stay outside Pinecone.
4. **Generate.** Give the model the request, number of outing slots and selected source records. Ask for a unique ordered list of source IDs and short, personalized suggestions. Arrival, departure and spare days use deterministic templates.
5. **Validate.** Reject unknown IDs, duplicates, excess selections and certain risky output patterns, such as amounts and URLs. Resolve claims and source links from local records. The interface labels generated advice separately. These checks cannot prove every suggestion follows from its source.
6. **Recover.** An invalid selection or failed model call returns to the standard planner. Requests that cannot be interpreted may need an explicit date range or a single USD total.

## Costs and limits

On-device mode does not use an OpenAI or Pinecone key. Device support, available storage and download size affect availability. See [Chrome requirements](https://developer.chrome.com/docs/ai/prompt-api) and [structured responses](https://developer.chrome.com/docs/ai/structured-output-for-prompt-api).

The optional Python AI planner permits ten attempts per rolling hour per process and up to two chat calls per itinerary, with SDK retries disabled. The limit resets on restart and is independent of the older hosted search mode. Keep this development server on loopback. A public hosted version would need authentication, persistent quotas and provider billing controls.

## Verification limits

Run `.venv/bin/python -m pytest -q tests`, `.venv/bin/python -m pages.build` and `node pages/test.cjs`. The AI regression tests inject controlled model responses to check retrieval, citation IDs, fallback and budget behavior. They test functionality. Model quality needs a separate evaluation.

The OpenRouter free route completed one live synthetic six-day itinerary after an initial parsing failure. It selected two reviewed cultural outings and retained the $4,000 group budget for two. This single check does not establish reliability or verify hosted Pinecone search. The earlier OpenAI smoke test stopped at the first call with HTTP 429. No real OpenAI itinerary was generated. Chrome testing used simulated structured responses because a real model was unavailable during the test. The public option requires a compatible browser with a functioning local model. The demo video shows the standard planner. The saved benchmark reports cover factual search.

[Python agent](../trip/agent.py) · [Shared contracts](../trip/ai_schema.py) · [Browser planner](../pages/planner.js) · [Python checks](../tests/test_agent.py) · [Browser checks](../pages/test.cjs)

## A six-day request, step by step

> Six days from January 26 on Hawaiʻi Island. Two adults, $4,000 total. We prefer cultural sites and gentle walks. No hiking.

Assume the request arrives in December 2026. A correct interpretation gives January 26–31, 2027, five nights, two travelers and one $4,000 party budget. The gross daily average is $666.67 for the group. The standard planner needs an explicit range such as “Plan a trip Jan 26–31 for two adults with $4,000 total.”

| Stage | What to inspect |
|---|---|
| Interpret | The model supplies missing date structure and search terms. Check the inferred end date, island, traveler count and group scope. |
| Filter | The island limits the catalog. Avoiding hikes rules out the crater outing. Unsupported islands and conflicting filters should stop planning. |
| Retrieve | The agent can consider the Royal Grounds record and eligible coastal notes. The second round runs only if there are unfilled outing slots and more candidates. |
| Generate | A draft pairs an allowed ID such as `refuge` with a suggestion about pacing. The model cannot supply a new source URL. |
| Assemble | The calendar adds arrival and departure. Unused dates receive flexible plans. Check the actual date labels and the budget before saving. |

This is an acceptance example. It was not captured from a live model.

## Python request routing

The Python app exposes two independent switches. Set them when starting the process. The optional request field `ai` defaults to false. The public site uses neither switch.

| Request | Server settings | Behavior |
|---|---|---|
| Standard dated trip | `ai=false`, either live setting | Rule-based itinerary with no hosted search. |
| Standard factual question | `ai=false`, `TRIPLENS_LIVE=1` | Eligible searches can use Pinecone plus the configured provider’s sentence selector. The planner quota does not cover this path. |
| AI request | `ai=true`, `TRIPLENS_AI=1` | Interpret with the selected provider. Retrieve locally with BM25. For an itinerary, request a draft from the same provider. For facts, use the local evidence graph. |
| Disabled, limited or failed AI | `ai=true` | Return to the standard local path and include a fallback notice. This bypasses Pinecone even if live search is enabled. |

Choose [OpenRouter or OpenAI](../README.md#optional-python-ai) on the server. Paid models can incur charges. Provider failures do not switch to a different provider.

```sh
curl -H 'Content-Type: application/json' \
  -d '{"question":"Six days from January 26 on Maui, $4000 total for two adults","ai":true}' \
  http://127.0.0.1:8765/ask
```

**Read the response.** Check `ai` or `fallback` first. A successful AI itinerary includes `trace`, `rounds`, `claims`, `itinerary.days` and an optional `budget`. Each outing’s `sources` points to claim IDs. Generated `suggestion` text sits beside the curated `detail`. A partial status can mean that prices, availability and daily weather remain unconfirmed. An HTTP 200 alone cannot establish that generation succeeded.

## Troubleshooting and acceptance checks

| Symptom | Check |
|---|---|
| AI checkbox unavailable | The browser needs a supported local model. A slow readiness check can time out. Try the standard planner with both dates, or retry in a compatible desktop browser. |
| Python option missing | Inspect `GET /health` for `ai`. The `mode` field refers to hosted factual search. Neither value verifies provider access or available credit. |
| A normal plan appears after an AI request | Look for the fallback notice. Check the server flag, local key configuration, provider capacity and hourly limit. Avoid repeated paid retries. |
| An activity disappeared | Check island, mobility exclusions, review age and the published snapshot. The static site needs a fresh build after source changes. |
| A result looks authoritative | Inspect the cited passage. The app checks identifiers and screens some risky phrases. It cannot establish that a generated suggestion follows from its citation. |

Repeat live checks for each supported provider and the on-device path before drawing conclusions about reliability. Record the model, review date, selected IDs, timings, costs when available and fallback status. Compare the same request with the standard planner and have a reviewer check preferences, unsupported claims and travel dates.
