"""Conexão com o Supabase (PostgreSQL) e utilitários de banco de dados."""

from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import PROJECT_ROOT, get_settings

logger = logging.getLogger(__name__)


def _normalize_db_url(raw_url: str) -> str:
    """Normaliza URLs postgres:// para o dialeto SQLAlchemy postgresql+psycopg2://."""
    if not raw_url:
        raise ValueError(
            "DATABASE_URL não configurada. Copie .env.example para .env e informe "
            "a string de conexão PostgreSQL do Supabase."
        )
    if raw_url.startswith("postgres://"):
        return raw_url.replace("postgres://", "postgresql+psycopg2://", 1)
    if raw_url.startswith("postgresql://") and "+psycopg2" not in raw_url:
        return raw_url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return raw_url


def get_engine(database_url: str | None = None) -> Engine:
    """Cria uma Engine SQLAlchemy pronta para o Supabase/PostgreSQL."""
    url = _normalize_db_url(database_url or get_settings().database_url)
    return create_engine(
        url,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
    )


def init_database(engine: Engine) -> None:
    """Executa os scripts DDL em sql/ na ordem para criar bronze, silver e gold."""
    sql_dir = PROJECT_ROOT / "sql"
    sql_files = sorted(sql_dir.glob("*.sql"))
    if not sql_files:
        raise FileNotFoundError(f"Nenhum script SQL encontrado em {sql_dir}")

    with engine.begin() as conn:
        for sql_file in sql_files:
            logger.info("Executando DDL: %s", sql_file.name)
            sql_content = sql_file.read_text(encoding="utf-8")
            conn.execute(text(sql_content))
    logger.info("Schemas bronze, silver e gold inicializados com sucesso.")
