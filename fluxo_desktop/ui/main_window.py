from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from ..constants import APP_NAME
from ..formatters import current_month_key, format_month_label
from ..models import TransactionType
from ..repository import FinanceRepository
from .categories_page import CategoriesPage
from .dashboard_page import DashboardPage
from .helpers import month_key_from_qdate, qdate_from_month_key
from .planning_page import PlanningPage
from .transactions_page import TransactionsPage
from .widgets import refresh_style


class MainWindow(QMainWindow):
    def __init__(self, repository: FinanceRepository) -> None:
        super().__init__()
        self.repository = repository
        self.reference_month = current_month_key()
        self.page_buttons: dict[str, QPushButton] = {}
        self.page_titles: dict[str, tuple[str, str]] = {}
        self.setWindowTitle(APP_NAME)
        self.resize(1480, 940)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setUpdatesEnabled(False)
        self._build_ui()
        self.set_reference_month(self.reference_month)
        self.switch_page("overview")
        self.setUpdatesEnabled(True)

        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        self.statusBar().showMessage("Pronto")

    def refresh_all(self) -> None:
        for index in range(self.stack.count()):
            widget = self.stack.widget(index)
            if hasattr(widget, "refresh_data"):
                widget.refresh_data()

    def current_page_key(self) -> str:
        current_widget = self.stack.currentWidget()
        return current_widget.property("pageKey") if current_widget is not None else ""

    def set_reference_month(self, month: str) -> None:
        self.reference_month = month
        self.month_edit.blockSignals(True)
        self.month_edit.setDate(qdate_from_month_key(month))
        self.month_edit.blockSignals(False)
        self.month_badge.setText(format_month_label(month))
        refresh_style(self.month_badge)
        for index in range(self.stack.count()):
            widget = self.stack.widget(index)
            if hasattr(widget, "set_reference_month"):
                widget.set_reference_month(month)
        self._update_header()

    def _on_data_changed(self, message: str | None = None) -> None:
        self.refresh_all()
        if message:
            self.statusBar().showMessage(message, 3000)

    def _build_ui(self) -> None:
        shell = QWidget(self)
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(18, 18, 18, 18)
        shell_layout.setSpacing(18)

        sidebar = QFrame(shell)
        sidebar.setProperty("surface", "sidebar")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(22, 26, 22, 26)
        sidebar_layout.setSpacing(18)

        app_title = QLabel(APP_NAME)
        app_title.setProperty("role", "app_title")
        sidebar_layout.addWidget(app_title)

        app_note = QLabel("Metodo 60-20-20 com leitura mensal clara, rapida e offline.")
        app_note.setProperty("role", "sidebar_note")
        app_note.setWordWrap(True)
        sidebar_layout.addWidget(app_note)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        for key, label in (
            ("overview", "Visao geral"),
            ("transactions", "Lancamentos"),
            ("planning", "Planejamento"),
            ("categories", "Categorias"),
        ):
            button = QPushButton(label)
            button.setCheckable(True)
            button.setProperty("nav", "true")
            button.clicked.connect(lambda checked=False, page_key=key: self.switch_page(page_key))
            self.nav_group.addButton(button)
            self.page_buttons[key] = button
            sidebar_layout.addWidget(button)
        sidebar_layout.addStretch(1)
        shell_layout.addWidget(sidebar, 0)

        content = QFrame(shell)
        content.setProperty("surface", "content")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(24, 24, 24, 24)
        content_layout.setSpacing(20)

        header = QFrame(content)
        header.setProperty("surface", "header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(0, 0, 0, 0)
        header_layout.setSpacing(18)

        title_block = QVBoxLayout()
        self.page_title = QLabel("")
        self.page_title.setProperty("role", "page_title")
        title_block.addWidget(self.page_title)
        self.page_subtitle = QLabel("")
        self.page_subtitle.setProperty("role", "muted")
        self.page_subtitle.setWordWrap(True)
        title_block.addWidget(self.page_subtitle)
        header_layout.addLayout(title_block, 1)

        controls = QHBoxLayout()
        controls.setSpacing(12)
        month_label = QLabel("Mes de referencia")
        month_label.setProperty("role", "muted")
        controls.addWidget(month_label)

        self.month_edit = QDateEdit(qdate_from_month_key(self.reference_month))
        self.month_edit.setDisplayFormat("MM/yyyy")
        self.month_edit.setCalendarPopup(True)
        self.month_edit.dateChanged.connect(self._on_reference_month_changed)
        controls.addWidget(self.month_edit)

        self.month_badge = QLabel("")
        self.month_badge.setProperty("role", "badge")
        self.month_badge.setProperty("tone", "accent")
        controls.addWidget(self.month_badge)

        self.primary_action = QPushButton("Novo lancamento")
        self.primary_action.clicked.connect(self._open_new_expense)
        controls.addWidget(self.primary_action)
        header_layout.addLayout(controls)
        content_layout.addWidget(header)

        self.stack = QStackedWidget(content)
        self.dashboard_page = DashboardPage(
            repository=self.repository,
            on_quick_action=self._handle_quick_action,
            parent=self.stack,
        )
        self.transactions_page = TransactionsPage(
            repository=self.repository,
            on_data_changed=self._on_data_changed,
            parent=self.stack,
        )
        self.planning_page = PlanningPage(
            repository=self.repository,
            on_data_changed=self._on_data_changed,
            parent=self.stack,
        )
        self.categories_page = CategoriesPage(
            repository=self.repository,
            on_data_changed=self._on_data_changed,
            parent=self.stack,
        )

        self._register_page(
            "overview",
            "Visao geral",
            "Leitura mensal do saldo, limites e ritmo financeiro.",
            self.dashboard_page,
        )
        self._register_page(
            "transactions",
            "Lancamentos",
            "Workspace operacional para registrar, revisar e ajustar movimentos do mes.",
            self.transactions_page,
        )
        self._register_page(
            "planning",
            "Planejamento",
            "Ajuste renda base, overrides mensais e a previsao do metodo 60-20-20.",
            self.planning_page,
        )
        self._register_page(
            "categories",
            "Categorias",
            "Mantenha a taxonomia financeira enxuta e pronta para novos registros.",
            self.categories_page,
        )
        content_layout.addWidget(self.stack, 1)

        shell_layout.addWidget(content, 1)
        self.setCentralWidget(shell)

    def _register_page(self, key: str, title: str, subtitle: str, widget: QWidget) -> None:
        widget.setProperty("pageKey", key)
        self.page_titles[key] = (title, subtitle)
        self.stack.addWidget(widget)

    def switch_page(self, page_key: str) -> None:
        for index in range(self.stack.count()):
            widget = self.stack.widget(index)
            is_target = widget.property("pageKey") == page_key
            if is_target:
                self.stack.setCurrentIndex(index)
                break
        button = self.page_buttons.get(page_key)
        if button is not None:
            button.setChecked(True)
        self._update_header()

    def _update_header(self) -> None:
        page_key = self.current_page_key()
        title, subtitle = self.page_titles.get(page_key, ("Fluxo 60-20-20", ""))
        month_label = format_month_label(self.reference_month)
        self.page_title.setText(title)
        if page_key == "categories":
            self.page_subtitle.setText(subtitle)
        else:
            self.page_subtitle.setText(f"{subtitle} Periodo ativo: {month_label}.")

    def _on_reference_month_changed(self) -> None:
        self.set_reference_month(month_key_from_qdate(self.month_edit.date()))

    def _open_new_expense(self) -> None:
        self.switch_page("transactions")
        self.transactions_page.start_new_transaction(TransactionType.EXPENSE)

    def _handle_quick_action(self, action: str) -> None:
        if action == "new-expense":
            self.switch_page("transactions")
            self.transactions_page.start_new_transaction(TransactionType.EXPENSE)
            return
        if action == "new-income":
            self.switch_page("transactions")
            self.transactions_page.start_new_transaction(TransactionType.INCOME)
            return
        if action == "adjust-plan":
            self.switch_page("planning")
            self.planning_page.focus_override_editor()
