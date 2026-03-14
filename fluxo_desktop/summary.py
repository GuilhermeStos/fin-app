from __future__ import annotations

from .constants import BUCKET_RATIOS
from .formatters import month_key_from_date, round_currency
from .models import AppSettings, BudgetBucket, MonthlyPlan, MonthlySummary, Transaction, TransactionType, IncomeSource


def empty_bucket_totals() -> dict[BudgetBucket, float]:
    return {
        BudgetBucket.NECESSIDADES: 0.0,
        BudgetBucket.INVESTIMENTOS: 0.0,
        BudgetBucket.LAZER: 0.0,
    }


def get_transactions_for_month(transactions: list[Transaction], month: str) -> list[Transaction]:
    return [transaction for transaction in transactions if month_key_from_date(transaction.date) == month]


def get_planned_base_income(month: str, settings: AppSettings, monthly_plans: list[MonthlyPlan]) -> float:
    for plan in monthly_plans:
        if plan.month == month:
            return round_currency(plan.planned_base_income)
    return round_currency(settings.default_monthly_income)


def get_bucket_total(transactions: list[Transaction], bucket: BudgetBucket) -> float:
    total = sum(
        transaction.amount
        for transaction in transactions
        if transaction.type == TransactionType.EXPENSE and transaction.bucket == bucket
    )
    return round_currency(total)


def _sum_transactions(transactions: list[Transaction], transaction_type: TransactionType) -> float:
    total = sum(transaction.amount for transaction in transactions if transaction.type == transaction_type)
    return round_currency(total)


def get_monthly_summary(
    *,
    month: str,
    settings: AppSettings,
    transactions: list[Transaction],
    monthly_plans: list[MonthlyPlan],
) -> MonthlySummary:
    month_transactions = get_transactions_for_month(transactions, month)
    planned_base_income = get_planned_base_income(month, settings, monthly_plans)
    extra_income = round_currency(
        sum(
            transaction.amount
            for transaction in month_transactions
            if transaction.type == TransactionType.INCOME and transaction.income_source == IncomeSource.EXTRA
        )
    )
    budget_basis = round_currency(planned_base_income + extra_income)
    actual_by_bucket = empty_bucket_totals()
    for bucket in actual_by_bucket:
        actual_by_bucket[bucket] = get_bucket_total(month_transactions, bucket)

    caps_by_bucket = empty_bucket_totals()
    variance_by_bucket = empty_bucket_totals()
    for bucket, ratio in BUCKET_RATIOS.items():
        caps_by_bucket[bucket] = round_currency(budget_basis * ratio)
        variance_by_bucket[bucket] = round_currency(caps_by_bucket[bucket] - actual_by_bucket[bucket])

    return MonthlySummary(
        month=month,
        planned_base_income=planned_base_income,
        extra_income=extra_income,
        budget_basis=budget_basis,
        caps_by_bucket=caps_by_bucket,
        actual_by_bucket=actual_by_bucket,
        variance_by_bucket=variance_by_bucket,
        total_income=_sum_transactions(month_transactions, TransactionType.INCOME),
        total_expenses=_sum_transactions(month_transactions, TransactionType.EXPENSE),
        current_balance=round_currency(
            settings.starting_balance
            + _sum_transactions(transactions, TransactionType.INCOME)
            - _sum_transactions(transactions, TransactionType.EXPENSE)
        ),
    )

