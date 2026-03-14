from __future__ import annotations

from pathlib import Path

from fluxo_desktop.models import AppSettings, BudgetBucket, IncomeSource, TransactionType
from fluxo_desktop.repository import FinanceRepository
from fluxo_desktop.summary import get_monthly_summary


def make_repo(tmp_path: Path) -> FinanceRepository:
    repository = FinanceRepository(tmp_path / "fluxo.sqlite3")
    repository.initialize()
    return repository


def test_initialize_seeds_settings_and_categories(tmp_path: Path) -> None:
    repository = make_repo(tmp_path)
    settings = repository.get_settings()
    categories = repository.list_categories()
    assert settings.currency == "BRL"
    assert settings.completed_onboarding is False
    assert len(categories) >= 7


def test_edit_and_delete_transaction_recompose_summary(tmp_path: Path) -> None:
    repository = make_repo(tmp_path)
    repository.save_settings(
        AppSettings(
            starting_balance=1000.0,
            default_monthly_income=5000.0,
            currency="BRL",
            locale="pt-BR",
            completed_onboarding=True,
        )
    )
    transaction_id = repository.save_transaction(
        transaction_id=None,
        date="2026-03-10",
        transaction_type=TransactionType.EXPENSE,
        amount=800.0,
        description="Mercado",
        category_id="alimentacao",
        bucket=BudgetBucket.NECESSIDADES,
        income_source=None,
    )
    repository.save_transaction(
        transaction_id=transaction_id,
        date="2026-03-10",
        transaction_type=TransactionType.EXPENSE,
        amount=650.0,
        description="Mercado ajustado",
        category_id="alimentacao",
        bucket=BudgetBucket.NECESSIDADES,
        income_source=None,
    )
    summary = get_monthly_summary(
        month="2026-03",
        settings=repository.get_settings(),
        transactions=repository.list_transactions(),
        monthly_plans=repository.list_monthly_plans(),
    )
    assert summary.actual_by_bucket[BudgetBucket.NECESSIDADES] == 650.0

    repository.delete_transaction(transaction_id)
    summary_after_delete = get_monthly_summary(
        month="2026-03",
        settings=repository.get_settings(),
        transactions=repository.list_transactions(),
        monthly_plans=repository.list_monthly_plans(),
    )
    assert summary_after_delete.actual_by_bucket[BudgetBucket.NECESSIDADES] == 0.0
    assert summary_after_delete.current_balance == 1000.0


def test_inactive_categories_do_not_show_in_active_list(tmp_path: Path) -> None:
    repository = make_repo(tmp_path)
    repository.toggle_category("lazer", False)
    active_categories = repository.list_categories(active_only=True)
    assert all(category.active for category in active_categories)
    assert all(category.id != "lazer" for category in active_categories)


def test_onboarding_state_persists(tmp_path: Path) -> None:
    repository = make_repo(tmp_path)
    repository.save_settings(
        AppSettings(
            starting_balance=250.0,
            default_monthly_income=4200.0,
            currency="BRL",
            locale="pt-BR",
            completed_onboarding=True,
        )
    )
    settings = repository.get_settings()
    assert settings.completed_onboarding is True
    assert settings.starting_balance == 250.0


def test_extra_income_is_reflected_in_summary_from_repository(tmp_path: Path) -> None:
    repository = make_repo(tmp_path)
    repository.save_settings(
        AppSettings(
            starting_balance=0.0,
            default_monthly_income=5000.0,
            currency="BRL",
            locale="pt-BR",
            completed_onboarding=True,
        )
    )
    repository.save_transaction(
        transaction_id=None,
        date="2026-03-04",
        transaction_type=TransactionType.INCOME,
        amount=500.0,
        description="Freela",
        category_id="receita",
        bucket=None,
        income_source=IncomeSource.EXTRA,
    )
    summary = get_monthly_summary(
        month="2026-03",
        settings=repository.get_settings(),
        transactions=repository.list_transactions(),
        monthly_plans=repository.list_monthly_plans(),
    )
    assert summary.extra_income == 500.0
    assert summary.budget_basis == 5500.0
