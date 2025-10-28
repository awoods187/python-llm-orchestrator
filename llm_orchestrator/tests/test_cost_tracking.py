"""Tests for cost tracking."""

import csv
from datetime import datetime

import pytest

from llm_orchestrator.cost_tracker import CostTracker, UsageRecord


def test_cost_calculation_openai() -> None:
    """Test cost calculation accuracy for OpenAI."""
    tracker = CostTracker(enabled=True)

    # Test GPT-4 pricing: $30/1M input, $60/1M output
    tokens = {"prompt": 1000, "completion": 500, "total": 1500}

    cost = tracker._calculate_cost("openai", "gpt-4", tokens)

    expected_cost = (1000 / 1_000_000 * 30.0) + (500 / 1_000_000 * 60.0)
    assert cost == pytest.approx(expected_cost, rel=1e-6)


def test_cost_calculation_anthropic() -> None:
    """Test cost calculation accuracy for Anthropic."""
    tracker = CostTracker(enabled=True)

    # Test Claude Opus pricing: $15/1M input, $75/1M output
    tokens = {"prompt": 2000, "completion": 1000, "total": 3000}

    cost = tracker._calculate_cost("anthropic", "claude-3-opus-20240229", tokens)

    expected_cost = (2000 / 1_000_000 * 15.0) + (1000 / 1_000_000 * 75.0)
    assert cost == pytest.approx(expected_cost, rel=1e-6)


def test_cost_calculation_unknown_model() -> None:
    """Test cost calculation for unknown model returns 0."""
    tracker = CostTracker(enabled=True)

    tokens = {"prompt": 1000, "completion": 500, "total": 1500}
    cost = tracker._calculate_cost("unknown", "unknown-model", tokens)

    assert cost == 0.0


def test_log_usage() -> None:
    """Test logging usage."""
    tracker = CostTracker(enabled=True)

    tokens = {"prompt": 100, "completion": 50, "total": 150}
    tracker.log_usage(
        provider="openai",
        model="gpt-4",
        tokens=tokens,
        session_id="test-session",
    )

    assert len(tracker.records) == 1
    record = tracker.records[0]

    assert record.provider == "openai"
    assert record.model == "gpt-4"
    assert record.tokens == tokens
    assert record.session_id == "test-session"
    assert record.cost > 0


def test_log_usage_disabled() -> None:
    """Test that logging is skipped when disabled."""
    tracker = CostTracker(enabled=False)

    tokens = {"prompt": 100, "completion": 50, "total": 150}
    tracker.log_usage(
        provider="openai",
        model="gpt-4",
        tokens=tokens,
        session_id="test-session",
    )

    assert len(tracker.records) == 0


def test_session_cost_aggregation() -> None:
    """Test per-session cost tracking."""
    tracker = CostTracker(enabled=True)

    # Log multiple requests with same session_id
    session_id = "test-session-1"
    tokens = {"prompt": 1000, "completion": 500, "total": 1500}

    for _ in range(3):
        tracker.log_usage(
            provider="openai",
            model="gpt-4",
            tokens=tokens,
            session_id=session_id,
        )

    # Log request with different session
    tracker.log_usage(
        provider="openai",
        model="gpt-4",
        tokens=tokens,
        session_id="different-session",
    )

    session_cost = tracker.get_session_cost(session_id)

    # Should be 3x the cost of one request
    single_cost = tracker._calculate_cost("openai", "gpt-4", tokens)
    assert session_cost == pytest.approx(single_cost * 3, rel=1e-6)


def test_csv_export(tmp_path) -> None:
    """Test CSV export format."""
    tracker = CostTracker(enabled=True)

    # Log some usage
    tracker.log_usage(
        provider="openai",
        model="gpt-4",
        tokens={"prompt": 100, "completion": 50, "total": 150},
        session_id="session-1",
    )

    tracker.log_usage(
        provider="anthropic",
        model="claude-3-opus-20240229",
        tokens={"prompt": 200, "completion": 100, "total": 300},
        session_id="session-1",
    )

    # Export to CSV
    output_path = tmp_path / "usage.csv"
    tracker.export_to_csv(str(output_path))

    # Read and verify CSV
    with open(output_path) as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 2

    # Check first row
    assert rows[0]["provider"] == "openai"
    assert rows[0]["model"] == "gpt-4"
    assert rows[0]["prompt_tokens"] == "100"
    assert rows[0]["completion_tokens"] == "50"
    assert rows[0]["total_tokens"] == "150"
    assert rows[0]["session_id"] == "session-1"
    assert "$" in rows[0]["cost"]


def test_usage_report() -> None:
    """Test usage report generation."""
    tracker = CostTracker(enabled=True)

    # Log usage from multiple sessions and providers
    tracker.log_usage(
        provider="openai",
        model="gpt-4",
        tokens={"prompt": 1000, "completion": 500, "total": 1500},
        session_id="session-1",
    )

    tracker.log_usage(
        provider="openai",
        model="gpt-3.5-turbo",
        tokens={"prompt": 2000, "completion": 1000, "total": 3000},
        session_id="session-1",
    )

    tracker.log_usage(
        provider="anthropic",
        model="claude-3-opus-20240229",
        tokens={"prompt": 1500, "completion": 750, "total": 2250},
        session_id="session-2",
    )

    report = tracker.get_usage_report()

    # Check summary
    assert "summary" in report
    assert report["summary"]["total_requests"] == 3
    assert report["summary"]["total_tokens"] == 1500 + 3000 + 2250
    assert report["summary"]["total_cost"] > 0

    # Check by provider
    assert "by_provider" in report
    assert "openai" in report["by_provider"]
    assert "anthropic" in report["by_provider"]
    assert report["by_provider"]["openai"]["requests"] == 2
    assert report["by_provider"]["anthropic"]["requests"] == 1

    # Check by model
    assert "by_model" in report
    assert "openai/gpt-4" in report["by_model"]
    assert "openai/gpt-3.5-turbo" in report["by_model"]

    # Check by session
    assert "by_session" in report
    assert "session-1" in report["by_session"]
    assert "session-2" in report["by_session"]
    assert report["by_session"]["session-1"]["requests"] == 2
    assert report["by_session"]["session-2"]["requests"] == 1


def test_usage_report_date_filtering() -> None:
    """Test usage report with date filtering."""
    tracker = CostTracker(enabled=True)

    # Create records with different timestamps (simulated)
    record1 = UsageRecord(
        timestamp=datetime(2024, 1, 1, 12, 0, 0),
        provider="openai",
        model="gpt-4",
        tokens={"prompt": 100, "completion": 50, "total": 150},
        cost=0.005,
        session_id="session-1",
    )

    record2 = UsageRecord(
        timestamp=datetime(2024, 1, 15, 12, 0, 0),
        provider="openai",
        model="gpt-4",
        tokens={"prompt": 100, "completion": 50, "total": 150},
        cost=0.005,
        session_id="session-1",
    )

    record3 = UsageRecord(
        timestamp=datetime(2024, 2, 1, 12, 0, 0),
        provider="openai",
        model="gpt-4",
        tokens={"prompt": 100, "completion": 50, "total": 150},
        cost=0.005,
        session_id="session-1",
    )

    tracker.records = [record1, record2, record3]

    # Filter to January only
    report = tracker.get_usage_report(
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 31),
    )

    assert report["summary"]["total_requests"] == 2


def test_clear_records() -> None:
    """Test clearing usage records."""
    tracker = CostTracker(enabled=True)

    # Log some usage
    tracker.log_usage(
        provider="openai",
        model="gpt-4",
        tokens={"prompt": 100, "completion": 50, "total": 150},
        session_id="session-1",
    )

    assert len(tracker.records) == 1

    tracker.clear_records()

    assert len(tracker.records) == 0
