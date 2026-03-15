from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
)

from ..constants import BUCKET_LABELS
from ..formatters import format_currency_brl, format_month_label
from ..models import AppSettings, BudgetBucket, MonthlyPlan
from ..repository import FinanceRepository
from ..summary import get_monthly_summary, get_planned_base_income
from .page_base import ReferenceMonthPage
from .widgets import MetricCard, SectionHeading, StatusBadge, create_table_item, set_table_item_tint


class PlanningPage(ReferenceMonthPage):
    def __init__(self, repository: FinanceRepository, on_data_changed, parent=None) -> None:
        self.repository = repository
        self.on_data_changed = on_data_changed
        self._bucket_preview_cards: dict[BudgetBucket, MetricCard] = {}
        super().__init__(parent)
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        self.heading = SectionHeading("Planejamento")
        layout.addWidget(self.heading)

        stats = QHBoxLayout()
        self.current_month_card = MetricCard("Mes em foco", detail="Use o cabecalho para trocar de periodo.", accent="accent")
        self.planned_income_card = MetricCard("Renda planejada ativa", accent="budget")
        self.budget_basis_card = MetricCard("Base do orcamento", accent="budget")
        stats.addWidget(self.current_month_card, 1)
        stats.addWidget(self.planned_income_card, 1)
        stats.addWidget(self.budget_basis_card, 1)
        layout.addLayout(stats)

        content = QHBoxLayout()
        content.setSpacing(16)

        settings_card = QFrame()
        settings_card.setProperty("surface", "card")
        settings_layout = QVBoxLayout(settings_card)
        settings_layout.setContentsMargins(20, 20, 20, 20)
        settings_layout.setSpacing(14)
        settings_layout.addWidget(
            SectionHeading(
                "Base fixa do aplicativo",
                "Saldo inicial e renda base padrao usados como referencia offline.",
            )
        )

        settings_form = QFormLayout()
        self.starting_balance = QDoubleSpinBox()
        self.starting_balance.setRange(0, 999_999_999)
        self.starting_balance.setDecimals(2)
        self.starting_balance.setPrefix("R$ ")
        self.default_income = QDoubleSpinBox()
        self.default_income.setRange(0, 999_999_999)
        self.default_income.setDecimals(2)
        self.default_income.setPrefix("R$ ")
        settings_form.addRow("Saldo inicial", self.starting_balance)
        settings_form.addRow("Renda base mensal", self.default_income)
        settings_layout.addLayout(settings_form)

        save_settings = QPushButton("Salvar configuracoes")
        save_settings.clicked.connect(self._save_settings)
        settings_layout.addWidget(save_settings, alignment=Qt.AlignmentFlag.AlignLeft)
        settings_layout.addStretch(1)
        content.addWidget(settings_card, 1)

        override_card = QFrame()
        override_card.setProperty("surface", "card")
        override_layout = QVBoxLayout(override_card)
        override_layout.setContentsMargins(20, 20, 20, 20)
        override_layout.setSpacing(14)
        override_layout.addWidget(
            SectionHeading(
                "Override mensal",
                "Ajuste a renda planejada do mes ativo e veja o impacto imediatamente.",
            )
        )

        badge_row = QHBoxLayout()
        self.reference_month_badge = StatusBadge("", tone="accent")
        badge_row.addWidget(self.reference_month_badge)
        badge_row.addStretch(1)
        override_layout.addLayout(badge_row)

        override_form = QFormLayout()
        self.plan_income = QDoubleSpinBox()
        self.plan_income.setRange(0, 999_999_999)
        self.plan_income.setDecimals(2)
        self.plan_income.setPrefix("R$ ")
        self.plan_income.valueChanged.connect(self._refresh_budget_preview)
        override_form.addRow("Renda planejada", self.plan_income)
        override_layout.addLayout(override_form)

        button_row = QHBoxLayout()
        self.save_plan_button = QPushButton("Salvar override")
        self.save_plan_button.clicked.connect(self._save_monthly_plan)
        self.delete_plan_button = QPushButton("Remover override")
        self.delete_plan_button.setProperty("variant", "danger")
        self.delete_plan_button.clicked.connect(self._delete_monthly_plan)
        button_row.addWidget(self.save_plan_button)
        button_row.addWidget(self.delete_plan_button)
        button_row.addStretch(1)
        override_layout.addLayout(button_row)

        self.preview_note = QLabel("")
        self.preview_note.setProperty("role", "muted")
        self.preview_note.setWordWrap(True)
        override_layout.addWidget(self.preview_note)
        content.addWidget(override_card, 1)

        layout.addLayout(content)

        preview_row = QHBoxLayout()
        for bucket in BudgetBucket:
            card = MetricCard(BUCKET_LABELS[bucket], detail="Teto do metodo para o mes ativo.", accent=bucket.value)
            self._bucket_preview_cards[bucket] = card
            preview_row.addWidget(card, 1)
        layout.addLayout(preview_row)

        table_card = QFrame()
        table_card.setProperty("surface", "card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(20, 20, 20, 20)
        table_layout.setSpacing(14)
        table_layout.addWidget(
            SectionHeading(
                "Overrides cadastrados",
                "Historico de ajustes mensais. Troque o mes no cabecalho para editar outro periodo.",
            )
        )
        self.plan_table = QTableWidget(0, 3)
        self.plan_table.setHorizontalHeaderLabels(["Mes", "Renda planejada", "Status"])
        self.plan_table.verticalHeader().setVisible(False)
        self.plan_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.plan_table.setAlternatingRowColors(True)
        self.plan_table.horizontalHeader().setStretchLastSection(True)
        table_layout.addWidget(self.plan_table)
        layout.addWidget(table_card)

    def _on_reference_month_changed(self) -> None:
        month_label = format_month_label(self.reference_month)
        self.reference_month_badge.set_badge(month_label, "accent")
        self.current_month_card.set_value(month_label)

    def focus_override_editor(self) -> None:
        self.plan_income.setFocus()
        self.plan_income.selectAll()

    def refresh_data(self) -> None:
        settings = self.repository.get_settings()
        monthly_plans = self.repository.list_monthly_plans()
        self.heading.set_subtitle(f"Projecao e configuracoes de {format_month_label(self.reference_month)}.")
        self._on_reference_month_changed()

        self.starting_balance.setValue(settings.starting_balance)
        self.default_income.setValue(settings.default_monthly_income)
        self.plan_income.blockSignals(True)
        self.plan_income.setValue(get_planned_base_income(self.reference_month, settings, monthly_plans))
        self.plan_income.blockSignals(False)

        self._refresh_plan_table(monthly_plans)
        self._refresh_budget_preview()

    def _preview_summary(self):
        settings = self.repository.get_settings()
        monthly_plans = [plan for plan in self.repository.list_monthly_plans() if plan.month != self.reference_month]
        monthly_plans.append(MonthlyPlan(month=self.reference_month, planned_base_income=float(self.plan_income.value())))
        return get_monthly_summary(
            month=self.reference_month,
            settings=settings,
            transactions=self.repository.list_transactions(),
            monthly_plans=monthly_plans,
        )

    def _refresh_budget_preview(self) -> None:
        summary = self._preview_summary()
        self.planned_income_card.set_value(format_currency_brl(summary.planned_base_income))
        self.planned_income_card.set_detail(f"Extra do mes: {format_currency_brl(summary.extra_income)}")
        self.budget_basis_card.set_value(format_currency_brl(summary.budget_basis))
        self.budget_basis_card.set_detail("Base disponivel para os tres blocos do metodo.")
        self.preview_note.setText(
            f"Com o valor informado, a base do orcamento fica em {format_currency_brl(summary.budget_basis)}."
        )
        for bucket in BudgetBucket:
            self._bucket_preview_cards[bucket].set_value(format_currency_brl(summary.caps_by_bucket[bucket]))
            self._bucket_preview_cards[bucket].set_detail(
                f"Gasto atual: {format_currency_brl(summary.actual_by_bucket[bucket])}"
            )

    def _save_settings(self) -> None:
        try:
            self.repository.save_settings(
                AppSettings(
                    starting_balance=float(self.starting_balance.value()),
                    default_monthly_income=float(self.default_income.value()),
                    currency="BRL",
                    locale="pt-BR",
                    completed_onboarding=True,
                )
            )
        except ValueError as error:
            QMessageBox.critical(self, "Nao foi possivel salvar", str(error))
            return
        self.on_data_changed("Configuracoes salvas.")

    def _save_monthly_plan(self) -> None:
        try:
            self.repository.save_monthly_plan(self.reference_month, float(self.plan_income.value()))
        except ValueError as error:
            QMessageBox.critical(self, "Nao foi possivel salvar", str(error))
            return
        self.refresh_data()
        self.on_data_changed("Override mensal salvo.")

    def _delete_monthly_plan(self) -> None:
        self.repository.delete_monthly_plan(self.reference_month)
        self.refresh_data()
        self.on_data_changed("Override mensal removido.")

    def _refresh_plan_table(self, plans) -> None:
        self.plan_table.setRowCount(len(plans))
        for row_index, plan in enumerate(plans):
            status_text = "Mes ativo" if plan.month == self.reference_month else "Cadastrado"
            items = [
                create_table_item(plan.month, data=plan.month),
                create_table_item(format_currency_brl(plan.planned_base_income), alignment=Qt.AlignmentFlag.AlignRight),
                create_table_item(status_text),
            ]
            for column_index, item in enumerate(items):
                if column_index == 2:
                    set_table_item_tint(item, "#d7a74c" if plan.month == self.reference_month else "#214568")
                self.plan_table.setItem(row_index, column_index, item)
        self.plan_table.resizeColumnsToContents()
