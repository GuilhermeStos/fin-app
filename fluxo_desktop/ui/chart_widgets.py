from __future__ import annotations

from PySide6.QtCharts import QBarCategoryAxis, QBarSeries, QBarSet, QChart, QChartView, QValueAxis
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QStackedLayout, QVBoxLayout, QWidget

from .chart_data import BucketChartPoint, DailyFlowPoint
from .widgets import EmptyState
from .theme import CHART_SERIES_COLORS, apply_chart_theme


class _BaseChartCard(QWidget):
    def __init__(self, empty_title: str, empty_body: str, *, minimum_height: int = 220, parent=None) -> None:
        super().__init__(parent)
        self.stack = QStackedLayout(self)
        self.chart_view = QChartView()
        self.chart_view.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.chart_view.setMinimumHeight(minimum_height)
        self.chart_view.setStyleSheet("background: transparent; border: none;")
        self.stack.addWidget(self.chart_view)

        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.setContentsMargins(0, 0, 0, 0)
        empty_layout.addWidget(EmptyState(empty_title, empty_body))
        self.stack.addWidget(empty)

    def _show_empty(self, visible: bool) -> None:
        self.stack.setCurrentIndex(1 if visible else 0)


class BucketComparisonChart(_BaseChartCard):
    def __init__(self, parent=None) -> None:
        super().__init__(
            "Sem distribuicao para exibir",
            "Defina renda planejada ou registre receita extra para gerar os limites 60-20-20.",
            minimum_height=220,
            parent=parent,
        )

    def update_points(self, points: list[BucketChartPoint]) -> None:
        if not points or max(point.cap for point in points) <= 0:
            self._show_empty(True)
            return

        chart = QChart()
        chart.setTitle("Cap x gasto x diferenca")

        cap_set = QBarSet("Limite")
        cap_set.setColor(QColor(CHART_SERIES_COLORS["cap"]))
        actual_set = QBarSet("Gasto")
        actual_set.setColor(QColor(CHART_SERIES_COLORS["actual"]))
        variance_set = QBarSet("Diferenca")
        variance_set.setColor(QColor(CHART_SERIES_COLORS["variance"]))

        categories: list[str] = []
        max_value = 0.0
        for point in points:
            categories.append(point.label)
            cap_set.append(point.cap)
            actual_set.append(point.actual)
            variance_set.append(max(point.variance, 0.0))
            max_value = max(max_value, point.cap, point.actual, max(point.variance, 0.0))

        series = QBarSeries()
        series.append(cap_set)
        series.append(actual_set)
        series.append(variance_set)
        chart.addSeries(series)

        axis_x = QBarCategoryAxis()
        axis_x.append(categories)
        chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(axis_x)

        axis_y = QValueAxis()
        axis_y.setRange(0, max(max_value * 1.15, 1.0))
        axis_y.setLabelFormat("%.0f")
        chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_y)

        apply_chart_theme(chart)
        self.chart_view.setChart(chart)
        self._show_empty(False)


class IncomeExpenseChart(_BaseChartCard):
    def __init__(self, parent=None) -> None:
        super().__init__(
            "Nenhum movimento no periodo",
            "Os graficos do ritmo mensal aparecem assim que houver receitas ou despesas registradas.",
            minimum_height=170,
            parent=parent,
        )

    def update_points(self, points: list[DailyFlowPoint]) -> None:
        if not points:
            self._show_empty(True)
            return

        chart = QChart()
        chart.setTitle("Receitas x despesas do mes")

        income_set = QBarSet("Receitas")
        income_set.setColor(QColor(CHART_SERIES_COLORS["income"]))
        expense_set = QBarSet("Despesas")
        expense_set.setColor(QColor(CHART_SERIES_COLORS["expense"]))

        labels: list[str] = []
        max_value = 0.0
        for point in points:
            labels.append(point.label)
            income_set.append(point.income)
            expense_set.append(point.expense)
            max_value = max(max_value, point.income, point.expense)

        series = QBarSeries()
        series.append(income_set)
        series.append(expense_set)
        chart.addSeries(series)

        axis_x = QBarCategoryAxis()
        axis_x.append(labels)
        chart.addAxis(axis_x, Qt.AlignmentFlag.AlignBottom)
        series.attachAxis(axis_x)

        axis_y = QValueAxis()
        axis_y.setRange(0, max(max_value * 1.15, 1.0))
        axis_y.setLabelFormat("%.0f")
        chart.addAxis(axis_y, Qt.AlignmentFlag.AlignLeft)
        series.attachAxis(axis_y)

        apply_chart_theme(chart)
        self.chart_view.setChart(chart)
        self._show_empty(False)
