from __future__ import annotations

from fluxo_desktop.models import (
    BudgetBucket,
    IncomeSource,
    MonthlySummary,
    Transaction,
    TransactionType,
)
from fluxo_desktop.ui.chart_data import build_bucket_comparison_series, build_daily_flow_series


def make_transaction(**overrides) -> Transaction:
    base = {
        "id": overrides.get("id", "txn-1"),
        "date": overrides.get("date", "2026-03-10"),
        "type": overrides.get("type", TransactionType.EXPENSE),
        "amount": overrides.get("amount", 0.0),
        "description": overrides.get("description", "Lancamento"),
        "category_id": overrides.get("category_id", "lazer"),
        "bucket": overrides.get("bucket", None),
        "income_source": overrides.get("income_source", None),
        "created_at": overrides.get("created_at", "2026-03-10T10:00:00+00:00"),
        "updated_at": overrides.get("updated_at", "2026-03-10T10:00:00+00:00"),
    }
    return Transaction(**base)


def test_build_bucket_comparison_series_keeps_bucket_order_and_values() -> None:
    summary = MonthlySummary(
        month="2026-03",
        planned_base_income=5000.0,
        extra_income=300.0,
        budget_basis=5300.0,
        caps_by_bucket={
            BudgetBucket.NECESSIDADES: 3180.0,
            BudgetBucket.INVESTIMENTOS: 1060.0,
            BudgetBucket.LAZER: 1060.0,
        },
        actual_by_bucket={
            BudgetBucket.NECESSIDADES: 2100.0,
            BudgetBucket.INVESTIMENTOS: 250.0,
            BudgetBucket.LAZER: 480.0,
        },
        variance_by_bucket={
            BudgetBucket.NECESSIDADES: 1080.0,
            BudgetBucket.INVESTIMENTOS: 810.0,
            BudgetBucket.LAZER: 580.0,
        },
        total_income=5300.0,
        total_expenses=2830.0,
        current_balance=2470.0,
    )

    points = build_bucket_comparison_series(summary)

    assert [point.bucket for point in points] == list(BudgetBucket)
    assert [point.cap for point in points] == [3180.0, 1060.0, 1060.0]
    assert [point.actual for point in points] == [2100.0, 250.0, 480.0]
    assert [point.variance for point in points] == [1080.0, 810.0, 580.0]


def test_build_daily_flow_series_groups_transactions_by_day() -> None:
    transactions = [
        make_transaction(
            id="income-1",
            date="2026-03-02",
            type=TransactionType.INCOME,
            amount=2000.0,
            income_source=IncomeSource.BASE,
        ),
        make_transaction(
            id="expense-1",
            date="2026-03-02",
            type=TransactionType.EXPENSE,
            amount=150.0,
            bucket=BudgetBucket.NECESSIDADES,
        ),
        make_transaction(
            id="expense-2",
            date="2026-03-15",
            type=TransactionType.EXPENSE,
            amount=75.0,
            bucket=BudgetBucket.LAZER,
        ),
        make_transaction(
            id="other-month",
            date="2026-04-01",
            type=TransactionType.INCOME,
            amount=500.0,
            income_source=IncomeSource.EXTRA,
        ),
    ]

    points = build_daily_flow_series(transactions, "2026-03")

    assert [point.label for point in points] == ["02/03", "15/03"]
    assert [point.income for point in points] == [2000.0, 0.0]
    assert [point.expense for point in points] == [150.0, 75.0]
