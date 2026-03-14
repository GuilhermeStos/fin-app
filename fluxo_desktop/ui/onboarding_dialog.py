from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
)

from ..constants import APP_NAME
from ..models import AppSettings
from ..repository import FinanceRepository


class OnboardingDialog(QDialog):
    def __init__(self, repository: FinanceRepository, parent=None) -> None:
        super().__init__(parent)
        self.repository = repository
        self.setWindowTitle(f"{APP_NAME} - Configuracao inicial")
        self.setModal(True)
        self.resize(460, 260)

        layout = QVBoxLayout(self)
        eyebrow = QLabel("Primeiro acesso")
        eyebrow.setProperty("role", "eyebrow")
        title = QLabel("Configure saldo inicial e renda base mensal")
        title.setWordWrap(True)
        body = QLabel(
            "O app desktop comeca limpo e funciona totalmente offline. "
            "Voce pode ajustar estes valores depois na aba de configuracoes."
        )
        body.setWordWrap(True)
        body.setProperty("role", "muted")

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

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(body)
        layout.addLayout(form)
        layout.addStretch(1)
        layout.addWidget(buttons, alignment=Qt.AlignmentFlag.AlignRight)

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

