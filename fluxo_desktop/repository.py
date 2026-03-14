from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .constants import DEFAULT_SETTINGS, default_categories
from .formatters import round_currency
from .models import (
    AppSettings,
    BudgetBucket,
    Category,
    IncomeSource,
    MonthlyPlan,
    Transaction,
    TransactionType,
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class FinanceRepository:
    def __init__(self, database_path: Path | str) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _connection(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    id TEXT PRIMARY KEY,
                    currency TEXT NOT NULL,
                    locale TEXT NOT NULL,
                    starting_balance REAL NOT NULL,
                    default_monthly_income REAL NOT NULL,
                    completed_onboarding INTEGER NOT NULL
                );

                CREATE TABLE IF NOT EXISTS categories (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    color TEXT NOT NULL,
                    icon TEXT,
                    active INTEGER NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    id TEXT PRIMARY KEY,
                    date TEXT NOT NULL,
                    type TEXT NOT NULL,
                    amount REAL NOT NULL,
                    description TEXT NOT NULL,
                    category_id TEXT NOT NULL,
                    bucket TEXT,
                    income_source TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(category_id) REFERENCES categories(id)
                );

                CREATE TABLE IF NOT EXISTS monthly_plans (
                    month TEXT PRIMARY KEY,
                    planned_base_income REAL NOT NULL
                );
                """
            )

            exists = connection.execute("SELECT COUNT(*) AS count FROM settings").fetchone()["count"]
            if not exists:
                connection.execute(
                    """
                    INSERT INTO settings (id, currency, locale, starting_balance, default_monthly_income, completed_onboarding)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "app",
                        DEFAULT_SETTINGS.currency,
                        DEFAULT_SETTINGS.locale,
                        DEFAULT_SETTINGS.starting_balance,
                        DEFAULT_SETTINGS.default_monthly_income,
                        int(DEFAULT_SETTINGS.completed_onboarding),
                    ),
                )

            categories_exist = connection.execute("SELECT COUNT(*) AS count FROM categories").fetchone()["count"]
            if not categories_exist:
                connection.executemany(
                    """
                    INSERT INTO categories (id, name, color, icon, active, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            category.id,
                            category.name,
                            category.color,
                            category.icon,
                            int(category.active),
                            category.created_at,
                            category.updated_at,
                        )
                        for category in default_categories()
                    ],
                )

    def get_settings(self) -> AppSettings:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM settings WHERE id = 'app'").fetchone()
        if row is None:
            return DEFAULT_SETTINGS
        return AppSettings(
            starting_balance=float(row["starting_balance"]),
            default_monthly_income=float(row["default_monthly_income"]),
            currency=row["currency"],
            locale=row["locale"],
            completed_onboarding=bool(row["completed_onboarding"]),
        )

    def save_settings(self, settings: AppSettings) -> None:
        self._validate_money(settings.starting_balance, "Saldo inicial")
        self._validate_money(settings.default_monthly_income, "Renda mensal")
        with self._connection() as connection:
            connection.execute(
                """
                UPDATE settings
                SET currency = ?, locale = ?, starting_balance = ?, default_monthly_income = ?, completed_onboarding = ?
                WHERE id = 'app'
                """,
                (
                    settings.currency,
                    settings.locale,
                    round_currency(settings.starting_balance),
                    round_currency(settings.default_monthly_income),
                    int(settings.completed_onboarding),
                ),
            )

    def list_categories(self, *, active_only: bool = False) -> list[Category]:
        query = "SELECT * FROM categories"
        params: tuple[object, ...] = ()
        if active_only:
            query += " WHERE active = 1"
        query += " ORDER BY active DESC, name COLLATE NOCASE ASC"
        with self._connection() as connection:
            rows = connection.execute(query, params).fetchall()
        return [self._row_to_category(row) for row in rows]

    def save_category(
        self,
        *,
        category_id: str | None,
        name: str,
        color: str,
        active: bool = True,
        icon: str | None = None,
    ) -> str:
        cleaned_name = name.strip()
        if not cleaned_name:
            raise ValueError("Nome da categoria obrigatorio.")

        now = _utc_now()
        category_key = category_id or str(uuid4())
        with self._connection() as connection:
            existing = connection.execute("SELECT created_at FROM categories WHERE id = ?", (category_key,)).fetchone()
            connection.execute(
                """
                INSERT INTO categories (id, name, color, icon, active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    color = excluded.color,
                    icon = excluded.icon,
                    active = excluded.active,
                    updated_at = excluded.updated_at
                """,
                (
                    category_key,
                    cleaned_name,
                    color,
                    icon,
                    int(active),
                    existing["created_at"] if existing else now,
                    now,
                ),
            )
        return category_key

    def toggle_category(self, category_id: str, active: bool) -> None:
        with self._connection() as connection:
            connection.execute(
                "UPDATE categories SET active = ?, updated_at = ? WHERE id = ?",
                (int(active), _utc_now(), category_id),
            )

    def delete_category(self, category_id: str) -> None:
        with self._connection() as connection:
            transaction_count = connection.execute(
                "SELECT COUNT(*) AS count FROM transactions WHERE category_id = ?",
                (category_id,),
            ).fetchone()["count"]
            if transaction_count:
                raise ValueError("Nao e possivel excluir categoria com lancamentos associados.")
            connection.execute("DELETE FROM categories WHERE id = ?", (category_id,))

    def list_transactions(
        self,
        *,
        month: str | None = None,
        transaction_type: TransactionType | None = None,
        category_id: str | None = None,
        limit: int | None = None,
    ) -> list[Transaction]:
        query = "SELECT * FROM transactions WHERE 1 = 1"
        params: list[object] = []
        if month:
            query += " AND substr(date, 1, 7) = ?"
            params.append(month)
        if transaction_type:
            query += " AND type = ?"
            params.append(transaction_type.value)
        if category_id:
            query += " AND category_id = ?"
            params.append(category_id)
        query += " ORDER BY date DESC, updated_at DESC"
        if limit is not None:
            query += " LIMIT ?"
            params.append(limit)
        with self._connection() as connection:
            rows = connection.execute(query, tuple(params)).fetchall()
        return [self._row_to_transaction(row) for row in rows]

    def get_transaction(self, transaction_id: str) -> Transaction | None:
        with self._connection() as connection:
            row = connection.execute("SELECT * FROM transactions WHERE id = ?", (transaction_id,)).fetchone()
        return self._row_to_transaction(row) if row else None

    def save_transaction(
        self,
        *,
        transaction_id: str | None,
        date: str,
        transaction_type: TransactionType,
        amount: float,
        description: str,
        category_id: str,
        bucket: BudgetBucket | None,
        income_source: IncomeSource | None,
    ) -> str:
        self._validate_money(amount, "Valor")
        if transaction_type == TransactionType.EXPENSE and bucket is None:
            raise ValueError("Despesas precisam de um bloco 60-20-20.")
        if transaction_type == TransactionType.INCOME and income_source is None:
            raise ValueError("Receitas precisam indicar se sao base ou extra.")
        if not description.strip():
            raise ValueError("Descricao obrigatoria.")
        if not category_id:
            raise ValueError("Categoria obrigatoria.")

        now = _utc_now()
        entry_id = transaction_id or str(uuid4())
        with self._connection() as connection:
            existing = connection.execute("SELECT created_at FROM transactions WHERE id = ?", (entry_id,)).fetchone()
            connection.execute(
                """
                INSERT INTO transactions (
                    id, date, type, amount, description, category_id, bucket, income_source, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    date = excluded.date,
                    type = excluded.type,
                    amount = excluded.amount,
                    description = excluded.description,
                    category_id = excluded.category_id,
                    bucket = excluded.bucket,
                    income_source = excluded.income_source,
                    updated_at = excluded.updated_at
                """,
                (
                    entry_id,
                    date,
                    transaction_type.value,
                    round_currency(amount),
                    description.strip(),
                    category_id,
                    bucket.value if bucket else None,
                    income_source.value if income_source else None,
                    existing["created_at"] if existing else now,
                    now,
                ),
            )
        return entry_id

    def delete_transaction(self, transaction_id: str) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))

    def list_monthly_plans(self) -> list[MonthlyPlan]:
        with self._connection() as connection:
            rows = connection.execute(
                "SELECT month, planned_base_income FROM monthly_plans ORDER BY month DESC"
            ).fetchall()
        return [MonthlyPlan(month=row["month"], planned_base_income=float(row["planned_base_income"])) for row in rows]

    def save_monthly_plan(self, month: str, planned_base_income: float) -> None:
        self._validate_money(planned_base_income, "Renda planejada")
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO monthly_plans (month, planned_base_income)
                VALUES (?, ?)
                ON CONFLICT(month) DO UPDATE SET planned_base_income = excluded.planned_base_income
                """,
                (month, round_currency(planned_base_income)),
            )

    def delete_monthly_plan(self, month: str) -> None:
        with self._connection() as connection:
            connection.execute("DELETE FROM monthly_plans WHERE month = ?", (month,))

    @staticmethod
    def _validate_money(value: float, field_name: str) -> None:
        numeric_value = float(value)
        if value is None or numeric_value < 0 or numeric_value != numeric_value:
            raise ValueError(f"{field_name} precisa ser um valor positivo.")

    @staticmethod
    def _row_to_category(row: sqlite3.Row) -> Category:
        return Category(
            id=row["id"],
            name=row["name"],
            color=row["color"],
            icon=row["icon"],
            active=bool(row["active"]),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_transaction(row: sqlite3.Row) -> Transaction:
        return Transaction(
            id=row["id"],
            date=row["date"],
            type=TransactionType(row["type"]),
            amount=float(row["amount"]),
            description=row["description"],
            category_id=row["category_id"],
            bucket=BudgetBucket(row["bucket"]) if row["bucket"] else None,
            income_source=IncomeSource(row["income_source"]) if row["income_source"] else None,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
