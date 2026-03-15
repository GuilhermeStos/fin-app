from __future__ import annotations

from fluxo_desktop.formatters import format_month_label
from fluxo_desktop.models import AppSettings, TransactionType
from fluxo_desktop.repository import FinanceRepository
from fluxo_desktop.ui.main_window import MainWindow


def make_repo(tmp_path) -> FinanceRepository:
    repository = FinanceRepository(tmp_path / "fluxo.sqlite3")
    repository.initialize()
    repository.save_settings(
        AppSettings(
            starting_balance=1000.0,
            default_monthly_income=5000.0,
            currency="BRL",
            locale="pt-BR",
            completed_onboarding=True,
        )
    )
    return repository


def test_reference_month_syncs_across_shell_pages(tmp_path, app) -> None:
    repository = make_repo(tmp_path)
    window = MainWindow(repository)

    window.set_reference_month("2026-05")
    app.processEvents()

    assert window.reference_month == "2026-05"
    assert window.dashboard_page.reference_month == "2026-05"
    assert window.transactions_page.reference_month == "2026-05"
    assert window.planning_page.reference_month == "2026-05"
    assert window.month_badge.text() == format_month_label("2026-05")
    assert window.transactions_page.month_badge.text() == format_month_label("2026-05")
    assert window.planning_page.reference_month_badge.text() == format_month_label("2026-05")

    window.close()


def test_dashboard_quick_actions_route_to_correct_workspace(tmp_path, app) -> None:
    repository = make_repo(tmp_path)
    window = MainWindow(repository)

    window.dashboard_page.new_income_button.click()
    app.processEvents()
    assert window.current_page_key() == "transactions"
    assert window.transactions_page.current_entry_mode() == TransactionType.INCOME

    window.switch_page("overview")
    window.dashboard_page.new_expense_button.click()
    app.processEvents()
    assert window.current_page_key() == "transactions"
    assert window.transactions_page.current_entry_mode() == TransactionType.EXPENSE

    window.switch_page("overview")
    window.dashboard_page.adjust_plan_button.click()
    app.processEvents()
    assert window.current_page_key() == "planning"

    window.close()
