from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class BudgetBucket(StrEnum):
    NECESSIDADES = "necessidades"
    INVESTIMENTOS = "investimentos"
    LAZER = "lazer"


class TransactionType(StrEnum):
    INCOME = "income"
    EXPENSE = "expense"


class IncomeSource(StrEnum):
    BASE = "base"
    EXTRA = "extra"


@dataclass(slots=True)
class Transaction:
    id: str
    date: str
    type: TransactionType
    amount: float
    description: str
    category_id: str
    bucket: BudgetBucket | None
    income_source: IncomeSource | None
    created_at: str
    updated_at: str


@dataclass(slots=True)
class Category:
    id: str
    name: str
    color: str
    icon: str | None
    active: bool
    created_at: str
    updated_at: str


@dataclass(slots=True)
class AppSettings:
    starting_balance: float
    default_monthly_income: float
    currency: str
    locale: str
    completed_onboarding: bool


@dataclass(slots=True)
class MonthlyPlan:
    month: str
    planned_base_income: float


@dataclass(slots=True)
class MonthlySummary:
    month: str
    planned_base_income: float
    extra_income: float
    budget_basis: float
    caps_by_bucket: dict[BudgetBucket, float]
    actual_by_bucket: dict[BudgetBucket, float]
    variance_by_bucket: dict[BudgetBucket, float]
    total_income: float
    total_expenses: float
    current_balance: float

