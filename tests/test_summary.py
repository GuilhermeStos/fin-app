from __future__ import annotations

from fluxo_desktop.models import (
    AppSettings,
    BudgetBucket,
    IncomeSource,
    MonthlyPlan,
    Transaction,
    TransactionType,
)
from fluxo_desktop.summary import get_monthly_summary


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


def settings() -> AppSettings:
    return AppSettings(
        starting_balance=1000.0,
        default_monthly_income=5000.0,
        currency="BRL",
        locale="pt-BR",
        completed_onboarding=True,
    )


def test_planned_income_generates_60_20_20_caps() -> None:
    summary = get_monthly_summary(month="2026-03", settings=settings(), transactions=[], monthly_plans=[])
    assert summary.caps_by_bucket[BudgetBucket.NECESSIDADES] == 3000.0
    assert summary.caps_by_bucket[BudgetBucket.INVESTIMENTOS] == 1000.0
    assert summary.caps_by_bucket[BudgetBucket.LAZER] == 1000.0


def test_extra_income_increases_budget_basis() -> None:
    summary = get_monthly_summary(
        month="2026-03",
        settings=settings(),
        monthly_plans=[],
        transactions=[
            make_transaction(
                id="txn-2",
                type=TransactionType.INCOME,
                amount=500.0,
                income_source=IncomeSource.EXTRA,
            )
        ],
    )
    assert summary.budget_basis == 5500.0
    assert summary.caps_by_bucket[BudgetBucket.NECESSIDADES] == 3300.0


def test_base_income_does_not_duplicate_budget_cap() -> None:
    summary = get_monthly_summary(
        month="2026-03",
        settings=settings(),
        monthly_plans=[],
        transactions=[
            make_transaction(
                id="txn-3",
                type=TransactionType.INCOME,
                amount=5000.0,
                income_source=IncomeSource.BASE,
            )
        ],
    )
    assert summary.budget_basis == 5000.0
    assert summary.current_balance == 6000.0


def test_other_month_transactions_do_not_leak() -> None:
    summary_march = get_monthly_summary(
        month="2026-03",
        settings=settings(),
        monthly_plans=[],
        transactions=[
            make_transaction(id="txn-4", amount=1000.0, bucket=BudgetBucket.NECESSIDADES, date="2026-03-05"),
            make_transaction(id="txn-5", amount=900.0, bucket=BudgetBucket.LAZER, date="2026-04-05"),
        ],
    )
    summary_april = get_monthly_summary(
        month="2026-04",
        settings=settings(),
        monthly_plans=[],
        transactions=[
            make_transaction(id="txn-4", amount=1000.0, bucket=BudgetBucket.NECESSIDADES, date="2026-03-05"),
            make_transaction(id="txn-5", amount=900.0, bucket=BudgetBucket.LAZER, date="2026-04-05"),
        ],
    )
    assert summary_march.actual_by_bucket[BudgetBucket.LAZER] == 0.0
    assert summary_april.actual_by_bucket[BudgetBucket.LAZER] == 900.0


def test_monthly_override_changes_cap() -> None:
    summary = get_monthly_summary(
        month="2026-03",
        settings=settings(),
        monthly_plans=[MonthlyPlan(month="2026-03", planned_base_income=6500.0)],
        transactions=[],
    )
    assert summary.planned_base_income == 6500.0
    assert summary.caps_by_bucket[BudgetBucket.NECESSIDADES] == 3900.0
