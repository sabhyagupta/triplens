import json
from datetime import UTC, timedelta
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from trip import evaluate
from trip.api import create_app
from trip.engine import Services, ask
from trip.evaluate import CLOCK, cases, score_answer
from trip.storage import CORPUS, document, refresh, review_date, snapshot, status


@pytest.fixture
def docs(tmp_path):
    db = tmp_path / "fixture.db"
    assert refresh(db, day=CLOCK)["active"] == 9
    return snapshot(db, CLOCK)


@pytest.mark.parametrize(
    "case", cases() + cases("regression"), ids=lambda row: row["id"]
)
def test_questions(case, docs):
    result = ask(case["question"], Services(docs))
    assert score_answer(case, result, docs)["passed"]
    assert {c["id"] for c in result["answer"]["claims"]} == set(case["required"])
    assert result["rounds"] <= 2
    if case["id"] in ("q5", "linked"):
        assert result["rounds"] == 2
        assert result["history"][1].park == "Hawaiʻi Volcanoes National Park"


def test_expiry_and_rollback(tmp_path):
    db = tmp_path / "versions.db"
    source = tmp_path / "source.jsonl"
    source.write_text(CORPUS.read_text())
    refresh(db, source, CLOCK)
    assert refresh(db, source, CLOCK)["changed"] == 0
    assert "rim" in snapshot(db, CLOCK + timedelta(days=29))
    assert "rim" not in snapshot(db, CLOCK + timedelta(days=30))
    source.write_text("{")
    with pytest.raises(ValueError):
        refresh(db, source, CLOCK)
    assert len(snapshot(db, CLOCK)) == 9
    row = json.loads(CORPUS.read_text().splitlines()[0])
    source.write_text(json.dumps(dict(row, approved=False)))
    assert refresh(db, source, CLOCK)["removed"] == 9
    assert not snapshot(db, CLOCK)
    assert review_date({"reviewed_at": "bad", "reviewed": str(CLOCK)}, CLOCK) is None
    assert status(document(dict(row, reviewed="2026-12-19")), CLOCK) == "quarantined"


def test_citation_and_failure(docs):
    case = cases()[1]
    state = ask(case["question"], Services(docs))
    del state["answer"]["claims"][0]["url"]
    assert not score_answer(case, state, docs)["passed"]
    service = Services(docs)
    service.search = Mock(side_effect=ConnectionError)
    answer = ask(case["question"], service)["answer"]
    assert answer["status"] == "error" and not answer["claims"]


def test_hosted_mock(docs):
    hosted = Mock()
    hosted.dense.side_effect = lambda q, p: p
    hosted.rank.side_effect = lambda q, p: p
    hosted.select.side_effect = lambda q, p: p
    result = ask(cases()[4]["question"], Services(docs, hosted))
    assert result["rounds"] == 2 and result["answer"]["status"] == "answer"
    hosted.select.side_effect = RuntimeError("sensitive details")
    answer = ask(cases()[4]["question"], Services(docs, hosted))["answer"]
    assert answer["status"] == "error" and not answer["claims"]
    assert "sensitive" not in str(answer)


def test_tracing_off(monkeypatch):
    upload = Mock()
    monkeypatch.setattr(evaluate, "trace_synthetic", upload)
    report = evaluate.run_experiment()
    upload.assert_not_called()
    assert report["summary"]["passed"] == 15
    assert set(evaluate.sanitized(report["rows"][0])) == {
        "case",
        "route",
        "status",
        "trace",
        "ms",
        "rounds",
        "passed",
    }


def test_widget_and_api(tmp_path):
    from datetime import datetime

    corpus = tmp_path / "current.jsonl"
    today = datetime.now(UTC).date().isoformat()
    corpus.write_text(CORPUS.read_text().replace(str(CLOCK), today))
    with TestClient(create_app(tmp_path / "service.db", corpus)) as client:
        assert "Ask TripLens" in client.get("/").text
        assert client.get("/health").json()["active"] == 9
        assert client.post("/ask", json={"question": "   "}).status_code == 422
        assert (
            client.post(
                "/ask", json={"question": "restaurant", "island": "maui"}
            ).json()["status"]
            == "insufficient"
        )
        result = client.post("/ask", json={"question": cases()[4]["question"]}).json()
        assert result["rounds"] == 2 and len(result["claims"]) == 2
        corpus.write_text(
            "\n".join(
                line
                for line in corpus.read_text().splitlines()
                if '"id":"rim"' not in line
            )
        )
        assert (
            client.post("/ask", json={"question": cases()[4]["question"]}).json()[
                "status"
            ]
            == "partial"
        )


def test_dated_budget():
    from trip.budget import trip_budget

    q = "i sm plsnning st trip to Hawaii, between 25 dec to 31 dec my budget is 3000$"
    service = Services({})
    result = ask(q, service)
    assert not service.log and result["rounds"] == 0
    assert "428.57" in result["answer"]["message"]
    assert "duration" not in result["gaps"]
    for question in (
        q,
        "Trip December 25–31, 2026 $3,000",
        "Budget $3000 25-31 dec 2026",
    ):
        budget = trip_budget(question, CLOCK)
        assert budget["days"] == 7 and budget["nights"] == 6
        assert budget["amount"] == 3000 and budget["daily"] == 428.57
    rollover = trip_budget("Trip for 2 people Dec 25 to Jan 2 $3,000 per person", CLOCK)
    assert rollover["to"] == "2027-01-02" and rollover["amount"] == 3000
    assert rollover["travelers"] == 2 and rollover["scope"] == "person"
    assert trip_budget("Trip December 31–25 $3000", CLOCK) is None
    assert trip_budget("Trip 25-31 Dec $400 per night", CLOCK) is None
    assert trip_budget("Trip 25-31 Dec $400 and $300", CLOCK) is None


def test_budget_api_without_keys(tmp_path):
    with TestClient(create_app(tmp_path / "budget.db", live=True)) as client:
        response = client.post(
            "/ask", json={"question": "Trip to Hawaii, Dec 25 to Dec 31. Budget $3000."}
        )
        assert response.status_code == 200
        assert response.json()["budget"]["daily"] == 428.57


@pytest.mark.parametrize("selection", ["", None])
def test_all_islands_text_input(tmp_path, selection):
    with TestClient(create_app(tmp_path / "all.db")) as client:
        response = client.post(
            "/ask",
            json={
                "question": "i sm plsnning st trip to Hawaii, between 25 dec to 31 dec my budget is 3000$",
                "island": selection,
            },
        )
        assert response.status_code == 200
        assert response.json()["budget"]["daily"] == 428.57
        assert (
            client.post(
                "/ask", json={"question": "a hike", "island": "bogus"}
            ).status_code
            == 422
        )


def test_december_itinerary(docs):
    q = "i sm plsnning st trip to Hawaii, between 25 dec to 31 dec my budget is 3000$"
    result = ask(q, Services(docs))
    assert result["route"] == "itinerary"
    answer = result["answer"]
    plan = answer["itinerary"]
    assert plan["suggested"] and plan["island"] == "hawaii_island"
    assert [d["date"][5:] for d in plan["days"]] == [f"12-{i}" for i in range(25, 32)]
    assert "Winter" in plan["weather"] and "season" in plan["weather_sources"]
    assert {"crater", "refuge", "kaloko", "puhe"} <= {
        src for d in plan["days"] for src in d["sources"]
    }
    limits = plan["spending"]
    assert sum(limits[k] for k in ["air", "local", "reserve", "lodging"]) == 3000
    assert limits["nightly"] == 200
    assert any(day["title"] == "Weather backup" for day in plan["days"])
    assert not ask(q, Services(docs), "maui")["answer"]["itinerary"]["suggested"]


@pytest.mark.parametrize("island", ["maui", "hawaii_island", "oahu"])
def test_itinerary_variants(docs, island):
    answer = ask("Plan a trip June 8-12 with $2,000", Services(docs), island)["answer"]
    plan = answer["itinerary"]
    assert len(plan["days"]) == 5 and "warmer" in plan["weather"]
    assert plan["island"] == island
    assert all(
        docs[c["id"]].metadata["island"] in (island, "statewide")
        for c in answer["claims"]
        if c["id"] in docs
    )
    assert all(c["url"].startswith("https://") for c in answer["claims"])


def test_dates_without_amount(docs):
    result = ask("Plan a trip to Maui Dec 30 to Jan 2", Services(docs))
    assert len(result["answer"]["itinerary"]["days"]) == 4
    assert result["answer"]["itinerary"]["spending"] is None
    assert (
        ask("Plan a trip to Maui Dec 30 to Jan 2", Services(docs), "oahu")["route"]
        == "unsupported"
    )


def test_compact_january_dates():
    from trip.budget import trip_budget

    for question in (
        "plan a trip in Jan 26-jan31 and budget is 4000$",
        "Trip Jan26-Jan31 $4,000",
        "Trip 26Jan to 31Jan $4000",
    ):
        plan = trip_budget(question, CLOCK)
        assert (plan["from"], plan["to"]) == ("2027-01-26", "2027-01-31")
        assert (plan["days"], plan["nights"]) == (6, 5)
        assert plan["amount"] == 4000 and plan["daily"] == 666.67
    assert trip_budget("Trip Jan26-Jan32 $4000", CLOCK) is None
