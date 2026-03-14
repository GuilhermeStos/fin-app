from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..constants import BUCKET_LABELS
from ..formatters import current_date_string, current_month_key, format_currency_brl
from ..models import BudgetBucket, IncomeSource, TransactionType
from ..repository import FinanceRepository
from .helpers import date_string_from_qdate, qdate_from_date_string, qdate_from_month_key, set_combo_data
from .helpers import month_key_from_qdate


class TransactionsTab(QWidget):
    def __init__(self, repository: FinanceRepository, on_data_changed) -> None:
        super().__init__()
        self.repository = repository
        self.on_data_changed = on_data_changed
        self.selected_transaction_id: str | None = None
        self.selected_month = current_month_key()
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        form_box = QGroupBox("Novo lancamento")
        form_layout = QFormLayout(form_box)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Despesa", TransactionType.EXPENSE)
        self.type_combo.addItem("Receita", TransactionType.INCOME)
        self.type_combo.currentIndexChanged.connect(self._update_mode_visibility)

        self.date_edit = QDateEdit(qdate_from_date_string(current_date_string()))
        self.date_edit.setDisplayFormat("dd/MM/yyyy")
        self.date_edit.setCalendarPopup(True)

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0, 999_999_999)
        self.amount_input.setDecimals(2)
        self.amount_input.setPrefix("R$ ")

        self.description_input = QLineEdit()
        self.category_combo = QComboBox()

        self.bucket_label = QLabel("Bloco 60-20-20")
        self.bucket_combo = QComboBox()
        for bucket in BudgetBucket:
            self.bucket_combo.addItem(BUCKET_LABELS[bucket], bucket)

        self.income_label = QLabel("Origem da receita")
        self.income_combo = QComboBox()
        self.income_combo.addItem("Base", IncomeSource.BASE)
        self.income_combo.addItem("Extra", IncomeSource.EXTRA)

        form_layout.addRow("Tipo", self.type_combo)
        form_layout.addRow("Data", self.date_edit)
        form_layout.addRow("Valor", self.amount_input)
        form_layout.addRow("Descricao", self.description_input)
        form_layout.addRow("Categoria", self.category_combo)
        form_layout.addRow(self.bucket_label, self.bucket_combo)
        form_layout.addRow(self.income_label, self.income_combo)

        form_buttons = QHBoxLayout()
        self.save_button = QPushButton("Salvar lancamento")
        self.save_button.clicked.connect(self._save_transaction)
        self.cancel_button = QPushButton("Cancelar edicao")
        self.cancel_button.setProperty("variant", "ghost")
        self.cancel_button.clicked.connect(self._reset_form)
        form_buttons.addWidget(self.save_button)
        form_buttons.addWidget(self.cancel_button)
        form_layout.addRow(form_buttons)

        layout.addWidget(form_box)

        filter_box = QGroupBox("Historico filtravel")
        filter_layout = QVBoxLayout(filter_box)
        filter_form = QFormLayout()

        self.month_filter = QDateEdit(qdate_from_month_key(self.selected_month))
        self.month_filter.setDisplayFormat("MM/yyyy")
        self.month_filter.setCalendarPopup(True)
        self.month_filter.dateChanged.connect(self._refresh_table)

        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos", None)
        self.type_filter.addItem("Receitas", TransactionType.INCOME)
        self.type_filter.addItem("Despesas", TransactionType.EXPENSE)
        self.type_filter.currentIndexChanged.connect(self._refresh_table)

        self.category_filter = QComboBox()
        self.category_filter.currentIndexChanged.connect(self._refresh_table)

        filter_form.addRow("Mes", self.month_filter)
        filter_form.addRow("Tipo", self.type_filter)
        filter_form.addRow("Categoria", self.category_filter)
        filter_layout.addLayout(filter_form)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Data", "Descricao", "Tipo", "Categoria", "Bloco/Origem", "Valor"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.itemDoubleClicked.connect(lambda _: self._load_selected_transaction())
        filter_layout.addWidget(self.table)

        action_row = QHBoxLayout()
        self.edit_button = QPushButton("Editar selecionado")
        self.edit_button.setProperty("variant", "ghost")
        self.edit_button.clicked.connect(self._load_selected_transaction)
        self.delete_button = QPushButton("Excluir selecionado")
        self.delete_button.setProperty("variant", "danger")
        self.delete_button.clicked.connect(self._delete_selected_transaction)
        action_row.addWidget(self.edit_button)
        action_row.addWidget(self.delete_button)
        action_row.addStretch(1)
        filter_layout.addLayout(action_row)

        layout.addWidget(filter_box)
        self._update_mode_visibility()
        self._selection_changed()

    def refresh_data(self) -> None:
        self._populate_category_boxes()
        self._refresh_table()

    def _populate_category_boxes(self, edit_category_id: str | None = None) -> None:
        categories = self.repository.list_categories()
        active_categories = [category for category in categories if category.active]
        if edit_category_id:
            active_or_current = {category.id: category for category in active_categories}
            for category in categories:
                if category.id == edit_category_id:
                    active_or_current[category.id] = category
            form_categories = list(active_or_current.values())
        else:
            form_categories = active_categories

        self.category_combo.clear()
        for category in form_categories:
            self.category_combo.addItem(category.name, category.id)

        current_filter = self.category_filter.currentData()
        self.category_filter.blockSignals(True)
        self.category_filter.clear()
        self.category_filter.addItem("Todas", None)
        for category in categories:
            self.category_filter.addItem(category.name, category.id)
        set_combo_data(self.category_filter, current_filter)
        self.category_filter.blockSignals(False)

    def _update_mode_visibility(self) -> None:
        is_expense = self.type_combo.currentData() == TransactionType.EXPENSE
        self.bucket_label.setVisible(is_expense)
        self.bucket_combo.setVisible(is_expense)
        self.income_label.setVisible(not is_expense)
        self.income_combo.setVisible(not is_expense)

    def _reset_form(self) -> None:
        self.selected_transaction_id = None
        self.save_button.setText("Salvar lancamento")
        self.type_combo.setCurrentIndex(0)
        self.date_edit.setDate(qdate_from_date_string(current_date_string()))
        self.amount_input.setValue(0.0)
        self.description_input.clear()
        self._populate_category_boxes()
        if self.category_combo.count():
            self.category_combo.setCurrentIndex(0)
        self.bucket_combo.setCurrentIndex(0)
        self.income_combo.setCurrentIndex(0)
        self._update_mode_visibility()

    def _save_transaction(self) -> None:
        transaction_type = self.type_combo.currentData()
        if self.amount_input.value() <= 0:
            QMessageBox.warning(self, "Valor invalido", "Informe um valor maior que zero.")
            return
        if not self.description_input.text().strip():
            QMessageBox.warning(self, "Descricao obrigatoria", "Preencha a descricao do lancamento.")
            return
        category_id = self.category_combo.currentData()
        if category_id is None:
            QMessageBox.warning(self, "Categoria obrigatoria", "Selecione uma categoria.")
            return

        try:
            self.repository.save_transaction(
                transaction_id=self.selected_transaction_id,
                date=date_string_from_qdate(self.date_edit.date()),
                transaction_type=transaction_type,
                amount=float(self.amount_input.value()),
                description=self.description_input.text(),
                category_id=category_id,
                bucket=self.bucket_combo.currentData() if transaction_type == TransactionType.EXPENSE else None,
                income_source=self.income_combo.currentData() if transaction_type == TransactionType.INCOME else None,
            )
        except ValueError as error:
            QMessageBox.critical(self, "Nao foi possivel salvar", str(error))
            return

        self._reset_form()
        self._refresh_table()
        self.on_data_changed("Lancamento salvo com sucesso.")

    def _refresh_table(self) -> None:
        month = month_key_from_qdate(self.month_filter.date())
        transaction_type = self.type_filter.currentData()
        category_id = self.category_filter.currentData()
        categories = {category.id: category for category in self.repository.list_categories()}
        transactions = self.repository.list_transactions(
            month=month,
            transaction_type=transaction_type,
            category_id=category_id,
        )
        self.table.setRowCount(len(transactions))
        for row_index, transaction in enumerate(transactions):
            secondary = (
                BUCKET_LABELS[transaction.bucket]
                if transaction.type == TransactionType.EXPENSE and transaction.bucket
                else (transaction.income_source.value.capitalize() if transaction.income_source else "-")
            )
            category_name = categories.get(transaction.category_id).name if transaction.category_id in categories else "-"
            amount_text = f"{'-' if transaction.type == TransactionType.EXPENSE else '+'}{format_currency_brl(transaction.amount)}"
            values = [
                transaction.date,
                transaction.description,
                "Receita" if transaction.type == TransactionType.INCOME else "Despesa",
                category_name,
                secondary,
                amount_text,
            ]
            for column_index, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column_index == 0:
                    item.setData(Qt.ItemDataRole.UserRole, transaction.id)
                self.table.setItem(row_index, column_index, item)
        self.table.resizeColumnsToContents()
        self._selection_changed()

    def _selected_transaction_id(self) -> str | None:
        selected_items = self.table.selectedItems()
        if not selected_items:
            return None
        return selected_items[0].data(Qt.ItemDataRole.UserRole)

    def _selection_changed(self) -> None:
        has_selection = self._selected_transaction_id() is not None
        self.edit_button.setEnabled(has_selection)
        self.delete_button.setEnabled(has_selection)

    def _load_selected_transaction(self) -> None:
        transaction_id = self._selected_transaction_id()
        if not transaction_id:
            return
        transaction = self.repository.get_transaction(transaction_id)
        if transaction is None:
            return
        self.selected_transaction_id = transaction.id
        self._populate_category_boxes(edit_category_id=transaction.category_id)
        self.save_button.setText("Salvar alteracoes")
        set_combo_data(self.type_combo, transaction.type)
        self._update_mode_visibility()
        self.date_edit.setDate(qdate_from_date_string(transaction.date))
        self.amount_input.setValue(transaction.amount)
        self.description_input.setText(transaction.description)
        set_combo_data(self.category_combo, transaction.category_id)
        if transaction.bucket:
            set_combo_data(self.bucket_combo, transaction.bucket)
        if transaction.income_source:
            set_combo_data(self.income_combo, transaction.income_source)

    def _delete_selected_transaction(self) -> None:
        transaction_id = self._selected_transaction_id()
        if not transaction_id:
            return
        reply = QMessageBox.question(self, "Excluir lancamento", "Deseja excluir o lancamento selecionado?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.repository.delete_transaction(transaction_id)
        if self.selected_transaction_id == transaction_id:
            self._reset_form()
        self._refresh_table()
        self.on_data_changed("Lancamento excluido.")
