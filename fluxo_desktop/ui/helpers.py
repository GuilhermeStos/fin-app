from __future__ import annotations

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import QComboBox

from ..formatters import parse_month_key


def qdate_from_month_key(month: str) -> QDate:
    year, month_number = parse_month_key(month)
    return QDate(year, month_number, 1)


def month_key_from_qdate(value: QDate) -> str:
    return f"{value.year():04d}-{value.month():02d}"


def qdate_from_date_string(value: str) -> QDate:
    return QDate.fromString(value, Qt.DateFormat.ISODate)


def date_string_from_qdate(value: QDate) -> str:
    return value.toString(Qt.DateFormat.ISODate)


def set_combo_data(combo: QComboBox, target: object | None) -> None:
    for index in range(combo.count()):
        if combo.itemData(index) == target:
            combo.setCurrentIndex(index)
            return

