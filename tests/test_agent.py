from datetime import date
from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient

from trip.agent import run
from trip.ai_schema import Draft, Intent, Stop
from trip.api import create_app
from trip.providers import Provider
from trip.storage import refresh, snapshot


@pytest.fixture
def models():
    m = Mock(label="OpenRouter")
    m.parse.invoke.return_value = Intent(
        kind="trip",
        island="hawaii_island",
        start="2027-01-26",
        end="2027-01-31",
        usd=4000,
        travelers=2,
        per_person=False,
        avoid_hikes=True,
        search="royal grounds",
    )
    m.generate.invoke.return_value = Draft(
        stops=[
            Stop(id="refuge", suggestion="Take your time exploring the royal grounds.")
        ]
    )
    return m


def test_agent(tmp_path, models):
    db = tmp_path / "test.db"
    refresh(db, day=date(2026, 12, 20))
    result = run(
        "Six days starting January 26 with $4000 for two, culture and gentle walks",
        None,
        snapshot(db, date(2026, 12, 20)),
        models,
    )
    assert result["budget"]["amount"] == 4000
    assert result["budget"]["travelers"] == 2
    assert len(result["itinerary"]["days"]) == 6
    day = result["itinerary"]["days"][1]
    assert day["sources"] == ["refuge"] and "royal grounds" in day["suggestion"]
    assert "crater" not in models.generate.invoke.call_args.args[0]["payload"]
    assert result["rounds"] <= 2
    assert models.parse.invoke.call_count == models.generate.invoke.call_count == 1


def test_two_rounds(tmp_path, models):
    db = tmp_path / "test.db"
    refresh(db, day=date(2026, 12, 20))
    models.parse.invoke.return_value.avoid_hikes = False
    with patch("trip.itinerary.date") as clock:
        clock.today.return_value = date(2026, 12, 20)
        result = run(
            "Trip Jan 26–31 $3200", None, snapshot(db, date(2026, 12, 20)), models
        )
    assert result["rounds"] == 2
    assert result["budget"]["amount"] == 3200


@pytest.mark.parametrize("failure", ["invented", "crater", "head", "timeout", "price"])
def test_safe_fallback(tmp_path, models, failure):
    if failure == "timeout":
        models.parse.invoke.side_effect = TimeoutError("private provider details")
    elif failure == "price":
        models.generate.invoke.return_value.stops[0].suggestion = "Tickets are $12"
    else:
        models.generate.invoke.return_value.stops[0].id = failure
    with (
        patch("trip.agent.Models", return_value=models),
        TestClient(
            create_app(
                tmp_path / "service.db",
                ai=True,
                provider=Provider.from_settings(
                    {"OPENROUTER_API_KEY": "dummy", "LLM_PROVIDER": "openrouter"}
                ),
            )
        ) as client,
    ):
        q = {"question": "plan a trip in Jan 26-jan31 and budget is 4000$"}
        assert "ai" not in client.post("/ask", json=q).json()
        models.parse.invoke.assert_not_called()
        result = client.post("/ask", json={**q, "ai": True}).json()
        assert result["fallback"] and "ai" not in result
        assert "private provider details" not in str(result)
        assert result["budget"]["daily"] == 666.67


def test_limit(tmp_path, models):
    models.parse.invoke.side_effect = TimeoutError()
    with (
        patch("trip.agent.Models", return_value=models),
        TestClient(
            create_app(
                tmp_path / "service.db",
                ai=True,
                provider=Provider.from_settings(
                    {"OPENROUTER_API_KEY": "dummy", "LLM_PROVIDER": "openrouter"}
                ),
            )
        ) as client,
    ):
        for _ in range(11):
            answer = client.post(
                "/ask", json={"question": "Trip Jan26-Jan31", "ai": True}
            ).json()
        assert "hourly" in answer["fallback"]
        assert models.parse.invoke.call_count == 10
