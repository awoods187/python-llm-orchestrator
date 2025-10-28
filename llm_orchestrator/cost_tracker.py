"""Cost tracking for LLM API usage."""

import csv
import json
import logging
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class UsageRecord:
    """Single API usage record."""

    timestamp: datetime
    provider: str
    model: str
    tokens: Dict[str, int]  # {"prompt": X, "completion": Y, "total": Z}
    cost: float
    session_id: str


class CostTracker:
    """Tracks LLM usage and costs."""

    # Pricing table (dollars per million tokens)
    # Updated as of implementation date - verify current pricing
    PRICING = {
        "openai": {
            "gpt-4": {"input": 30.0, "output": 60.0},
            "gpt-4-turbo": {"input": 10.0, "output": 30.0},
            "gpt-4-turbo-preview": {"input": 10.0, "output": 30.0},
            "gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
            "gpt-3.5-turbo-16k": {"input": 3.0, "output": 4.0},
        },
        "anthropic": {
            "claude-3-opus-20240229": {"input": 15.0, "output": 75.0},
            "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0},
            "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25},
            "claude-2.1": {"input": 8.0, "output": 24.0},
            "claude-2.0": {"input": 8.0, "output": 24.0},
            "claude-instant-1.2": {"input": 0.8, "output": 2.4},
        },
        "gemini": {
            "gemini-pro": {"input": 0.5, "output": 1.5},
            "gemini-pro-vision": {"input": 0.5, "output": 1.5},
        },
    }

    def __init__(self, enabled: bool = True, log_path: str = "./llm_costs.log") -> None:
        """Initialize cost tracker.

        Args:
            enabled: Whether cost tracking is enabled
            log_path: Path to log file for usage records
        """
        self.enabled = enabled
        self.log_path = log_path
        self.records: List[UsageRecord] = []
        logger.info(
            f"Cost tracker initialized (enabled={enabled}, log_path={log_path})"
        )

    def log_usage(
        self,
        provider: str,
        model: str,
        tokens: Dict[str, int],
        session_id: str,
    ) -> None:
        """Log API usage with cost calculation.

        Args:
            provider: Provider name (openai, anthropic, gemini)
            model: Model identifier
            tokens: Token usage dict with "prompt", "completion", "total"
            session_id: Session identifier for grouping requests
        """
        if not self.enabled:
            return

        cost = self._calculate_cost(provider, model, tokens)

        record = UsageRecord(
            timestamp=datetime.now(),
            provider=provider,
            model=model,
            tokens=tokens,
            cost=cost,
            session_id=session_id,
        )

        self.records.append(record)
        self._write_to_log(record)

        logger.debug(
            f"Logged usage: {provider}/{model} - "
            f"{tokens['total']} tokens - ${cost:.4f}"
        )

    def _calculate_cost(
        self,
        provider: str,
        model: str,
        tokens: Dict[str, int],
    ) -> float:
        """Calculate cost based on pricing table.

        Args:
            provider: Provider name
            model: Model identifier
            tokens: Token usage dict

        Returns:
            Cost in dollars
        """
        pricing = self.PRICING.get(provider, {}).get(model)

        if not pricing:
            logger.warning(
                f"No pricing data for {provider}/{model}, cost will be $0.00"
            )
            return 0.0

        input_cost = (tokens.get("prompt", 0) / 1_000_000) * pricing["input"]
        output_cost = (tokens.get("completion", 0) / 1_000_000) * pricing["output"]

        return input_cost + output_cost

    def _write_to_log(self, record: UsageRecord) -> None:
        """Write usage record to log file.

        Args:
            record: Usage record to write
        """
        try:
            log_entry = {
                "timestamp": record.timestamp.isoformat(),
                "provider": record.provider,
                "model": record.model,
                "tokens": record.tokens,
                "cost": f"${record.cost:.6f}",
                "session_id": record.session_id,
            }

            with open(self.log_path, "a") as f:
                f.write(json.dumps(log_entry) + "\n")

        except Exception as e:
            logger.error(f"Failed to write to log file: {e}")

    def get_session_cost(self, session_id: str) -> float:
        """Get total cost for specific session.

        Args:
            session_id: Session identifier

        Returns:
            Total cost in dollars
        """
        total = sum(r.cost for r in self.records if r.session_id == session_id)
        logger.debug(f"Session {session_id} total cost: ${total:.4f}")
        return total

    def get_usage_report(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> Dict:
        """Generate usage report with aggregations.

        Args:
            start_date: Filter records after this date (inclusive)
            end_date: Filter records before this date (inclusive)

        Returns:
            Dictionary with usage statistics
        """
        # Filter by date range
        filtered_records = self.records

        if start_date:
            filtered_records = [r for r in filtered_records if r.timestamp >= start_date]

        if end_date:
            filtered_records = [r for r in filtered_records if r.timestamp <= end_date]

        # Calculate aggregations
        total_cost = sum(r.cost for r in filtered_records)
        total_tokens = sum(r.tokens["total"] for r in filtered_records)

        # Group by provider
        by_provider: Dict[str, Dict] = {}
        for record in filtered_records:
            if record.provider not in by_provider:
                by_provider[record.provider] = {
                    "cost": 0.0,
                    "tokens": 0,
                    "requests": 0,
                }

            by_provider[record.provider]["cost"] += record.cost
            by_provider[record.provider]["tokens"] += record.tokens["total"]
            by_provider[record.provider]["requests"] += 1

        # Group by model
        by_model: Dict[str, Dict] = {}
        for record in filtered_records:
            model_key = f"{record.provider}/{record.model}"
            if model_key not in by_model:
                by_model[model_key] = {
                    "cost": 0.0,
                    "tokens": 0,
                    "requests": 0,
                }

            by_model[model_key]["cost"] += record.cost
            by_model[model_key]["tokens"] += record.tokens["total"]
            by_model[model_key]["requests"] += 1

        # Group by session
        by_session: Dict[str, Dict] = {}
        for record in filtered_records:
            if record.session_id not in by_session:
                by_session[record.session_id] = {
                    "cost": 0.0,
                    "tokens": 0,
                    "requests": 0,
                }

            by_session[record.session_id]["cost"] += record.cost
            by_session[record.session_id]["tokens"] += record.tokens["total"]
            by_session[record.session_id]["requests"] += 1

        report = {
            "summary": {
                "total_cost": total_cost,
                "total_tokens": total_tokens,
                "total_requests": len(filtered_records),
                "date_range": {
                    "start": start_date.isoformat() if start_date else None,
                    "end": end_date.isoformat() if end_date else None,
                },
            },
            "by_provider": by_provider,
            "by_model": by_model,
            "by_session": by_session,
        }

        logger.info(
            f"Generated usage report: {len(filtered_records)} records, "
            f"${total_cost:.4f} total cost"
        )

        return report

    def export_to_csv(self, output_path: str) -> None:
        """Export usage records to CSV.

        Args:
            output_path: Path to output CSV file
        """
        try:
            with open(output_path, "w", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "timestamp",
                    "provider",
                    "model",
                    "prompt_tokens",
                    "completion_tokens",
                    "total_tokens",
                    "cost",
                    "session_id",
                ])

                for record in self.records:
                    writer.writerow([
                        record.timestamp.isoformat(),
                        record.provider,
                        record.model,
                        record.tokens["prompt"],
                        record.tokens["completion"],
                        record.tokens["total"],
                        f"${record.cost:.4f}",
                        record.session_id,
                    ])

            logger.info(f"Exported {len(self.records)} records to {output_path}")

        except Exception as e:
            logger.error(f"Failed to export to CSV: {e}")
            raise

    def clear_records(self) -> None:
        """Clear all in-memory usage records.

        Note: This does not delete the log file.
        """
        count = len(self.records)
        self.records.clear()
        logger.info(f"Cleared {count} usage records from memory")
