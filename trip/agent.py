"""Opt-in two-call planner. Models select evidence, never prices or URLs."""

import json
import re
from datetime import date
from typing import TypedDict

from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from .ai_schema import GENERATE, PARSE, Draft, Intent
from .budget import DATES, travel_dates, trip_budget
from .engine import Services, Subquery, ask, infer_island, normalized
from .itinerary import OUTINGS, available_sources, itinerary
from .providers import Provider, server_settings


class Models:
    def __init__(self, provider=None):
        provider = provider or Provider.from_settings(server_settings())
        self.label = provider.name
        chat = provider.chat()

        def chain(prompt, schema):
            # Some routed models rely on explicit field names in the prompt.
            if provider.name == "OpenRouter":
                prompt += (
                    "\nReturn only a JSON object conforming to the supplied schema. Include all fields: "
                    + ", ".join(schema.model_fields)
                )
            template = ChatPromptTemplate.from_messages(
                [("system", prompt), ("human", "{payload}")]
            )
            return template | chat.with_structured_output(
                schema, method="json_schema", strict=True
            )

        self.parse = chain(PARSE, Intent)
        self.generate = chain(GENERATE, Draft)


class State(TypedDict, total=False):
    intent: Intent
    island: str | None
    canonical: str
    slots: int
    pool: dict
    hits: dict
    rounds: int
    result: dict


def safe_stops(draft, hits, slots):
    stops = draft.stops
    if not stops or len(stops) > slots or len({s.id for s in stops}) != len(stops):
        raise ValueError("Invalid selection")
    for stop in stops:
        if (
            stop.id not in hits
            or not 1 <= len(stop.suggestion.strip()) <= 180
            or re.search(
                r"[0-9$<>]|https?://|www\.|guarantee|wheelchair accessible|open daily|free admission",
                stop.suggestion,
                re.IGNORECASE,
            )
        ):
            raise ValueError("Invalid suggestion")
    return stops


def run(question, selected, docs, models):
    today = date.today()
    text = normalized(question)

    def extract(_state):
        intent = models.parse.invoke(
            {
                "payload": json.dumps(
                    {
                        "today": today.isoformat(),
                        "question": question,
                        "island": selected,
                    }
                )
            }
        )
        inferred = infer_island(text)
        choices = {
            v for v in (selected, inferred, intent.island) if v and v != "unspecified"
        }
        if (
            intent.kind == "unsupported"
            or len(choices) > 1
            or choices.difference(OUTINGS)
        ):
            return {
                "result": {
                    "status": "insufficient",
                    "message": "Choose one supported island in Hawaiʻi.",
                    "claims": [],
                    "route": "unsupported",
                    "trace": ["extract"],
                    "rounds": 0,
                    "gaps": [],
                }
            }
        island = next(iter(choices), None)
        search = intent.search[:180]
        if intent.kind == "question" and not travel_dates(text, today):
            response = ask(question + " " + search, Services(docs), island)
            return {
                "result": {
                    **response["answer"],
                    **{k: response[k] for k in ("route", "trace", "rounds", "gaps")},
                    "ai": f"{models.label} query interpretation",
                }
            }
        span = travel_dates(text, today)
        if not span:
            if DATES.search(text) or not intent.start or not intent.end:
                raise ValueError("Missing dates")
            span = date.fromisoformat(intent.start), date.fromisoformat(intent.end)
        start, end = span
        days = (end - start).days + 1
        if not 1 <= days <= 60:
            raise ValueError("Invalid date range")
        canonical = f"trip {start:%b %d %Y} to {end:%b %d %Y}"
        money_text = re.sub(
            r"(\$|usd\s*)(\d+(?:\.\d+)?)k\b",
            lambda m: m[1] + str(round(float(m[2]) * 1000)),
            text,
        )
        money = trip_budget("trip " + money_text, today)
        # Preserve literal budgets and never accept a model-invented monetary amount.
        if not money:
            money = trip_budget(canonical + " " + money_text, today)
        if not money and 0 < intent.usd <= 100_000_000:
            bare = re.findall(
                r"\bbudget(?: is| of|:)?\s+([0-9,]+(?:\.\d{1,2})?)(?=\s*$|[.!?]$)",
                money_text,
            )
            if (
                len(bare) == 1
                and not re.search(r"[$€£]|\b(?:usd|eur|gbp|cad|aud|inr)\b", money_text)
                and (
                    bare[0].replace(",", "").isdigit()
                    and int(bare[0].replace(",", "")) == intent.usd
                )
            ):
                money = trip_budget(canonical + f" USD {intent.usd:.2f}", today)
        if money:
            canonical += f" USD {money['amount']:.2f}"
            if money["scope"] == "person" or (
                intent.per_person and not re.search("whole|total|group", text)
            ):
                canonical += " per person"
            count = money["travelers"] or intent.travelers
            if 1 <= count <= 99:
                canonical += f" {count} people"
        avoid = intent.avoid_hikes or re.search(
            r"wheelchair|limited mobility|no hik|easy walks only|accessible", text
        )
        if avoid:
            canonical += " no hiking, check accessibility"
        location = island or "hawaii_island"
        available = available_sources(docs, location)
        pool = {
            key: available[key]
            for key, *_ in OUTINGS[location]
            if key in available and not (avoid and key in {"crater", "falls", "head"})
        }
        slots = days - 1 if days == 2 else max(1, days - 2)
        return {
            "intent": intent,
            "island": island,
            "canonical": canonical,
            "pool": pool,
            "hits": {},
            "rounds": 0,
            "slots": slots,
        }

    def retrieve(state):
        remaining = {k: v for k, v in state["pool"].items() if k not in state["hits"]}
        topics = tuple({v.metadata["topic"] for v in remaining.values()})
        query = Subquery(
            state["intent"].search[:180] if not state["rounds"] else "other outings",
            None,
            topics,
        )
        found = Services(remaining).search(query)
        return {
            "hits": {**state["hits"], **{d.id: d for d in found}},
            "rounds": state["rounds"] + 1,
        }

    def compose(state):
        hits = state["hits"]
        if not hits:
            raise ValueError("No current evidence")
        payload = {
            "question": question,
            "slots": min(len(hits), state["slots"]),
            "records": [{"id": k, "text": v.page_content} for k, v in hits.items()],
        }
        draft = models.generate.invoke(
            {"payload": json.dumps(payload, ensure_ascii=False)}
        )
        stops = safe_stops(draft, hits, payload["slots"])
        answer = itinerary(
            {"question": state["canonical"], "island": state["island"]},
            docs,
            stops=stops,
        )
        tips = {s.id: s.suggestion for s in stops}
        for day in answer["itinerary"]["days"]:
            if day["sources"]:
                day["suggestion"] = tips[day["sources"][0]]
        return {
            "result": {
                **answer,
                "route": "itinerary",
                "trace": ["extract"]
                + ["retrieve"] * state["rounds"]
                + ["generate", "validate"],
                "rounds": state["rounds"],
                "ai": f"{models.label} + reviewed sources",
                "gaps": ["current prices", "availability", "daily weather"],
            }
        }

    graph = StateGraph(State)
    graph.add_node("extract", extract)
    graph.add_node("retrieve", retrieve)
    graph.add_node("generate", compose)
    graph.add_edge(START, "extract")
    graph.add_conditional_edges(
        "extract", lambda s: END if "result" in s else "retrieve"
    )
    graph.add_conditional_edges(
        "retrieve",
        lambda s: (
            "retrieve"
            if s["rounds"] < 2 and len(s["hits"]) < min(s["slots"], len(s["pool"]))
            else "generate"
        ),
    )
    graph.add_edge("generate", END)
    with tracing_context(enabled=False):
        return graph.compile().invoke({"rounds": 0})["result"]
