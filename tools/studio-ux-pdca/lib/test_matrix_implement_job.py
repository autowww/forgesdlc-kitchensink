"""Tests for Studio UX implement job Element protocol."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parent
sys.path.insert(0, str(LIB))

from implement_job import (  # noqa: E402
    JOB_SCHEMA,
    build_implement_job,
    extract_job_from_message,
    parse_implement_done_notice,
    parse_implement_operator_command,
    truncate_text,
    write_implement_job,
)
from matrix_messages import (  # noqa: E402
    build_implement_done_message,
    build_implement_question_message,
)


def test_truncate_text_adds_notice() -> None:
    body, truncated = truncate_text("x" * 9000, max_chars=100)
    assert truncated is True
    assert "truncated" in body


def test_build_implement_question_contains_job_fence() -> None:
    job = build_implement_job(
        forge_run_id="frun_test",
        consumer_id="forge-market",
        campaign_id="camp",
        page_slug="graph-default",
        iteration=1,
        rank=1,
        total=2,
        repo_root="/tmp/repo",
        cycle_dir="/tmp/cycle",
        plan_path="/tmp/repo/plan.md",
    )
    msg = build_implement_question_message(
        consumer_id="forge-market",
        page_slug="graph-default",
        campaign_id="camp",
        job=job,
        plan_excerpt="# Plan\n\nDo one thing.",
        cycle_ref="pages/graph-default/iter-001",
        mention_operator=False,
    )
    assert "IMPLEMENT?" in msg
    assert JOB_SCHEMA in msg
    parsed = extract_job_from_message(msg)
    assert parsed is not None
    assert parsed["job_id"] == job["job_id"]


def test_random_chat_not_job() -> None:
    assert extract_job_from_message("hey forgeadmin can you check this page?") is None
    assert parse_implement_operator_command("looks good to me") is None


def test_implement_done_nested_scores() -> None:
    done = build_implement_done_message(
        consumer_id="forge-market",
        page_slug="tickers",
        job_id="sux-job-test",
        passed=False,
        scores={
            "before": {"overall": 100},
            "after": {"overall": 97},
            "pytest_ok": False,
            "playwright_ok": True,
        },
        gates={"pytest_ok": False, "playwright_ok": True, "dual_wiki_ok": True, "passed": False},
    )
    assert "100" in done
    assert "97" in done
    assert "pytest FAIL" in done


def test_implement_done_not_parsed_as_question() -> None:
    done = build_implement_done_message(
        consumer_id="forge-market",
        page_slug="graph-default",
        job_id="sux-job-test",
        passed=True,
        scores={"before_overall": 70, "after_overall": 82},
    )
    assert parse_implement_done_notice(done) is not None
    assert extract_job_from_message(done) is None
    assert parse_implement_operator_command(done) is None


def test_operator_commands() -> None:
    assert parse_implement_operator_command("implement") == {"command": "implement"}
    assert parse_implement_operator_command("hold please") == {"command": "hold"}
    assert parse_implement_operator_command("retry") == {"command": "retry"}
    assert parse_implement_operator_command("abort") == {"command": "abort"}


def test_write_implement_job_roundtrip(tmp_path: Path) -> None:
    job = build_implement_job(
        forge_run_id="frun_test",
        consumer_id="forge-market",
        campaign_id="camp",
        page_slug="graph-default",
        iteration=1,
        rank=1,
        total=1,
        repo_root=tmp_path,
        cycle_dir=tmp_path,
        plan_path=tmp_path / "plan.md",
    )
    path = write_implement_job(tmp_path, job)
    loaded = json.loads(path.read_text(encoding="utf-8"))
    assert loaded["schema"] == JOB_SCHEMA
