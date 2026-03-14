from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..formatters import current_month_key, format_currency_brl
from ..models import AppSettings
from ..repository import FinanceRepository
from ..summary import get_planned_base_income
from .helpers import month_key_from_qdate, qdate_from_month_key


class SettingsTab(QWidget):
    def __init__(self, repository: FinanceRepository, on_data_changed) -> None:
        super().__init__()
        self.repository = repository
        self.on_data_changed = on_data_changed
        self.editing_category_id: str | None = None
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        settings_box = QGroupBox("Configuracoes do aplicativo")
        settings_form = QFormLayout(settings_box)
        self.starting_balance = QDoubleSpinBox()
        self.starting_balance.setRange(0, 999_999_999)
        self.starting_balance.setDecimals(2)
        self.starting_balance.setPrefix("R$ ")
        self.default_income = QDoubleSpinBox()
        self.default_income.setRange(0, 999_999_999)
        self.default_income.setDecimals(2)
        self.default_income.setPrefix("R$ ")
        save_settings = QPushButton("Salvar configuracoes")
        save_settings.clicked.connect(self._save_settings)
        settings_form.addRow("Saldo inicial", self.starting_balance)
        settings_form.addRow("Renda base mensal", self.default_income)
        settings_form.addRow(save_settings)
        layout.addWidget(settings_box)

        plan_box = QGroupBox("Override por mes")
        plan_layout = QVBoxLayout(plan_box)
        plan_form = QFormLayout()
        self.plan_month = QDateEdit(qdate_from_month_key(current_month_key()))
        self.plan_month.setDisplayFormat("MM/yyyy")
        self.plan_month.setCalendarPopup(True)
        self.plan_month.dateChanged.connect(self._sync_month_form)
        self.plan_income = QDoubleSpinBox()
        self.plan_income.setRange(0, 999_999_999)
        self.plan_income.setDecimals(2)
        self.plan_income.setPrefix("R$ ")
        plan_form.addRow("Mes", self.plan_month)
        plan_form.addRow("Renda planejada", self.plan_income)
        plan_layout.addLayout(plan_form)

        plan_buttons = QHBoxLayout()
        save_plan = QPushButton("Salvar override")
        save_plan.clicked.connect(self._save_monthly_plan)
        delete_plan = QPushButton("Remover override")
        delete_plan.setProperty("variant", "danger")
        delete_plan.clicked.connect(self._delete_monthly_plan)
        plan_buttons.addWidget(save_plan)
        plan_buttons.addWidget(delete_plan)
        plan_buttons.addStretch(1)
        plan_layout.addLayout(plan_buttons)

        self.plan_table = QTableWidget(0, 2)
        self.plan_table.setHorizontalHeaderLabels(["Mes", "Renda planejada"])
        self.plan_table.verticalHeader().setVisible(False)
        self.plan_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.plan_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.plan_table.itemSelectionChanged.connect(self._load_selected_plan)
        plan_layout.addWidget(self.plan_table)
        layout.addWidget(plan_box)

        category_box = QGroupBox("Categorias")
        category_layout = QVBoxLayout(category_box)
        category_form = QFormLayout()
        self.category_name = QLineEdit()
        self.category_color = QLineEdit("#18c29c")
        self.category_active = QCheckBox("Ativa para novos lancamentos")
        self.category_active.setChecked(True)
        choose_color = QPushButton("Escolher cor")
        choose_color.setProperty("variant", "ghost")
        choose_color.clicked.connect(self._choose_color)

        color_row = QHBoxLayout()
        color_row.addWidget(self.category_color)
        color_row.addWidget(choose_color)

        category_form.addRow("Nome", self.category_name)
        category_form.addRow("Cor", color_row)
        category_form.addRow("", self.category_active)
        category_layout.addLayout(category_form)

        category_buttons = QHBoxLayout()
        save_category = QPushButton("Salvar categoria")
        save_category.clicked.connect(self._save_category)
        cancel_edit = QPushButton("Cancelar edicao")
        cancel_edit.setProperty("variant", "ghost")
        cancel_edit.clicked.connect(self._reset_category_form)
        toggle_active = QPushButton("Ativar/desativar")
        toggle_active.setProperty("variant", "ghost")
        toggle_active.clicked.connect(self._toggle_selected_category)
        delete_category = QPushButton("Excluir categoria")
        delete_category.setProperty("variant", "danger")
        delete_category.clicked.connect(self._delete_selected_category)
        category_buttons.addWidget(save_category)
        category_buttons.addWidget(cancel_edit)
        category_buttons.addWidget(toggle_active)
        category_buttons.addWidget(delete_category)
        category_buttons.addStretch(1)
        category_layout.addLayout(category_buttons)

        self.category_table = QTableWidget(0, 3)
        self.category_table.setHorizontalHeaderLabels(["Nome", "Cor", "Status"])
        self.category_table.verticalHeader().setVisible(False)
        self.category_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.category_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.category_table.itemSelectionChanged.connect(self._load_selected_category)
        category_layout.addWidget(self.category_table)
        layout.addWidget(category_box)

    def refresh_data(self) -> None:
        settings = self.repository.get_settings()
        self.starting_balance.setValue(settings.starting_balance)
        self.default_income.setValue(settings.default_monthly_income)
        self._sync_month_form()
        self._refresh_plan_table()
        self._refresh_category_table()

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

    def _sync_month_form(self) -> None:
        month = month_key_from_qdate(self.plan_month.date())
        settings = self.repository.get_settings()
        monthly_plans = self.repository.list_monthly_plans()
        self.plan_income.setValue(get_planned_base_income(month, settings, monthly_plans))

    def _save_monthly_plan(self) -> None:
        month = month_key_from_qdate(self.plan_month.date())
        try:
            self.repository.save_monthly_plan(month, float(self.plan_income.value()))
        except ValueError as error:
            QMessageBox.critical(self, "Nao foi possivel salvar", str(error))
            return
        self._refresh_plan_table()
        self.on_data_changed("Override mensal salvo.")

    def _delete_monthly_plan(self) -> None:
        month = month_key_from_qdate(self.plan_month.date())
        self.repository.delete_monthly_plan(month)
        self._refresh_plan_table()
        self.on_data_changed("Override mensal removido.")

    def _refresh_plan_table(self) -> None:
        plans = self.repository.list_monthly_plans()
        self.plan_table.setRowCount(len(plans))
        for row_index, plan in enumerate(plans):
            values = [plan.month, format_currency_brl(plan.planned_base_income)]
            for column_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column_index == 0:
                    item.setData(Qt.ItemDataRole.UserRole, plan.month)
                self.plan_table.setItem(row_index, column_index, item)
        self.plan_table.resizeColumnsToContents()

    def _load_selected_plan(self) -> None:
        selected_items = self.plan_table.selectedItems()
        if not selected_items:
            return
        month = selected_items[0].data(Qt.ItemDataRole.UserRole)
        if month:
            self.plan_month.setDate(qdate_from_month_key(month))
            self._sync_month_form()

    def _choose_color(self) -> None:
        color = QColorDialog.getColor(QColor(self.category_color.text()), self, "Escolher cor")
        if color.isValid():
            self.category_color.setText(color.name())

    def _save_category(self) -> None:
        try:
            self.repository.save_category(
                category_id=self.editing_category_id,
                name=self.category_name.text(),
                color=self.category_color.text().strip() or "#18c29c",
                active=self.category_active.isChecked(),
            )
        except ValueError as error:
            QMessageBox.critical(self, "Nao foi possivel salvar", str(error))
            return
        self._reset_category_form()
        self._refresh_category_table()
        self.on_data_changed("Categoria salva.")

    def _refresh_category_table(self) -> None:
        categories = self.repository.list_categories()
        self.category_table.setRowCount(len(categories))
        for row_index, category in enumerate(categories):
            values = [category.name, category.color, "Ativa" if category.active else "Inativa"]
            for column_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column_index == 0:
                    item.setData(Qt.ItemDataRole.UserRole, category.id)
                self.category_table.setItem(row_index, column_index, item)
        self.category_table.resizeColumnsToContents()

    def _selected_category_id(self) -> str | None:
        selected_items = self.category_table.selectedItems()
        if not selected_items:
            return None
        return selected_items[0].data(Qt.ItemDataRole.UserRole)

    def _load_selected_category(self) -> None:
        category_id = self._selected_category_id()
        if not category_id:
            return
        categories = {category.id: category for category in self.repository.list_categories()}
        category = categories.get(category_id)
        if category is None:
            return
        self.editing_category_id = category.id
        self.category_name.setText(category.name)
        self.category_color.setText(category.color)
        self.category_active.setChecked(category.active)

    def _reset_category_form(self) -> None:
        self.editing_category_id = None
        self.category_name.clear()
        self.category_color.setText("#18c29c")
        self.category_active.setChecked(True)
        self.category_table.clearSelection()

    def _toggle_selected_category(self) -> None:
        category_id = self._selected_category_id()
        if not category_id:
            return
        categories = {category.id: category for category in self.repository.list_categories()}
        category = categories.get(category_id)
        if category is None:
            return
        self.repository.toggle_category(category.id, not category.active)
        self._refresh_category_table()
        self.on_data_changed("Categoria atualizada.")

    def _delete_selected_category(self) -> None:
        category_id = self._selected_category_id()
        if not category_id:
            return
        try:
            self.repository.delete_category(category_id)
        except ValueError as error:
            QMessageBox.warning(self, "Exclusao bloqueada", str(error))
            return
        self._reset_category_form()
        self._refresh_category_table()
        self.on_data_changed("Categoria excluida.")
