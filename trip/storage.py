"""Review policy and atomic publication of a local, curated snapshot."""

import hashlib
import json
import re
import sqlite3
import unicodedata
from contextlib import closing
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from langchain_core.documents import Document

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "corpus/hawaii.jsonl"
DB = ROOT / "data/triplens.sqlite3"
TOPIC_DAYS = {
    "restaurant": 30,
    "dining": 30,
    "hiking": 90,
    "sightseeing": 90,
    "attraction": 90,
    "local_experience": 90,
    "culture": 90,
    "climate": 365,
    "history": 365,
    "travel_season": 365,
}
SOURCE_DAYS = {("OpenStreetMap contributors via Geofabrik", "restaurant"): 14}
TRUSTED = {"NPS": "www.nps.gov", "NWS": "www.weather.gov"}


def review_date(metadata, as_of):
    raw = metadata.get("reviewed_at")
    if raw is None:
        raw = metadata.get("reviewed")
    if not isinstance(raw, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
        return None
    try:
        day = date.fromisoformat(raw)
    except ValueError:
        return None
    return day if day <= as_of else None


def status(doc, as_of):
    m = doc.metadata
    reviewed = review_date(m, as_of)
    topic = m.get("topic")
    days = SOURCE_DAYS.get((m.get("publisher"), topic), TOPIC_DAYS.get(topic))
    if reviewed is None or days is None or m.get("approved", True) is not True:
        return "quarantined"
    return "expired" if (as_of - reviewed).days >= days else "eligible"


def clean(text):
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    return "\n\n".join(
        " ".join(p.split()) for p in re.split(r"\n\s*\n", text.strip()) if p.strip()
    )


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def plan_refresh(previous, docs, as_of):
    actions = {}
    for doc in docs:
        key = (doc.metadata["publisher"], doc.metadata["id"])
        text = clean(doc.page_content)
        if not text or status(doc, as_of) != "eligible":
            action = "remove" if key in previous else "skip"
        elif key not in previous:
            action = "insert"
        else:
            action = "unchanged" if previous[key] == digest(text) else "update"
        actions[key] = action
    return actions


def trusted(row):
    url = urlparse(row["url"])
    return (
        row["publisher"] in TRUSTED
        and url.scheme == "https"
        and url.netloc == TRUSTED[row["publisher"]]
        and row.get("approved", True) is True
    )


def document(row):
    return Document(
        id=row["id"],
        page_content=clean(row["text"]),
        metadata={k: v for k, v in row.items() if k != "text"},
    )


def eligible(row, day):
    doc = document(row)
    return bool(doc.page_content and trusted(row) and status(doc, day) == "eligible")


def refresh(db=DB, path=CORPUS, day=None):
    """The curated file is a complete snapshot. Invalid batches never replace active data."""
    day = day or date.today()
    batch = {}
    for number, line in enumerate(path.read_text(encoding="utf8").splitlines(), 1):
        row = json.loads(line)
        if any(
            not isinstance(row.get(k), str) or not row[k].strip()
            for k in ("id", "publisher", "title", "island", "topic", "url")
        ) or not isinstance(row.get("text"), str):
            raise ValueError(f"Invalid section on line {number}")
        if row["id"] in batch:
            raise ValueError(f"Duplicate section on line {number}")
        batch[row["id"]] = row
    if not batch:
        raise ValueError("Empty download")
    db.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db)) as con, con:
        con.execute(
            "CREATE TABLE IF NOT EXISTS versions (id TEXT, revision TEXT, raw TEXT, PRIMARY KEY(id,revision))"
        )
        con.execute(
            "CREATE TABLE IF NOT EXISTS active (id TEXT PRIMARY KEY,revision TEXT)"
        )
        con.execute("BEGIN IMMEDIATE")
        old = dict(con.execute("SELECT id,revision FROM active"))
        current = {}
        for key, row in batch.items():
            raw = json.dumps(row, ensure_ascii=False, sort_keys=True)
            revision = digest(raw)
            con.execute(
                "INSERT OR IGNORE INTO versions VALUES (?,?,?)", (key, revision, raw)
            )
            if eligible(row, day):
                current[key] = revision
                if old.get(key) != revision:
                    con.execute(
                        "INSERT OR REPLACE INTO active VALUES (?,?)", (key, revision)
                    )
        for key in old.keys() - current.keys():
            con.execute("DELETE FROM active WHERE id=?", (key,))
    return {
        "active": len(current),
        "excluded": len(batch) - len(current),
        "changed": sum(old.get(k) != v for k, v in current.items()),
        "removed": len(old.keys() - current.keys()),
    }


def snapshot(db=DB, day=None):
    day = day or date.today()
    with closing(sqlite3.connect(db)) as con:
        rows = [
            json.loads(r[0])
            for r in con.execute(
                "SELECT raw FROM active JOIN versions USING(id,revision) ORDER BY id"
            )
        ]
    return {row["id"]: document(row) for row in rows if eligible(row, day)}


if __name__ == "__main__":
    print(refresh())
