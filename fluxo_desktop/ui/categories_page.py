from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
)

from ..repository import FinanceRepository
from .page_base import ReferenceMonthPage
from .widgets import MetricCard, SectionHeading, StatusBadge, create_table_item, set_table_item_tint


class CategoriesPage(ReferenceMonthPage):
    def __init__(self, repository: FinanceRepository, on_data_changed, parent=None) -> None:
        self.repository = repository
        self.on_data_changed = on_data_changed
        self.editing_category_id: str | None = None
        super().__init__(parent)
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        self.heading = SectionHeading("Categorias", "Organize a taxonomia financeira e controle o que aparece no cadastro.")
        layout.addWidget(self.heading)

        stat_row = QHBoxLayout()
        self.total_card = MetricCard("Total de categorias", detail="Base atual cadastrada no app.", accent="accent")
        self.active_card = MetricCard("Ativas", detail="Disponiveis para novos lancamentos.", accent="accent")
        stat_row.addWidget(self.total_card, 1)
        stat_row.addWidget(self.active_card, 1)
        stat_row.addStretch(1)
        self.status_badge = StatusBadge("Criando", tone="accent")
        stat_row.addWidget(self.status_badge, alignment=Qt.AlignmentFlag.AlignTop)
        layout.addLayout(stat_row)

        content = QHBoxLayout()
        content.setSpacing(16)

        form_card = QFrame()
        form_card.setProperty("surface", "card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(20, 20, 20, 20)
        form_layout.setSpacing(14)
        self.form_heading = SectionHeading("Cadastro de categoria", "Edite nome, cor e disponibilidade para novos lancamentos.")
        form_layout.addWidget(self.form_heading)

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
        form_layout.addLayout(category_form)

        button_row = QHBoxLayout()
        save_category = QPushButton("Salvar categoria")
        save_category.clicked.connect(self._save_category)
        cancel_edit = QPushButton("Cancelar edicao")
        cancel_edit.setProperty("variant", "ghost")
        cancel_edit.clicked.connect(self._reset_category_form)
        toggle_active = QPushButton("Ativar/desativar")
        toggle_active.setProperty("variant", "soft")
        toggle_active.clicked.connect(self._toggle_selected_category)
        delete_category = QPushButton("Excluir categoria")
        delete_category.setProperty("variant", "danger")
        delete_category.clicked.connect(self._delete_selected_category)
        button_row.addWidget(save_category)
        button_row.addWidget(cancel_edit)
        button_row.addWidget(toggle_active)
        button_row.addWidget(delete_category)
        button_row.addStretch(1)
        form_layout.addLayout(button_row)
        form_layout.addStretch(1)
        content.addWidget(form_card, 1)

        table_card = QFrame()
        table_card.setProperty("surface", "card")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(20, 20, 20, 20)
        table_layout.setSpacing(14)
        table_layout.addWidget(
            SectionHeading(
                "Inventario de categorias",
                "Selecione uma linha para editar, ativar ou excluir a categoria correspondente.",
            )
        )
        self.category_table = QTableWidget(0, 3)
        self.category_table.setHorizontalHeaderLabels(["Nome", "Cor", "Status"])
        self.category_table.verticalHeader().setVisible(False)
        self.category_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.category_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.category_table.setAlternatingRowColors(True)
        self.category_table.horizontalHeader().setStretchLastSection(True)
        self.category_table.itemSelectionChanged.connect(self._load_selected_category)
        table_layout.addWidget(self.category_table)
        content.addWidget(table_card, 2)

        layout.addLayout(content)

    def refresh_data(self) -> None:
        categories = self.repository.list_categories()
        active_count = len([category for category in categories if category.active])
        self.total_card.set_value(str(len(categories)))
        self.active_card.set_value(str(active_count))
        self._refresh_category_table(categories)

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
        self.refresh_data()
        self.on_data_changed("Categoria salva.")

    def _refresh_category_table(self, categories) -> None:
        self.category_table.setRowCount(len(categories))
        for row_index, category in enumerate(categories):
            name_item = create_table_item(category.name, data=category.id)
            color_item = create_table_item(category.color)
            status_item = create_table_item("Ativa" if category.active else "Inativa")
            set_table_item_tint(color_item, category.color, alpha=36)
            set_table_item_tint(status_item, "#19a974" if category.active else "#a63c4a")
            self.category_table.setItem(row_index, 0, name_item)
            self.category_table.setItem(row_index, 1, color_item)
            self.category_table.setItem(row_index, 2, status_item)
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
        self.form_heading.set_title("Editar categoria")
        self.form_heading.set_subtitle("Atualize a categoria selecionada sem sair do inventario.")
        self.status_badge.set_badge("Editando", "warning")
        self.category_name.setText(category.name)
        self.category_color.setText(category.color)
        self.category_active.setChecked(category.active)

    def _reset_category_form(self) -> None:
        self.editing_category_id = None
        self.form_heading.set_title("Cadastro de categoria")
        self.form_heading.set_subtitle("Edite nome, cor e disponibilidade para novos lancamentos.")
        self.status_badge.set_badge("Criando", "accent")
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
        self.refresh_data()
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
        self.refresh_data()
        self.on_data_changed("Categoria excluida.")
