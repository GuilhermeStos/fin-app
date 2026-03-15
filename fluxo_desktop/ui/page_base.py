from __future__ import annotations

from PySide6.QtWidgets import QWidget

from ..formatters import current_month_key


class ReferenceMonthPage(QWidget):
    def __init__(self, parent=None, *, reference_month: str | None = None) -> None:
        super().__init__(parent)
        self.reference_month = reference_month or current_month_key()

    def set_reference_month(self, month: str) -> None:
        self.reference_month = month
        self._on_reference_month_changed()
        self.refresh_data()

    def _on_reference_month_changed(self) -> None:
        pass

    def refresh_data(self) -> None:
        raise NotImplementedError
