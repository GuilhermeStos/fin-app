from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QVBoxLayout,
)

from ..constants import BUCKET_DESCRIPTIONS, BUCKET_LABELS
from ..formatters import format_currency_brl, format_date_label, format_month_label
from ..models import BudgetBucket, TransactionType
from ..repository import FinanceRepository
from ..summary import get_monthly_summary
from .chart_data import build_bucket_comparison_series, build_daily_flow_series
from .chart_widgets import BucketComparisonChart, IncomeExpenseChart
from .page_base import ReferenceMonthPage
from .theme import bucket_color
from .widgets import InlineStat, MetricCard, SectionHeading, StatusBadge, create_table_item, set_table_item_tint


class BucketBreakdownCard(QFrame):
    def __init__(self, bucket: BudgetBucket, parent=None) -> None:
        super().__init__(parent)
        self.bucket = bucket
        self.setProperty("surface", "card")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        header = QHBoxLayout()
        swatch = QFrame()
        swatch.setFixedSize(12, 12)
        swatch.setStyleSheet(f"background-color: {bucket_color(bucket)}; border-radius: 6px;")
        header.addWidget(swatch)

        title = QLabel(BUCKET_LABELS[bucket])
        title.setProperty("role", "section_title")
        header.addWidget(title)
        header.addStretch(1)

        self.variance_badge = StatusBadge("-", tone="accent")
        header.addWidget(self.variance_badge)
        layout.addLayout(header)

        description = QLabel(BUCKET_DESCRIPTIONS[bucket])
        description.setProperty("role", "muted")
        description.setWordWrap(True)
        layout.addWidget(description)

        self.actual_stat = InlineStat("Gasto atual")
        self.cap_stat = InlineStat("Limite")
        self.variance_stat = InlineStat("Folga")
        layout.addWidget(self.actual_stat)
        layout.addWidget(self.cap_stat)
        layout.addWidget(self.variance_stat)

    def update_values(self, *, actual: float, cap: float, variance: float) -> None:
        tone = "positive" if variance >= 0 else "negative"
        variance_text = format_currency_brl(abs(variance))
        self.actual_stat.set_value(format_currency_brl(actual), tone="accent")
        self.cap_stat.set_value(format_currency_brl(cap), tone="neutral")
        self.variance_stat.set_value(variance_text, tone=tone)
        self.variance_badge.set_badge("Dentro" if variance >= 0 else "Estourado", tone)


class DashboardPage(ReferenceMonthPage):
    def __init__(self, repository: FinanceRepository, on_quick_action, parent=None) -> None:
        self.repository = repository
        self.on_quick_action = on_quick_action
        self._bucket_cards: dict[BudgetBucket, BucketBreakdownCard] = {}
        super().__init__(parent)
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        self.heading = SectionHeading("Resumo do periodo")
        layout.addWidget(self.heading)

        hero_row = QHBoxLayout()
        hero_row.setSpacing(16)

        self.balance_card = MetricCard("Saldo consolidado", emphasized=True, accent="balance")
        self.budget_card = MetricCard("Base do orcamento", accent="budget")
        self.income_card = MetricCard("Receitas do mes", accent="income")
        self.expense_card = MetricCard("Despesas do mes", accent="expense")
        self.balance_card.setMinimumHeight(126)
        self.budget_card.setMinimumHeight(126)
        self.income_card.setMinimumHeight(126)
        self.expense_card.setMinimumHeight(126)

        hero_row.addWidget(self.balance_card, 2)
        hero_row.addWidget(self.budget_card, 1)
        hero_row.addWidget(self.income_card, 1)
        hero_row.addWidget(self.expense_card, 1)
        layout.addLayout(hero_row)

        analysis_grid = QGridLayout()
        analysis_grid.setHorizontalSpacing(16)
        analysis_grid.setVerticalSpacing(16)
        analysis_grid.setColumnStretch(0, 3)
        analysis_grid.setColumnStretch(1, 2)

        bucket_chart_card = QFrame()
        bucket_chart_card.setProperty("surface", "card")
        bucket_chart_layout = QVBoxLayout(bucket_chart_card)
        bucket_chart_layout.setContentsMargins(20, 20, 20, 20)
        bucket_chart_layout.setSpacing(14)
        bucket_chart_layout.addWidget(
            SectionHeading(
                "Distribuicao 60-20-20",
                "Compare o limite do metodo com o que ja foi gasto no mes selecionado.",
            )
        )
        self.bucket_chart = BucketComparisonChart()
        bucket_chart_layout.addWidget(self.bucket_chart)
        analysis_grid.addWidget(bucket_chart_card, 0, 0)

        quick_actions_card = QFrame()
        quick_actions_card.setProperty("surface", "card")
        actions_layout = QVBoxLayout(quick_actions_card)
        actions_layout.setContentsMargins(20, 20, 20, 20)
        actions_layout.setSpacing(14)
        actions_layout.addWidget(
            SectionHeading(
                "Acoes rapidas",
                "Atalhos para registrar movimento ou ajustar o plano do mes ativo.",
            )
        )
        actions_note = QLabel("Use estes atalhos para agir sem sair do contexto mensal.")
        actions_note.setProperty("role", "muted")
        actions_note.setWordWrap(True)
        actions_layout.addWidget(actions_note)

        actions_grid = QGridLayout()
        actions_grid.setHorizontalSpacing(12)
        actions_grid.setVerticalSpacing(12)
        self.new_expense_button = QPushButton("Nova despesa")
        self.new_expense_button.setMinimumHeight(44)
        self.new_expense_button.clicked.connect(lambda: self.on_quick_action("new-expense"))
        self.new_income_button = QPushButton("Nova receita")
        self.new_income_button.setProperty("variant", "ghost")
        self.new_income_button.setMinimumHeight(44)
        self.new_income_button.clicked.connect(lambda: self.on_quick_action("new-income"))
        self.adjust_plan_button = QPushButton("Ajustar renda planejada")
        self.adjust_plan_button.setProperty("variant", "soft")
        self.adjust_plan_button.setMinimumHeight(44)
        self.adjust_plan_button.clicked.connect(lambda: self.on_quick_action("adjust-plan"))
        actions_grid.addWidget(self.new_expense_button, 0, 0)
        actions_grid.addWidget(self.new_income_button, 0, 1)
        actions_grid.addWidget(self.adjust_plan_button, 1, 0, 1, 2)
        actions_layout.addLayout(actions_grid)
        actions_layout.addStretch(1)
        analysis_grid.addWidget(quick_actions_card, 0, 1)

        flow_chart_card = QFrame()
        flow_chart_card.setProperty("surface", "card")
        flow_chart_layout = QVBoxLayout(flow_chart_card)
        flow_chart_layout.setContentsMargins(20, 20, 20, 20)
        flow_chart_layout.setSpacing(14)
        flow_chart_layout.addWidget(
            SectionHeading(
                "Ritmo do mes",
                "Leitura leve do fluxo de entradas e saidas ao longo do periodo.",
            )
        )
        self.flow_chart = IncomeExpenseChart()
        flow_chart_layout.addWidget(self.flow_chart)
        analysis_grid.addWidget(flow_chart_card, 1, 0, 1, 2)
        layout.addLayout(analysis_grid)

        bucket_row = QHBoxLayout()
        bucket_row.setSpacing(16)
        for bucket in BudgetBucket:
            card = BucketBreakdownCard(bucket)
            self._bucket_cards[bucket] = card
            bucket_row.addWidget(card, 1)
        layout.addLayout(bucket_row)

        recent_card = QFrame()
        recent_card.setProperty("surface", "card")
        recent_layout = QVBoxLayout(recent_card)
        recent_layout.setContentsMargins(20, 20, 20, 20)
        recent_layout.setSpacing(14)
        recent_layout.addWidget(
            SectionHeading(
                "Ultimos lancamentos do periodo",
                "Os seis registros mais recentes do mes ativo para revisao rapida.",
            )
        )

        self.recent_empty = QLabel("Nenhum lancamento registrado para este mes.")
        self.recent_empty.setProperty("role", "muted")
        recent_layout.addWidget(self.recent_empty)

        self.recent_table = QTableWidget(0, 5)
        self.recent_table.setHorizontalHeaderLabels(["Data", "Descricao", "Categoria", "Bloco/Origem", "Valor"])
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.recent_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.recent_table.setAlternatingRowColors(True)
        self.recent_table.horizontalHeader().setStretchLastSection(True)
        recent_layout.addWidget(self.recent_table)
        layout.addWidget(recent_card)

    def refresh_data(self) -> None:
        settings = self.repository.get_settings()
        transactions = self.repository.list_transactions()
        monthly_plans = self.repository.list_monthly_plans()
        summary = get_monthly_summary(
            month=self.reference_month,
            settings=settings,
            transactions=transactions,
            monthly_plans=monthly_plans,
        )

        month_label = format_month_label(self.reference_month)
        self.heading.set_subtitle(f"Panorama consolidado de {month_label}.")

        self.balance_card.set_value(format_currency_brl(summary.current_balance))
        self.balance_card.set_detail(f"Saldo inicial: {format_currency_brl(settings.starting_balance)}")
        self.budget_card.set_value(format_currency_brl(summary.budget_basis))
        self.budget_card.set_detail(
            f"Planejado: {format_currency_brl(summary.planned_base_income)} | Extra: {format_currency_brl(summary.extra_income)}"
        )
        self.income_card.set_value(format_currency_brl(summary.total_income))
        self.income_card.set_detail("Entradas registradas no periodo ativo.")
        self.expense_card.set_value(format_currency_brl(summary.total_expenses))
        self.expense_card.set_detail("Saidas que impactam o fechamento do mes.")

        self.bucket_chart.update_points(build_bucket_comparison_series(summary))
        month_transactions = self.repository.list_transactions(month=self.reference_month)
        self.flow_chart.update_points(build_daily_flow_series(month_transactions, self.reference_month))

        for bucket in BudgetBucket:
            self._bucket_cards[bucket].update_values(
                actual=summary.actual_by_bucket[bucket],
                cap=summary.caps_by_bucket[bucket],
                variance=summary.variance_by_bucket[bucket],
            )

        categories = {category.id: category for category in self.repository.list_categories()}
        recent_transactions = self.repository.list_transactions(month=self.reference_month, limit=6)
        self.recent_empty.setVisible(not recent_transactions)
        self.recent_table.setVisible(bool(recent_transactions))
        self.recent_table.setRowCount(len(recent_transactions))

        for row_index, transaction in enumerate(recent_transactions):
            secondary = (
                BUCKET_LABELS[transaction.bucket]
                if transaction.type == TransactionType.EXPENSE and transaction.bucket
                else (transaction.income_source.value.capitalize() if transaction.income_source else "-")
            )
            category = categories.get(transaction.category_id)
            values = [
                format_date_label(transaction.date),
                transaction.description,
                category.name if category else "-",
                secondary,
                f"{'-' if transaction.type == TransactionType.EXPENSE else '+'}{format_currency_brl(transaction.amount)}",
            ]
            for column_index, value in enumerate(values):
                alignment = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter if column_index == 4 else None
                item = create_table_item(value, alignment=alignment)
                if column_index == 2 and category is not None:
                    set_table_item_tint(item, category.color)
                if column_index == 4:
                    set_table_item_tint(item, "#a63c4a" if transaction.type == TransactionType.EXPENSE else "#19a974")
                self.recent_table.setItem(row_index, column_index, item)
        self.recent_table.resizeColumnsToContents()
