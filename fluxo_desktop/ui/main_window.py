from __future__ import annotations

from PySide6.QtWidgets import QMainWindow, QStatusBar, QTabWidget

from ..constants import APP_NAME
from ..repository import FinanceRepository
from .dashboard_tab import DashboardTab
from .settings_tab import SettingsTab
from .transactions_tab import TransactionsTab


class MainWindow(QMainWindow):
    def __init__(self, repository: FinanceRepository) -> None:
        super().__init__()
        self.repository = repository
        self.setWindowTitle(APP_NAME)
        self.resize(1280, 860)

        tabs = QTabWidget()
        self.dashboard_tab = DashboardTab(repository)
        self.transactions_tab = TransactionsTab(repository, self._on_data_changed)
        self.settings_tab = SettingsTab(repository, self._on_data_changed)
        tabs.addTab(self.dashboard_tab, "Resumo")
        tabs.addTab(self.transactions_tab, "Lancamentos")
        tabs.addTab(self.settings_tab, "Configuracoes")
        self.setCentralWidget(tabs)

        status_bar = QStatusBar()
        self.setStatusBar(status_bar)
        self.statusBar().showMessage("Pronto")

    def refresh_all(self) -> None:
        self.dashboard_tab.refresh_data()
        self.transactions_tab.refresh_data()
        self.settings_tab.refresh_data()

    def _on_data_changed(self, message: str | None = None) -> None:
        self.refresh_all()
        if message:
            self.statusBar().showMessage(message, 3000)

