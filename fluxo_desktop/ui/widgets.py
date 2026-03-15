from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QTableWidgetItem, QVBoxLayout, QWidget


def refresh_style(widget: QWidget) -> None:
    style = widget.style()
    if style is None:
        return
    style.unpolish(widget)
    style.polish(widget)
    widget.update()


def create_table_item(
    text: str,
    *,
    data: object | None = None,
    alignment: Qt.AlignmentFlag | None = None,
) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    item.setFlags(item.flags() ^ Qt.ItemFlag.ItemIsEditable)
    if data is not None:
        item.setData(Qt.ItemDataRole.UserRole, data)
    if alignment is not None:
        item.setTextAlignment(int(alignment))
    return item


def set_table_item_tint(item: QTableWidgetItem, color_hex: str, *, alpha: int = 28) -> None:
    color = QColor(color_hex)
    item.setForeground(QBrush(color))
    soft = QColor(color)
    soft.setAlpha(alpha)
    item.setBackground(QBrush(soft))


class SectionHeading(QWidget):
    def __init__(self, title: str, subtitle: str | None = None, parent=None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "section_title")
        layout.addWidget(self.title_label)

        self.subtitle_label = QLabel(subtitle or "")
        self.subtitle_label.setProperty("role", "muted")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(bool(subtitle))
        layout.addWidget(self.subtitle_label)

    def set_title(self, title: str) -> None:
        self.title_label.setText(title)

    def set_subtitle(self, subtitle: str | None) -> None:
        self.subtitle_label.setText(subtitle or "")
        self.subtitle_label.setVisible(bool(subtitle))


class StatusBadge(QLabel):
    def __init__(self, text: str = "", tone: str = "neutral", parent=None) -> None:
        super().__init__(text, parent)
        self.setProperty("role", "badge")
        self.setProperty("tone", tone)

    def set_badge(self, text: str, tone: str) -> None:
        self.setText(text)
        self.setProperty("tone", tone)
        refresh_style(self)


class MetricCard(QFrame):
    def __init__(
        self,
        title: str,
        *,
        detail: str | None = None,
        accent: str = "default",
        emphasized: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setProperty("surface", "hero" if emphasized else "card")
        self.setProperty("accent", accent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)

        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "eyebrow")
        layout.addWidget(self.title_label)

        self.value_label = QLabel("-")
        self.value_label.setProperty("role", "metric")
        self.value_label.setWordWrap(True)
        layout.addWidget(self.value_label)

        self.detail_label = QLabel(detail or "")
        self.detail_label.setProperty("role", "muted")
        self.detail_label.setWordWrap(True)
        self.detail_label.setVisible(bool(detail))
        layout.addWidget(self.detail_label)

    def set_value(self, value: str) -> None:
        self.value_label.setText(value)

    def set_detail(self, detail: str | None) -> None:
        self.detail_label.setText(detail or "")
        self.detail_label.setVisible(bool(detail))


class EmptyState(QFrame):
    def __init__(self, title: str, body: str, parent=None) -> None:
        super().__init__(parent)
        self.setProperty("surface", "soft")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(6)

        title_label = QLabel(title)
        title_label.setProperty("role", "section_title")
        layout.addWidget(title_label)

        body_label = QLabel(body)
        body_label.setProperty("role", "muted")
        body_label.setWordWrap(True)
        layout.addWidget(body_label)


class InlineStat(QWidget):
    def __init__(self, label: str, value: str = "-", *, tone: str = "neutral", parent=None) -> None:
        super().__init__(parent)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)

        self.label_widget = QLabel(label)
        self.label_widget.setProperty("role", "muted")
        row.addWidget(self.label_widget)

        row.addStretch(1)

        self.value_widget = StatusBadge(value, tone=tone)
        row.addWidget(self.value_widget)

    def set_value(self, value: str, tone: str = "neutral") -> None:
        self.value_widget.set_badge(value, tone)
