from __future__ import annotations

from dataclasses import dataclass

from ..constants import BUCKET_LABELS
from ..formatters import format_date_label, month_key_from_date, round_currency
from ..models import BudgetBucket, MonthlySummary, Transaction, TransactionType


@dataclass(slots=True, frozen=True)
class BucketChartPoint:
    bucket: BudgetBucket
    label: str
    cap: float
    actual: float
    variance: float


@dataclass(slots=True, frozen=True)
class DailyFlowPoint:
    label: str
    income: float
    expense: float


def build_bucket_comparison_series(summary: MonthlySummary) -> list[BucketChartPoint]:
    return [
        BucketChartPoint(
            bucket=bucket,
            label=BUCKET_LABELS[bucket],
            cap=round_currency(summary.caps_by_bucket[bucket]),
            actual=round_currency(summary.actual_by_bucket[bucket]),
            variance=round_currency(summary.variance_by_bucket[bucket]),
        )
        for bucket in BudgetBucket
    ]


def build_daily_flow_series(transactions: list[Transaction], month: str) -> list[DailyFlowPoint]:
    grouped: dict[str, dict[str, float]] = {}
    for transaction in transactions:
        if month_key_from_date(transaction.date) != month:
            continue
        bucket = grouped.setdefault(transaction.date, {"income": 0.0, "expense": 0.0})
        if transaction.type == TransactionType.INCOME:
            bucket["income"] += transaction.amount
        else:
            bucket["expense"] += transaction.amount

    points: list[DailyFlowPoint] = []
    for date in sorted(grouped):
        points.append(
            DailyFlowPoint(
                label=format_date_label(date)[:5],
                income=round_currency(grouped[date]["income"]),
                expense=round_currency(grouped[date]["expense"]),
            )
        )
    return points
