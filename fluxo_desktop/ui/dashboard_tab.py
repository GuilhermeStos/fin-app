from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDateEdit,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..constants import BUCKET_DESCRIPTIONS, BUCKET_LABELS
from ..formatters import current_month_key, format_currency_brl
from ..models import BudgetBucket, TransactionType
from ..repository import FinanceRepository
from ..summary import get_monthly_summary
from .helpers import month_key_from_qdate, qdate_from_month_key


class DashboardTab(QWidget):
    def __init__(self, repository: FinanceRepository) -> None:
        super().__init__()
        self.repository = repository
        self.selected_month = current_month_key()
        self._bucket_labels: dict[BudgetBucket, dict[str, QLabel]] = {}
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        period_box = QGroupBox("Periodo")
        period_layout = QFormLayout(period_box)
        self.month_edit = QDateEdit(qdate_from_month_key(self.selected_month))
        self.month_edit.setDisplayFormat("MM/yyyy")
        self.month_edit.setCalendarPopup(True)
        self.month_edit.dateChanged.connect(self._on_month_changed)
        period_layout.addRow("Mes de referencia", self.month_edit)
        layout.addWidget(period_box)

        summary_grid = QGridLayout()
        self.balance_value = self._create_metric_card(summary_grid, 0, 0, "Saldo consolidado")
        self.budget_value = self._create_metric_card(summary_grid, 0, 1, "Base do orcamento")
        self.income_value = self._create_metric_card(summary_grid, 1, 0, "Receitas do mes")
        self.expense_value = self._create_metric_card(summary_grid, 1, 1, "Despesas do mes")
        layout.addLayout(summary_grid)

        bucket_layout = QHBoxLayout()
        for bucket in BudgetBucket:
            box = QGroupBox(BUCKET_LABELS[bucket])
            bucket_form = QFormLayout(box)
            description = QLabel(BUCKET_DESCRIPTIONS[bucket])
            description.setWordWrap(True)
            description.setProperty("role", "muted")

            actual = QLabel("-")
            cap = QLabel("-")
            variance = QLabel("-")

            bucket_form.addRow(description)
            bucket_form.addRow("Gasto atual", actual)
            bucket_form.addRow("Limite", cap)
            bucket_form.addRow("Diferenca", variance)
            self._bucket_labels[bucket] = {"actual": actual, "cap": cap, "variance": variance}
            bucket_layout.addWidget(box)
        layout.addLayout(bucket_layout)

        recent_box = QGroupBox("Ultimos lancamentos do periodo")
        recent_layout = QVBoxLayout(recent_box)
        self.recent_table = QTableWidget(0, 5)
        self.recent_table.setHorizontalHeaderLabels(["Data", "Descricao", "Categoria", "Bloco/Origem", "Valor"])
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.recent_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.recent_table.horizontalHeader().setStretchLastSection(True)
        recent_layout.addWidget(self.recent_table)
        layout.addWidget(recent_box)

    def _create_metric_card(self, grid: QGridLayout, row: int, column: int, title: str) -> QLabel:
        frame = QFrame()
        frame.setObjectName("CardFrame")
        box = QVBoxLayout(frame)
        eyebrow = QLabel(title)
        eyebrow.setProperty("role", "eyebrow")
        value = QLabel("-")
        value.setProperty("role", "metric")
        box.addWidget(eyebrow)
        box.addWidget(value)
        box.addStretch(1)
        grid.addWidget(frame, row, column)
        return value

    def _on_month_changed(self) -> None:
        self.selected_month = month_key_from_qdate(self.month_edit.date())
        self.refresh_data()

    def refresh_data(self) -> None:
        settings = self.repository.get_settings()
        transactions = self.repository.list_transactions()
        monthly_plans = self.repository.list_monthly_plans()
        summary = get_monthly_summary(
            month=self.selected_month,
            settings=settings,
            transactions=transactions,
            monthly_plans=monthly_plans,
        )

        self.balance_value.setText(format_currency_brl(summary.current_balance))
        self.budget_value.setText(
            f"{format_currency_brl(summary.budget_basis)} | Planejado {format_currency_brl(summary.planned_base_income)}"
        )
        self.income_value.setText(format_currency_brl(summary.total_income))
        self.expense_value.setText(format_currency_brl(summary.total_expenses))

        for bucket in BudgetBucket:
            self._bucket_labels[bucket]["actual"].setText(format_currency_brl(summary.actual_by_bucket[bucket]))
            self._bucket_labels[bucket]["cap"].setText(format_currency_brl(summary.caps_by_bucket[bucket]))
            self._bucket_labels[bucket]["variance"].setText(format_currency_brl(summary.variance_by_bucket[bucket]))

        categories = {category.id: category for category in self.repository.list_categories()}
        recent_transactions = self.repository.list_transactions(month=self.selected_month, limit=6)
        self.recent_table.setRowCount(len(recent_transactions))
        for row_index, transaction in enumerate(recent_transactions):
            secondary = (
                BUCKET_LABELS[transaction.bucket]
                if transaction.type == TransactionType.EXPENSE and transaction.bucket
                else (transaction.income_source.value.capitalize() if transaction.income_source else "-")
            )
            amount_prefix = "-" if transaction.type == TransactionType.EXPENSE else "+"
            category_name = categories.get(transaction.category_id).name if transaction.category_id in categories else "-"
            values = [
                transaction.date,
                transaction.description,
                category_name,
                secondary,
                f"{amount_prefix}{format_currency_brl(transaction.amount)}",
            ]
            for column_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)
                self.recent_table.setItem(row_index, column_index, item)
        self.recent_table.resizeColumnsToContents()
