"""Build the public site. Export only reviewed source fields and planner constants."""

import json
from datetime import UTC, datetime
from pathlib import Path

from trip import ai_schema, budget, itinerary, storage


def build(target):
    today = datetime.now(UTC).date()
    sources = {}
    for line in storage.CORPUS.read_text().splitlines():
        row = json.loads(line)
        if not storage.eligible(row, today):
            continue
        sources[row["id"]] = {
            "island": row["island"],
            "topic": row["topic"],
            "text": storage.clean(row["text"]),
            "url": row["url"],
            "reviewed": row.get("reviewed_at") or row["reviewed"],
        }
    notes = {}
    for key, (island, _, url, text) in itinerary.NOTES.items():
        topic = "climate" if key == "volcano_weather" else "sightseeing"
        notes[key] = {
            "island": island,
            "url": url,
            "text": text,
            "topic": topic,
            "reviewed": itinerary.NOTES_REVIEWED,
        }
    draft = ai_schema.Draft.model_json_schema()
    # Inline the reference for browsers with limited JSON Schema support.
    draft["properties"]["stops"]["items"] = draft.pop("$defs")["Stop"]
    data = {
        "parse": ai_schema.PARSE,
        "generate": ai_schema.GENERATE,
        "intentSchema": ai_schema.Intent.model_json_schema(),
        "draftSchema": draft,
        "sources": sources,
        "notes": notes,
        "windows": storage.TOPIC_DAYS,
        "islands": itinerary.ISLANDS,
        "outings": itinerary.OUTINGS,
        "months": budget.MONTHS,
        "month": budget.MONTH,
        "amount": budget.AMOUNT.pattern,
        "dates": budget.DATES.pattern.replace("(?P<", "(?<"),
    }
    root = Path(__file__).parent
    html = (storage.ROOT / "trip/index.html").read_text()
    assert html.count("<!-- browser-planner -->") == 1
    html = html.replace(
        "<!-- browser-planner -->", '<script src="./planner.js"></script>'
    )
    # Fail closed if the browser script fails to load, including on a shared origin.
    html = html.replace(
        "<head>",
        """<head><meta http-equiv="Content-Security-Policy" content="connect-src 'none'; form-action 'none'; base-uri 'none'">""",
    )
    html = html.replace(
        '<a href="/docs">API docs ↗</a>',
        '<a href="https://github.com/sabhyagupta/triplens">Project ↗</a>',
    )
    target.mkdir(exist_ok=True)
    (target / "index.html").write_text(html)
    (target / "planner.js").write_text(
        (root / "planner.js")
        .read_text()
        .replace("/*DATA*/null", json.dumps(data, ensure_ascii=False))
    )
    (target / ".nojekyll").touch()


if __name__ == "__main__":
    build(storage.ROOT / "site")
