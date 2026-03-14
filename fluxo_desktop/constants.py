from __future__ import annotations

from datetime import datetime, timezone

from .models import AppSettings, BudgetBucket, Category

APP_NAME = "Fluxo 60-20-20"
APP_DATA_DIRNAME = "Fluxo602020"
DATABASE_FILENAME = "fluxo_602020.sqlite3"

BUCKET_LABELS: dict[BudgetBucket, str] = {
    BudgetBucket.NECESSIDADES: "Necessidades",
    BudgetBucket.INVESTIMENTOS: "Investimentos",
    BudgetBucket.LAZER: "Lazer",
}

BUCKET_DESCRIPTIONS: dict[BudgetBucket, str] = {
    BudgetBucket.NECESSIDADES: "Essenciais do mes: moradia, mercado, saude e transporte.",
    BudgetBucket.INVESTIMENTOS: "Reserva, dividas estrategicas, aportes e objetivos futuros.",
    BudgetBucket.LAZER: "Consumo opcional, conforto e experiencias.",
}

BUCKET_RATIOS: dict[BudgetBucket, float] = {
    BudgetBucket.NECESSIDADES: 0.6,
    BudgetBucket.INVESTIMENTOS: 0.2,
    BudgetBucket.LAZER: 0.2,
}

DEFAULT_SETTINGS = AppSettings(
    starting_balance=0.0,
    default_monthly_income=0.0,
    currency="BRL",
    locale="pt-BR",
    completed_onboarding=False,
)


def _seeded_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_categories() -> list[Category]:
    seeded_at = _seeded_timestamp()
    return [
        Category("moradia", "Moradia", "#19a974", None, True, seeded_at, seeded_at),
        Category("alimentacao", "Alimentacao", "#f97316", None, True, seeded_at, seeded_at),
        Category("transporte", "Transporte", "#38bdf8", None, True, seeded_at, seeded_at),
        Category("saude", "Saude", "#fb7185", None, True, seeded_at, seeded_at),
        Category("reserva", "Reserva", "#eab308", None, True, seeded_at, seeded_at),
        Category("lazer", "Lazer", "#a855f7", None, True, seeded_at, seeded_at),
        Category("receita", "Receita", "#0ea5e9", None, True, seeded_at, seeded_at),
    ]

