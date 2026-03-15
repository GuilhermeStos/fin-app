from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
)

from ..constants import APP_NAME
from ..formatters import format_currency_brl
from ..models import AppSettings
from ..repository import FinanceRepository
from .widgets import MetricCard, SectionHeading


class OnboardingDialog(QDialog):
    def __init__(self, repository: FinanceRepository, parent=None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.setWindowTitle(f"{APP_NAME} - Configuracao inicial")
        self.setModal(True)
        self.resize(760, 420)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        intro_card = QFrame()
        intro_card.setProperty("surface", "hero")
        intro_layout = QVBoxLayout(intro_card)
        intro_layout.setContentsMargins(24, 24, 24, 24)
        intro_layout.setSpacing(14)

        eyebrow = QLabel("Primeiro acesso")
        eyebrow.setProperty("role", "eyebrow")
        intro_layout.addWidget(eyebrow)

        title = QLabel("Prepare a base do seu Fluxo 60-20-20")
        title.setWordWrap(True)
        title.setProperty("role", "page_title")
        intro_layout.addWidget(title)

        body = QLabel(
            "O app nasce limpo e funciona offline. Defina o saldo de partida e a renda base mensal para "
            "comecar com limites coerentes ja no primeiro mes."
        )
        body.setWordWrap(True)
        body.setProperty("role", "muted")
        intro_layout.addWidget(body)

        cards_row = QHBoxLayout()
        for title_text, ratio_text in (
            ("Necessidades", "60%"),
            ("Investimentos", "20%"),
            ("Lazer", "20%"),
        ):
            card = MetricCard(title_text, detail="Distribuicao inicial do metodo.", accent="accent")
            card.set_value(ratio_text)
            cards_row.addWidget(card, 1)
        intro_layout.addLayout(cards_row)
        intro_layout.addStretch(1)
        layout.addWidget(intro_card, 1)

        form_card = QFrame()
        form_card.setProperty("surface", "card")
        form_layout = QVBoxLayout(form_card)
        form_layout.setContentsMargins(24, 24, 24, 24)
        form_layout.setSpacing(16)
        form_layout.addWidget(
            SectionHeading(
                "Configuracao inicial",
                "Esses valores podem ser ajustados depois na pagina de Planejamento.",
            )
        )

        self.starting_balance = QDoubleSpinBox()
        self.starting_balance.setRange(0, 999_999_999)
        self.starting_balance.setDecimals(2)
        self.starting_balance.setPrefix("R$ ")

        self.default_income = QDoubleSpinBox()
        self.default_income.setRange(0, 999_999_999)
        self.default_income.setDecimals(2)
        self.default_income.setPrefix("R$ ")

        form = QFormLayout()
        form.addRow("Saldo inicial", self.starting_balance)
        form.addRow("Renda base mensal", self.default_income)
        form_layout.addLayout(form)

        preview = QLabel(
            f"Exemplo: renda base {format_currency_brl(5000)} gera teto de {format_currency_brl(3000)} para Necessidades."
        )
        preview.setProperty("role", "muted")
        preview.setWordWrap(True)
        form_layout.addWidget(preview)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        form_layout.addStretch(1)
        form_layout.addWidget(buttons, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addWidget(form_card, 1)

    def _save(self) -> None:
        try:
            self.repository.save_settings(
                AppSettings(
                    starting_balance=float(self.starting_balance.value()),
                    default_monthly_income=float(self.default_income.value()),
                    currency="BRL",
                    locale="pt-BR",
                    completed_onboarding=True,
                )
            )
        except ValueError as error:
            QMessageBox.critical(self, "Nao foi possivel salvar", str(error))
            return
        self.accept()
