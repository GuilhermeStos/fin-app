from __future__ import annotations

from PySide6.QtCharts import QChart
from PySide6.QtCore import QMargins, Qt
from PySide6.QtGui import QColor, QBrush, QFont, QPen

from ..models import BudgetBucket

APP_STYLESHEET = """
QWidget {
    color: #e5eefc;
    font-family: "Segoe UI";
    font-size: 13px;
}

QLabel {
    background: transparent;
}

QMainWindow, QDialog {
    background-color: #060b16;
}

QStatusBar {
    background-color: #0a1020;
    color: #7e8da8;
    border-top: 1px solid #1a2439;
}

QFrame[surface="sidebar"] {
    background-color: #081121;
    border: 1px solid #16233a;
    border-radius: 26px;
}

QFrame[surface="content"] {
    background-color: #0c1424;
    border: 1px solid #182338;
    border-radius: 28px;
}

QFrame[surface="card"], QGroupBox {
    background-color: #111b2f;
    border: 1px solid #1d2a41;
    border-radius: 22px;
}

QFrame[surface="hero"] {
    background-color: #14233c;
    border: 1px solid #274365;
    border-radius: 24px;
}

QFrame[surface="soft"] {
    background-color: #0b1324;
    border: 1px dashed #243552;
    border-radius: 18px;
}

QFrame[surface="header"] {
    background-color: transparent;
    border: none;
}

QPushButton {
    background-color: #4fd1c5;
    color: #07111f;
    border: none;
    border-radius: 14px;
    padding: 10px 16px;
    font-weight: 700;
}

QPushButton:hover {
    background-color: #73e0d5;
}

QPushButton:pressed {
    background-color: #36b5aa;
}

QPushButton:disabled {
    background-color: #243044;
    color: #70819d;
}

QPushButton[variant="ghost"] {
    background-color: #172338;
    color: #d6e6ff;
    border: 1px solid #2a4061;
}

QPushButton[variant="ghost"]:hover {
    background-color: #1d2d47;
}

QPushButton[variant="danger"] {
    background-color: #ef6b73;
    color: #190509;
}

QPushButton[variant="danger"]:hover {
    background-color: #ff858d;
}

QPushButton[variant="soft"] {
    background-color: #223252;
    color: #f5c96b;
    border: 1px solid #334972;
}

QPushButton[variant="soft"]:hover {
    background-color: #2a3e62;
}

QPushButton[nav="true"] {
    background-color: transparent;
    color: #8fa4c3;
    text-align: left;
    padding: 12px 16px;
    border-radius: 16px;
    border: 1px solid transparent;
    font-weight: 600;
}

QPushButton[nav="true"]:hover {
    background-color: #101a2d;
    color: #e8f0ff;
}

QPushButton[nav="true"]:checked {
    background-color: #152542;
    color: #f8fbff;
    border: 1px solid #274365;
}

QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox {
    background-color: #0b1324;
    color: #edf4ff;
    border: 1px solid #253756;
    border-radius: 14px;
    padding: 8px 12px;
    min-height: 18px;
    selection-background-color: #4fd1c5;
    selection-color: #07111f;
}

QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDoubleSpinBox:focus, QTableWidget:focus {
    border: 1px solid #4fd1c5;
}

QComboBox::drop-down, QDateEdit::drop-down {
    border: none;
    width: 26px;
    background: transparent;
}

QComboBox QAbstractItemView {
    background-color: #0f172b;
    color: #e7f0ff;
    border: 1px solid #274365;
    selection-background-color: #173051;
    selection-color: #ffffff;
    outline: 0;
}

QCalendarWidget QWidget {
    alternate-background-color: #0f172b;
}

QCalendarWidget QWidget#qt_calendar_navigationbar {
    background-color: #0f1d34;
    border: 1px solid #243552;
    border-radius: 14px;
}

QCalendarWidget QToolButton {
    color: #e6f0ff;
    background-color: transparent;
    border: none;
    border-radius: 10px;
    padding: 8px 12px;
    font-weight: 700;
}

QCalendarWidget QToolButton:hover {
    background-color: #173051;
}

QCalendarWidget QToolButton:pressed {
    background-color: #22436e;
}

QCalendarWidget QMenu {
    background-color: #0f172b;
    color: #e7f0ff;
    border: 1px solid #274365;
}

QCalendarWidget QSpinBox {
    background-color: #0b1324;
    color: #f3f8ff;
    border: 1px solid #253756;
    border-radius: 10px;
    padding: 4px 8px;
    selection-background-color: #4fd1c5;
    selection-color: #07111f;
}

QCalendarWidget QAbstractItemView {
    background-color: #0c1424;
    color: #dce7fa;
    selection-background-color: #4fd1c5;
    selection-color: #07111f;
    alternate-background-color: #0f172b;
    outline: 0;
}

QCalendarWidget QAbstractItemView:disabled {
    color: #54637d;
}

QCalendarWidget QAbstractItemView:item:hover {
    background-color: #173051;
    color: #f8fbff;
}

QTableWidget {
    background-color: #0b1324;
    alternate-background-color: #0f172b;
    border: 1px solid #1f2f49;
    border-radius: 18px;
    gridline-color: #16233a;
    padding: 4px;
}

QHeaderView::section {
    background-color: #101a2d;
    color: #90a3bf;
    border: none;
    border-bottom: 1px solid #22324f;
    padding: 10px;
    font-size: 12px;
    font-weight: 600;
}

QTableCornerButton::section {
    background-color: #101a2d;
    border: none;
}

QGroupBox {
    margin-top: 8px;
    padding-top: 16px;
    font-weight: 600;
}

QGroupBox::title {
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 6px;
    color: #8da0bb;
}

QLabel[role="app_title"] {
    color: #f4f8ff;
    font-size: 21px;
    font-weight: 700;
}

QLabel[role="sidebar_note"] {
    color: #7e92b1;
}

QLabel[role="page_title"] {
    color: #f5f8ff;
    font-size: 26px;
    font-weight: 700;
}

QLabel[role="section_title"] {
    color: #edf4ff;
    font-size: 16px;
    font-weight: 700;
}

QLabel[role="eyebrow"] {
    color: #6ddbd1;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1px;
    text-transform: uppercase;
}

QLabel[role="muted"] {
    color: #7f92ae;
}

QLabel[role="metric"] {
    color: #f6fbff;
    font-size: 25px;
    font-weight: 700;
}

QLabel[role="badge"] {
    color: #d6e8ff;
    background-color: #182745;
    border-radius: 999px;
    padding: 5px 10px;
    font-weight: 600;
}

QLabel[role="badge"][tone="positive"] {
    color: #7ef0cb;
    background-color: #11342d;
}

QLabel[role="badge"][tone="warning"] {
    color: #ffd67e;
    background-color: #35290f;
}

QLabel[role="badge"][tone="negative"] {
    color: #ff9ca2;
    background-color: #39151a;
}

QLabel[role="badge"][tone="accent"] {
    color: #9edcff;
    background-color: #153552;
}
"""

CHART_SERIES_COLORS = {
    "cap": "#73a9ff",
    "actual": "#4fd1c5",
    "variance": "#f5c96b",
    "income": "#39d98a",
    "expense": "#ff7d7d",
}

BUCKET_ACCENT_COLORS = {
    BudgetBucket.NECESSIDADES: "#73a9ff",
    BudgetBucket.INVESTIMENTOS: "#39d98a",
    BudgetBucket.LAZER: "#f5b75c",
}


def bucket_color(bucket: BudgetBucket) -> str:
    return BUCKET_ACCENT_COLORS[bucket]


def soft_brush(color_hex: str, *, alpha: int = 28) -> QBrush:
    color = QColor(color_hex)
    color.setAlpha(alpha)
    return QBrush(color)


def apply_chart_theme(chart: QChart) -> None:
    chart.setTheme(QChart.ChartTheme.ChartThemeDark)
    chart.setBackgroundVisible(False)
    chart.setMargins(QMargins(12, 12, 12, 12))
    chart.setPlotAreaBackgroundVisible(True)
    chart.setPlotAreaBackgroundBrush(QBrush(QColor("#0b1324")))
    chart.setPlotAreaBackgroundPen(QPen(QColor("#1f2f49")))
    chart.legend().setVisible(True)
    chart.legend().setAlignment(Qt.AlignmentFlag.AlignBottom)
    chart.legend().setFont(QFont("Segoe UI", 9))
    chart.legend().setLabelColor(QColor("#8ea6c5"))
    chart.setTitleBrush(QBrush(QColor("#edf4ff")))
    chart.setTitleFont(QFont("Segoe UI", 11, QFont.Weight.DemiBold))

    for axis in chart.axes():
        axis.setGridLineColor(QColor("#233552"))
        axis.setLinePenColor(QColor("#1c2a43"))
        axis.setLabelsColor(QColor("#8ea6c5"))
        axis.setLabelsFont(QFont("Segoe UI", 9))
