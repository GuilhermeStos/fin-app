from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
)

from ..constants import BUCKET_LABELS
from ..formatters import current_date_string, format_currency_brl, format_date_label, format_month_label
from ..models import BudgetBucket, IncomeSource, TransactionType
from ..repository import FinanceRepository
from .helpers import date_string_from_qdate, qdate_from_date_string, set_combo_data
from .page_base import ReferenceMonthPage
from .widgets import MetricCard, SectionHeading, StatusBadge, create_table_item, set_table_item_tint


class TransactionsPage(ReferenceMonthPage):
    def __init__(self, repository: FinanceRepository, on_data_changed, parent=None) -> None:
        self.repository = repository
        self.on_data_changed = on_data_changed
        self.selected_transaction_id: str | None = None
        super().__init__(parent)
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        self.heading = SectionHeading("Lancamentos")
        layout.addWidget(self.heading)

        stat_row = QHBoxLayout()
        self.month_card = MetricCard("Mes ativo", detail="Controlado pelo cabecalho da aplicacao.", accent="accent")
        self.type_card = MetricCard("Modo", detail="Despesas usam bloco 60-20-20.", accent="accent")
        self.filter_card = MetricCard("Filtro aplicado", detail="Sem categoria selecionada.", accent="accent")
        stat_row.addWidget(self.month_card, 1)
        stat_row.addWidget(self.type_card, 1)
        stat_row.addWidget(self.filter_card, 1)
        layout.addLayout(stat_row)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(16)

        form_card = QFrame()
        form_card.setProperty("surface", "card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(14)

        self.form_heading = SectionHeading(
            "Novo lancamento",
            "Registre uma despesa ou receita sem sair do mes ativo.",
        )
        form_layout.addWidget(self.form_heading)

        self.editing_badge = StatusBadge("Criando", tone="accent")
        form_layout.addWidget(self.editing_badge, alignment=Qt.AlignmentFlag.AlignLeft)

        fields = QFormLayout()
        fields.setSpacing(10)

        self.type_combo = QComboBox()
        self.type_combo.addItem("Despesa", TransactionType.EXPENSE)
        self.type_combo.addItem("Receita", TransactionType.INCOME)
        self.type_combo.currentIndexChanged.connect(self._update_mode_visibility)

        self.date_input = QDateEdit(qdate_from_date_string(current_date_string()))
        self.date_input.setDisplayFormat("dd/MM/yyyy")
        self.date_input.setCalendarPopup(True)

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(0, 999_999_999)
        self.amount_input.setDecimals(2)
        self.amount_input.setPrefix("R$ ")

        self.description_input = QLineEdit()
        self.description_input.setPlaceholderText("Ex.: Mercado, salario, freela")

        self.category_combo = QComboBox()

        self.bucket_label = QLabel("Bloco 60-20-20")
        self.bucket_combo = QComboBox()
        for bucket in BudgetBucket:
            self.bucket_combo.addItem(BUCKET_LABELS[bucket], bucket)

        self.income_label = QLabel("Origem da receita")
        self.income_combo = QComboBox()
        self.income_combo.addItem("Base", IncomeSource.BASE)
        self.income_combo.addItem("Extra", IncomeSource.EXTRA)

        fields.addRow("Tipo", self.type_combo)
        fields.addRow("Data", self.date_input)
        fields.addRow("Valor", self.amount_input)
        fields.addRow("Descricao", self.description_input)
        fields.addRow("Categoria", self.category_combo)
        fields.addRow(self.bucket_label, self.bucket_combo)
        fields.addRow(self.income_label, self.income_combo)
        form_layout.addLayout(fields)

        button_row = QHBoxLayout()
        self.save_button = QPushButton("Salvar lancamento")
        self.save_button.clicked.connect(self._save_transaction)
        self.cancel_button = QPushButton("Cancelar edicao")
        self.cancel_button.setProperty("variant", "ghost")
        self.cancel_button.clicked.connect(self._reset_form)
        button_row.addWidget(self.save_button)
        button_row.addWidget(self.cancel_button)
        form_layout.addLayout(button_row)
        form_layout.addStretch(1)
        grid.addWidget(form_card, 0, 0)

        history_card = QFrame()
        history_card.setProperty("surface", "card")
        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(20, 20, 20, 20)
        history_layout.setSpacing(14)
        history_layout.addWidget(
            SectionHeading(
                "Historico filtravel",
                "Refine por tipo e categoria sem perder o contexto do mes ativo.",
            )
        )

        filters = QFormLayout()
        self.month_badge = StatusBadge("", tone="accent")
        self.type_filter = QComboBox()
        self.type_filter.addItem("Todos", None)
        self.type_filter.addItem("Receitas", TransactionType.INCOME)
        self.type_filter.addItem("Despesas", TransactionType.EXPENSE)
        self.type_filter.currentIndexChanged.connect(self._refresh_table)

        self.category_filter = QComboBox()
        self.category_filter.currentIndexChanged.connect(self._refresh_table)

        filters.addRow("Mes", self.month_badge)
        filters.addRow("Tipo", self.type_filter)
        filters.addRow("Categoria", self.category_filter)
        history_layout.addLayout(filters)

        self.history_empty = QFrame()
        self.history_empty.setProperty("surface", "soft")
        empty_layout = QVBoxLayout(self.history_empty)
        empty_layout.setContentsMargins(16, 16, 16, 16)
        empty_layout.setSpacing(4)
        empty_title = QLabel("Sem resultados")
        empty_title.setProperty("role", "section_title")
        empty_body = QLabel("Nenhum registro encontrado para os filtros atuais.")
        empty_body.setProperty("role", "muted")
        empty_body.setWordWrap(True)
        empty_layout.addWidget(empty_title)
        empty_layout.addWidget(empty_body)
        history_layout.addWidget(self.history_empty)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["Data", "Descricao", "Tipo", "Categoria", "Bloco/Origem", "Valor"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.itemDoubleClicked.connect(lambda _: self._load_selected_transaction())
        history_layout.addWidget(self.table)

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
        history_layout.addLayout(action_row)
        grid.addWidget(history_card, 0, 1)

        grid.setColumnStretch(0, 0)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

        self._update_mode_visibility()
        self._selection_changed()

    def _on_reference_month_changed(self) -> None:
        month_label = format_month_label(self.reference_month)
        self.month_badge.set_badge(month_label, "accent")
        self.month_card.set_value(month_label)
        if self.selected_transaction_id is None:
            self.date_input.setDate(qdate_from_date_string(self._default_date()))

    def start_new_transaction(self, transaction_type: TransactionType = TransactionType.EXPENSE) -> None:
        self._reset_form()
        set_combo_data(self.type_combo, transaction_type)
        self._update_mode_visibility()

    def current_entry_mode(self) -> TransactionType:
        return self.type_combo.currentData()

    def refresh_data(self) -> None:
        self._populate_category_boxes()
        self._update_mode_visibility()
        self._refresh_table()

    def _populate_category_boxes(self, edit_category_id: str | None = None) -> None:
        categories = self.repository.list_categories()
        active_categories = [category for category in categories if category.active]
        if edit_category_id:
            lookup = {category.id: category for category in active_categories}
            for category in categories:
                if category.id == edit_category_id:
                    lookup[category.id] = category
            form_categories = list(lookup.values())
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
        self.type_card.set_value("Despesa" if is_expense else "Receita")
        self.type_card.set_detail(
            "Classifique o gasto em um dos blocos do metodo." if is_expense else "Defina se a entrada e base ou extra."
        )

    def _reset_form(self) -> None:
        self.selected_transaction_id = None
        self.form_heading.set_title("Novo lancamento")
        self.form_heading.set_subtitle("Registre uma despesa ou receita sem sair do mes ativo.")
        self.editing_badge.set_badge("Criando", "accent")
        self.save_button.setText("Salvar lancamento")
        self.type_combo.setCurrentIndex(0)
        self.date_input.setDate(qdate_from_date_string(self._default_date()))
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
                date=date_string_from_qdate(self.date_input.date()),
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

    def _default_date(self) -> str:
        today = current_date_string()
        if today[:7] == self.reference_month:
            return today
        return f"{self.reference_month}-01"

    def _refresh_table(self) -> None:
        self._on_reference_month_changed()
        month = self.reference_month
        transaction_type = self.type_filter.currentData()
        category_id = self.category_filter.currentData()
        categories = {category.id: category for category in self.repository.list_categories()}
        transactions = self.repository.list_transactions(
            month=month,
            transaction_type=transaction_type,
            category_id=category_id,
        )

        self.heading.set_subtitle(f"Operacao detalhada de {format_month_label(month)}.")
        active_filter = self.category_filter.currentText() if category_id else "Sem categoria selecionada."
        self.filter_card.set_value(self.type_filter.currentText())
        self.filter_card.set_detail(active_filter)

        self.history_empty.setVisible(not transactions)
        self.table.setVisible(bool(transactions))
        self.table.setRowCount(len(transactions))
        for row_index, transaction in enumerate(transactions):
            secondary = (
                BUCKET_LABELS[transaction.bucket]
                if transaction.type == TransactionType.EXPENSE and transaction.bucket
                else (transaction.income_source.value.capitalize() if transaction.income_source else "-")
            )
            category = categories.get(transaction.category_id)
            amount_text = f"{'-' if transaction.type == TransactionType.EXPENSE else '+'}{format_currency_brl(transaction.amount)}"
            values = [
                format_date_label(transaction.date),
                transaction.description,
                "Receita" if transaction.type == TransactionType.INCOME else "Despesa",
                category.name if category else "-",
                secondary,
                amount_text,
            ]
            for column_index, value in enumerate(values):
                alignment = Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter if column_index == 5 else None
                item = create_table_item(
                    value,
                    data=transaction.id if column_index == 0 else None,
                    alignment=alignment,
                )
                if column_index == 2:
                    set_table_item_tint(item, "#19a974" if transaction.type == TransactionType.INCOME else "#d96c53")
                elif column_index == 3 and category is not None:
                    set_table_item_tint(item, category.color)
                elif column_index == 5:
                    set_table_item_tint(item, "#19a974" if transaction.type == TransactionType.INCOME else "#a63c4a")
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
        self.form_heading.set_title("Editar lancamento")
        self.form_heading.set_subtitle("Atualize os campos e salve sem sair do fluxo operacional.")
        self.editing_badge.set_badge("Editando", "warning")
        self.save_button.setText("Salvar alteracoes")
        set_combo_data(self.type_combo, transaction.type)
        self._update_mode_visibility()
        self.date_input.setDate(qdate_from_date_string(transaction.date))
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
