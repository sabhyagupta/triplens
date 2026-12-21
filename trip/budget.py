"""Deterministic trip calculations. Never infer a fare or lodging price."""

import calendar
import re
from datetime import date
from decimal import Decimal

MONTHS = {name.lower(): i for i, name in enumerate(calendar.month_abbr) if i}
MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DAY = r"\d{1,2}(?:st|nd|rd|th)?"
DATE_PART = rf"{MONTH}\s*{DAY}|{DAY}\s*{MONTH}|{DAY}"
DATES = re.compile(
    rf"\b(?P<first>{DATE_PART})"
    rf"(?:,?\s+(?P<year>20\d\d))?\s*(?:to|through|until|and|[-–—])\s*"
    rf"(?P<last>{DATE_PART})\b"
    r"(?:,?\s+(?P<endyear>20\d\d))?"
)
NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?"
AMOUNT = re.compile(
    rf"(?:\$|\busd\b)\s*({NUMBER})|\b({NUMBER})\s*(?:\$|usd\b|dollars\b)"
)


def travel_dates(text, today):
    match = DATES.search(text)
    if not match:
        return None
    first, last, year, endyear = match.group("first", "last", "year", "endyear")
    months = [re.search(MONTH, part) for part in (first, last)]
    if not any(months):
        return None
    start_month, end_month = [
        MONTHS[(part or months[1 - i])[0][:3]] for i, part in enumerate(months)
    ]
    start_day, end_day = [int(re.search(r"\d+", part)[0]) for part in (first, last)]
    rollover = int(end_month < start_month)
    if year:
        start_year = int(year)
    elif endyear:
        start_year = int(endyear) - rollover
    else:
        start_year = today.year + int(
            (start_month, start_day) < (today.month, today.day)
        )
    try:
        start = date(start_year, start_month, start_day)
        end = date(
            int(endyear) if endyear else start_year + rollover, end_month, end_day
        )
    except ValueError:
        return None
    if end < start:
        return None
    return start, end


def trip_budget(question, today=None):
    text = question.casefold()
    if not re.search(
        r"\b(?:budget|trip|vacation|holiday|plan|planning|itinerary|travel|visiting)\b",
        text,
    ):
        return None
    if re.search(
        r"\b(?:cad|aud|nzd|sgd|hkd)\b|(?:ca|au|c|a)\$|per (?:day|night)|daily budget",
        text,
    ):
        return None
    amounts = AMOUNT.findall(DATES.sub(" ", text))
    dates = travel_dates(text, today or date.today())
    if len(amounts) != 1 or not dates:
        return None
    total = Decimal(amounts[0][0].replace(",", "") or amounts[0][1].replace(",", ""))
    if not 0 < total <= 100_000_000:
        return None
    start, end = dates
    nights = (end - start).days
    days = nights + 1
    count = re.search(r"\b(\d{1,2})\s+(?:people|adults|travell?ers|of us)\b", text)
    scope = (
        "person" if re.search(r"per person|each person|per traveler", text) else "group"
    )
    return {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "days": days,
        "nights": nights,
        "amount": float(total),
        "currency": "USD",
        "scope": scope,
        "travelers": max(1, int(count[1])) if count else None,
        "daily": float(round(total / days, 2)),
    }


def budget_answer(plan):
    start, end = (date.fromisoformat(plan[k]) for k in ("from", "to"))
    span = (
        f"{start:%b} {start.day}–{end.day}, {end.year}"
        if (start.year, start.month) == (end.year, end.month)
        else f"{start:%b %d, %Y} – {end:%b %d, %Y}"
    )
    scope = "per person" if plan["scope"] == "person" else "for the whole group"
    return {
        "status": "partial",
        "claims": [],
        "budget": plan,
        "message": f"{span} covers {plan['days']} days and {plan['nights']} nights. "
        f"Assuming USD {scope}, ${plan['amount']:,.2f} averages ${plan['daily']:,.2f} per day "
        "before flights and lodging. Actual prices and availability are unverified.",
    }
