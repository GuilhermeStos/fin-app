from __future__ import annotations

import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from .constants import APP_NAME
from .paths import database_path, resource_path
from .repository import FinanceRepository
from .ui.main_window import MainWindow
from .ui.onboarding_dialog import OnboardingDialog
from .ui.theme import APP_STYLESHEET


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    icon_path = resource_path("public", "icon.svg")
    icon = QIcon(str(icon_path)) if icon_path.exists() else QIcon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    repository = FinanceRepository(database_path())
    repository.initialize()

    settings = repository.get_settings()
    if not settings.completed_onboarding:
        onboarding = OnboardingDialog(repository)
        if not icon.isNull():
            onboarding.setWindowIcon(icon)
        if onboarding.exec() == 0:
            return 0

    window = MainWindow(repository)
    if not icon.isNull():
        window.setWindowIcon(icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
