"""Build one dated, single-island draft from reviewed local evidence."""

import re
from datetime import date, timedelta
from decimal import ROUND_DOWN, Decimal

from langchain_core.documents import Document

from .budget import budget_answer, travel_dates, trip_budget
from .storage import status

ISLANDS = {"hawaii_island": "Hawaiʻi Island", "maui": "Maui", "oahu": "Oʻahu"}
# Supplemental, manually reviewed planner notes. No change to the vector index.
NOTES_REVIEWED = "2026-12-20"
NOTES = {
    "kaloko": (
        "hawaii_island",
        "Kaloko-Honokōhau",
        "https://www.nps.gov/kaho/planyourvisit/things2do.htm",
        "Kaloko-Honokōhau has trails and opportunities to watch wildlife near the coast.",
    ),
    "puhe": (
        "hawaii_island",
        "Puʻukoholā Heiau",
        "https://www.nps.gov/puhe/planyourvisit/things2do.htm",
        "Puʻukoholā Heiau offers outdoor walks and indoor exhibits on Hawaiian history.",
    ),
    "volcano_weather": (
        "hawaii_island",
        "Kīlauea weather",
        "https://www.nps.gov/havo/planyourvisit/weather.htm",
        "Kīlauea’s summit can be cool and wet in any season. Bring a warm layer and a rain shell.",
    ),
    "iao": (
        "maui",
        "ʻĪao Valley",
        "https://dlnr.hawaii.gov/dsp/hiking/maui/iao-needle-lookout-trail-and-ethnobotanical-loop/",
        "A paved walk leads to a view of ʻĪao Needle. Nonresidents should arrange an entry reservation in advance.",
    ),
    "makena": (
        "maui",
        "Mākena State Park",
        "https://dlnr.hawaii.gov/dsp/parks/maui/makena-state-park/0/",
        "Mākena State Park has a white sand beach with views of the Puʻu Olaʻi cinder cone.",
    ),
    "head": (
        "oahu",
        "Diamond Head",
        "https://dlnr.hawaii.gov/dsp/parks/oahu/diamond-head-state-monument/",
        "Diamond Head’s summit route includes steep stairs. Nonresidents need entry and parking reservations.",
    ),
    "pali": (
        "oahu",
        "Nuʻuanu Pali",
        "https://dlnr.hawaii.gov/dsp/parks/oahu/nuuanu-pali-state-wayside/",
        "The Nuʻuanu Pali lookout faces windward Oʻahu. Strong winds are common.",
    ),
    "gallery": (
        "oahu",
        "Pearl Harbor galleries",
        "https://www.nps.gov/perl/planyourvisit/things2do.htm",
        "The Pearl Harbor visitor center includes two history galleries and a theater.",
    ),
}

# Each entry is a proposed outing, not an availability claim.
OUTINGS = {
    "hawaii_island": [
        (
            "kaloko",
            "Start on the Kona coast",
            "Walk a coastal trail at Kaloko-Honokōhau before lunch. Leave the afternoon free for wildlife watching.",
        ),
        (
            "refuge",
            "Explore the Royal Grounds",
            "Take the self-guided walk at Puʻuhonua o Hōnaunau. Allow time for the crushed coral and lava rock surface.",
        ),
        (
            "crater",
            "Hike Kīlauea Iki",
            "Set aside the day for Hawaiʻi Volcanoes National Park. If conditions allow, descend through rainforest to the crater floor. Expect a demanding climb back.",
        ),
        (
            "puhe",
            "Visit Puʻukoholā Heiau",
            "Start with the museum exhibits, then walk outside if the weather cooperates. Check visitor center hours first.",
        ),
    ],
    "maui": [
        (
            "iao",
            "Walk through ʻĪao Valley",
            "Start at the lookout trail and explore the botanical loop. Check entry reservations before setting out.",
        ),
        (
            "makena",
            "Slow down at Mākena",
            "Plan a shoreline walk with views of Puʻu Olaʻi. Keep the afternoon open.",
        ),
        (
            "falls",
            "Follow the Pīpīwai Trail",
            "Reserve the day for Kīpahulu. The Waimoku Falls viewpoint is two miles each way, with about 800 feet of ascent on the way out.",
        ),
        (
            "summit",
            "Explore Haleakalā",
            "Plan a daytime summit visit. Take warm layers and switch to a low-elevation day if conditions change.",
        ),
    ],
    "oahu": [
        (
            "head",
            "Walk Diamond Head",
            "Plan a morning summit walk if you are comfortable with steep stairs. Check advance booking requirements first.",
        ),
        (
            "memorial",
            "Visit Pearl Harbor",
            "Spend the morning at the national memorial. Read about the 1941 attack, then leave time for reflection.",
        ),
        (
            "pali",
            "Look out over windward Oʻahu",
            "Visit Nuʻuanu Pali if conditions allow. Keep the afternoon free for a relaxed meal.",
        ),
        (
            "gallery",
            "Explore the history galleries",
            "Use the visitor center galleries and theater for an indoor day. Check program times before going.",
        ),
    ],
}


def request_dates(text):
    if not re.search(
        r"\b(?:trip|vacation|holiday|itinerary|budget|plan|planning|travel|visiting)\b",
        text,
    ):
        return None
    return travel_dates(text, date.today())


def spending(budget):
    # Illustrative caps, not estimates of vendor prices.
    total = Decimal(str(budget["amount"])) * (
        (budget["travelers"] or 1) if budget["scope"] == "person" else 1
    )

    def cap(share):
        return (total * Decimal(share)).quantize(Decimal("0.01"), rounding=ROUND_DOWN)

    flights, reserve, daily = cap("0.30"), cap("0.10"), cap("0.20")
    lodging = total - flights - reserve - daily
    if not budget["nights"]:
        daily += lodging
        lodging = Decimal(0)
    return {
        "air": float(flights),
        "reserve": float(reserve),
        "lodging": float(lodging),
        "nightly": float(
            (lodging / max(budget["nights"], 1)).quantize(
                Decimal("0.01"), rounding=ROUND_DOWN
            )
        ),
        "local": float(daily),
        "daily": float(
            (daily / budget["days"]).quantize(Decimal("0.01"), rounding=ROUND_DOWN)
        ),
    }


def available_sources(docs, island):
    available = {
        k: v for k, v in docs.items() if v.metadata["island"] in {island, "statewide"}
    }
    for key, (location, title, url, text) in NOTES.items():
        if location != island:
            continue
        doc = Document(
            id=key,
            page_content=text,
            metadata={
                "title": title,
                "url": url,
                "island": location,
                "topic": "climate" if key == "volcano_weather" else "sightseeing",
                "reviewed": NOTES_REVIEWED,
            },
        )
        if status(doc, date.today()) == "eligible":
            available[key] = doc
    return available


def itinerary(state, docs, *, stops=None):
    question = state["question"]
    start, end = request_dates(question.casefold())
    days = (end - start).days + 1
    if days > 60:
        return {
            "status": "clarify",
            "claims": [],
            "message": "Choose a planning window of 60 days or less.",
        }
    budget = trip_budget(question)
    island = state["island"] or "hawaii_island"
    if island not in ISLANDS:
        return {
            "status": "insufficient",
            "claims": [],
            "message": "Choose Hawaiʻi Island, Maui or Oʻahu for a reviewed itinerary.",
        }
    available = available_sources(docs, island)
    claims = {}

    def cite(key):
        doc = available[key]
        claims[key] = {
            "id": key,
            "text": doc.page_content,
            "url": doc.metadata["url"],
            "reviewed": doc.metadata.get("reviewed_at") or doc.metadata["reviewed"],
        }
        return key

    dates = [start + timedelta(days=i) for i in range(days)]
    cold = any(d.month in (11, 12, 1, 2, 3, 4) for d in dates)
    weather_ids = [
        cite(k)
        for k in ("season", "rain", "volcano_weather", "summit")
        if k in available
    ]
    if "season" not in available:
        weather = "No current seasonal summary is available. Check the forecast before committing to outdoor plans."
    elif cold:
        weather = (
            "A reasonable choice for a flexible sightseeing trip. Winter brings more frequent rainstorms and cloud cover. "
            "If dry beach days are essential, these dates are a less reliable fit. Check local forecasts before each outing."
        )
    else:
        weather = (
            "A reasonable choice for outdoor sightseeing during the warmer May–October season. "
            "Keep a flexible day for local showers and check conditions before hiking."
        )
    if "volcano_weather" in available:
        weather += " " + available["volcano_weather"].page_content
    elif "summit" in available:
        weather += " Pack layers for the colder Haleakalā summit."
    options = [o for o in OUTINGS[island] if o[0] in available]
    text = question.casefold()
    if re.search(r"wheelchair|limited mobility|no hik|easy walks only", text):
        options = [o for o in options if o[0] not in {"crater", "falls", "head"}]
    if days <= 5:
        preferred = {"hawaii_island": "crater", "maui": "falls", "oahu": "memorial"}[
            island
        ]
        options.sort(key=lambda item: item[0] != preferred)
    if stops is not None:
        allowed = {item[0]: item for item in options}
        if any(stop.id not in allowed for stop in stops):
            raise ValueError("Ineligible outing")
        options = [allowed[stop.id] for stop in stops]
    flex = [
        (
            "Weather backup",
            "Move a rain-delayed outing here. If nothing slipped, spend a slow morning near your lodging and leave the afternoon unbooked.",
        ),
        (
            "Stay close to your base",
            "Explore your neighborhood on foot, pick up supplies and review the rest of your spending.",
        ),
        (
            "An open day",
            "Choose a favorite stop to revisit or leave the day unscheduled. Check current conditions first.",
        ),
    ]
    schedule = []
    for i, d in enumerate(dates):
        refs = []
        if days >= 3 and i == 0:
            title, detail = (
                "Arrive and settle in",
                "Check in, get groceries and confirm transport. Keep the evening free for a simple meal near your lodging.",
            )
        elif days >= 2 and i == days - 1:
            title, detail = (
                "Departure",
                "Have breakfast near your base, check out and leave a buffer for returning transport and reaching the airport.",
            )
        elif options:
            key, title, detail = options.pop(0)
            refs.append(cite(key))
            if key == "crater" and "rim" in available:
                detail += " Consider The Rim at Volcano House afterward if the menu and price work for you. Confirm availability directly."
                refs.append(cite("rim"))
        else:
            title, detail = flex[0]
            flex.append(flex.pop(0))
        schedule.append(
            {"date": d.isoformat(), "title": title, "detail": detail, "sources": refs}
        )

    response = (
        budget_answer(budget)
        if budget
        else {
            "status": "partial",
            "message": f"{days} days and {days - 1} nights. Enter a single total budget in USD for a spending plan.",
        }
    )
    if budget:
        limits = spending(budget)
        response["message"] += (
            f" One way to cap group spending is ${limits['air']:,.0f} for flights, "
            f"${limits['lodging']:,.0f} for lodging, ${limits['local']:,.0f} for local costs "
            f"and ${limits['reserve']:,.0f} in reserve."
        )
    response["claims"] = list(claims.values())
    response["itinerary"] = {
        "island": island,
        "name": ISLANDS[island],
        "suggested": not state["island"],
        "weather": weather,
        "weather_sources": weather_ids,
        "days": schedule,
        "nights": days - 1,
        "spending": limits if budget else None,
        "assumption": "A single-island draft to avoid inter-island transfers. Confirm holiday hours, access and reservations before booking.",
    }
    if re.search(r"wheelchair|limited mobility|step.free|accessible", text):
        response["itinerary"]["assumption"] += (
            " Accessibility is unverified. Confirm the route meets your mobility needs before choosing an outing."
        )
    return response
