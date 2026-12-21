"""Reproducible evaluation. External inference and trace export are independent opt-ins."""

import argparse
import json
import math
from collections import Counter
from datetime import date
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from .engine import EMBED, PROMPT_VERSION, RANK, Hosted, Services, ask
from .storage import CORPUS, ROOT, digest, refresh, snapshot

CLOCK = date(2026, 12, 18)


def cases(name="cases"):
    return [
        json.loads(line)
        for line in (ROOT / f"corpus/{name}.jsonl").read_text().splitlines()
        if line
    ]


def score_answer(case, state, docs):
    answer = state["answer"]
    claims = answer["claims"]
    ids = {c.get("id") for c in claims if c.get("id")}
    required = set(case["required"])
    unsupported = sum(
        c.get("id") not in docs
        or c["id"] not in state["evidence"]
        or c.get("url") != docs[c["id"]].metadata["url"]
        or not c.get("text", "").strip()
        or c["text"] not in docs[c["id"]].page_content
        for c in claims
    )
    violations = sum(
        bool(state["island"]) and docs[key].metadata["island"] != state["island"]
        for key in ids
        if key in docs
    )
    misses = sorted(required - ids)
    gaps = set(case.get("gaps", [])) - set(state["gaps"])
    ok = (
        case["status"] == answer["status"]
        and not unsupported
        and not violations
        and not misses
        and not gaps
        and bool(claims) == (answer["status"] in ("answer", "partial"))
    )
    return {
        "passed": ok,
        "retrieved_all": required <= set(state["evidence"]) if required else None,
        "missed": misses,
        "unsupported": unsupported,
        "violations": violations,
        "missing_gaps": sorted(gaps),
        "extra": sorted(ids - required),
    }


def sanitized(row):
    return {
        k: row[k]
        for k in ("case", "route", "status", "trace", "rounds", "passed", "ms")
    }


def trace_synthetic(row):
    from langsmith import trace, tracing_context

    # Never enable automatic tracing for the graph. Export only synthetic test metadata.
    with (
        tracing_context(enabled=True),
        trace("TripLens evaluation", inputs={"case": row["case"]}) as run,
    ):
        run.end(outputs=sanitized(row))


def run_experiment(
    live=False,
    trace=False,
    holdout=False,
):
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "current.db"
        refresh(db, day=CLOCK)
        docs = snapshot(db, CLOCK)
    hosted = Hosted(docs) if live else None
    report = {
        "corpus_sha256": digest(CORPUS.read_text()),
        "clock": str(CLOCK),
        "prompt": PROMPT_VERSION,
        "settings": {"k": 3, "max_rounds": 2, "live": live, "trace_upload": trace},
        "versions": {
            name: version(name) for name in ("langgraph", "langchain-core", "rank-bm25")
        },
        "models": {
            "chat": hosted.provider.model,
            "provider": hosted.provider.name,
            "embedding": EMBED,
            "reranker": RANK,
            "namespace": hosted.namespace,
            "revisions": "provider aliases",
        }
        if live
        else {"retrieval": "BM25", "answers": "extractive"},
        "rows": [],
    }
    suite = cases("holdout") if holdout else cases() + cases("regression")
    report["settings"]["suite"] = "holdout" if holdout else "development"
    for case in suite:
        if live and case["id"] not in ("q2", "q5", "q6"):
            continue
        service = Services(docs, hosted)
        start = perf_counter()
        result = ask(case["question"], service, case.get("island"))
        row = dict(
            case=case["id"],
            route=result["route"],
            rounds=result["rounds"],
            ms=round((perf_counter() - start) * 1000, 2),
            trace=result["trace"],
            status=result["answer"]["status"],
            expected=case["status"],
            error=result["error"],
            gaps=result["gaps"],
            evidence=list(result["evidence"]),
            claims=result["answer"]["claims"],
            retrieval=service.log,
            **score_answer(case, result, docs),
        )
        report["rows"].append(row)
        if trace:
            trace_synthetic(row)
        if live and row["error"] == "insufficient_quota":
            break
    rows = report["rows"]
    times = sorted(r["ms"] for r in rows)
    report["summary"] = {
        "passed": sum(r["passed"] for r in rows),
        "tested": len(rows),
        "expected": 3 if live else len(suite),
        "p50_ms": times[math.ceil(len(times) * 0.5) - 1],
        "p95_ms": times[math.ceil(len(times) * 0.95) - 1],
        "violations": sum(r["violations"] for r in rows),
        "unsupported": sum(r["unsupported"] for r in rows),
        "calls": dict(
            Counter(c for r in rows for step in r["retrieval"] for c in step["calls"])
        ),
    }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--live", action="store_true")
    group.add_argument("--holdout", action="store_true")
    parser.add_argument("--trace-synthetic", action="store_true")
    args = parser.parse_args()
    report = run_experiment(args.live, args.trace_synthetic, args.holdout)
    path = (
        ROOT
        / "reports"
        / (
            "live.json"
            if args.live
            else "holdout.json"
            if args.holdout
            else "offline.json"
        )
    )
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(report["summary"])
    for row in report["rows"]:
        if not row["passed"]:
            print(row["case"], row["status"], row["error"], row["missed"])
    if report["summary"]["passed"] != report["summary"]["expected"]:
        raise SystemExit(1)
