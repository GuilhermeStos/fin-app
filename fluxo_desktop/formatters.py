from __future__ import annotations

from datetime import date, datetime

PT_BR_MONTHS = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Marco",
    4: "Abril",
    5: "Maio",
    6: "Junho",
    7: "Julho",
    8: "Agosto",
    9: "Setembro",
    10: "Outubro",
    11: "Novembro",
    12: "Dezembro",
}


def round_currency(value: float) -> float:
    return round(float(value) + 1e-12, 2)


def parse_month_key(value: str) -> tuple[int, int]:
    year_text, month_text = value.split("-")
    return int(year_text), int(month_text)


def current_date_string() -> str:
    return date.today().isoformat()


def current_month_key() -> str:
    today = date.today()
    return f"{today.year:04d}-{today.month:02d}"


def month_key_from_date(value: str | date) -> str:
    if isinstance(value, str):
        return value[:7]
    return f"{value.year:04d}-{value.month:02d}"


def format_month_label(month: str) -> str:
    year, month_number = parse_month_key(month)
    return f"{PT_BR_MONTHS[month_number]} {year}"


def format_date_label(value: str) -> str:
    parsed = datetime.strptime(value, "%Y-%m-%d").date()
    return parsed.strftime("%d/%m/%Y")


def format_currency_brl(value: float) -> str:
    rounded = round_currency(value)
    signal = "-" if rounded < 0 else ""
    rounded = abs(rounded)
    integer_part, decimal_part = f"{rounded:.2f}".split(".")
    chunks: list[str] = []
    while integer_part:
        chunks.append(integer_part[-3:])
        integer_part = integer_part[:-3]
    formatted_integer = ".".join(reversed(chunks)) if chunks else "0"
    return f"{signal}R$ {formatted_integer},{decimal_part}"
