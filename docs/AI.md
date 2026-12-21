# TripLens | Generative planning and retrieval

[Public planner](https://sabhyagupta.github.io/triplens/) · [Run locally](../README.md) · [Original system design](DESIGN.md)

A traveler can ask for a trip in natural language, including preferences such as a slower pace or avoiding strenuous hikes. The AI option interprets the request, chooses among reviewed outings and writes suggestions for selected days. The app controls calendar dates, spending calculations and citation URLs.

## Where it runs

| Decision | GitHub Pages | Local Python service |
|---|---|---|
| Model | Browser Prompt API, when available | OpenAI through LangChain with structured output |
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

The optional Python AI planner permits ten attempts per rolling hour per process and up to two OpenAI calls per itinerary, with SDK retries disabled. The limit resets on restart and is independent of the older hosted search mode. Keep this development server on loopback. A public hosted version would need authentication, persistent quotas and provider billing controls.

## Verification limits

Run `.venv/bin/python -m pytest -q tests`, `.venv/bin/python -m pages.build` and `node pages/test.cjs`. The AI regression tests inject controlled model responses to check retrieval, citation IDs, fallback and budget behavior. They test functionality. Model quality needs a separate evaluation.

The OpenAI smoke test stopped at the first call with HTTP 429. No real OpenAI itinerary was generated. Chrome testing used simulated structured responses because a real model was unavailable during the test. The public option requires a compatible browser with a functioning local model. The existing video, handbook and benchmark reports describe the earlier standard planner.

[Python agent](../trip/agent.py) · [Shared contracts](../trip/ai_schema.py) · [Browser planner](../pages/planner.js) · [Python checks](../tests/test_agent.py) · [Browser checks](../pages/test.cjs)
