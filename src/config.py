"""Configurações centralizadas do pipeline Radar de Expansão."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str
    ibge_base_url: str = "https://servicodados.ibge.gov.br/api"
    bcb_base_url: str = "https://api.bcb.gov.br/dados/serie"
    request_timeout_sec: int = 30
    request_delay_sec: float = 0.15
    max_retries: int = 3
    ibge_pop_years: int = 5
    ibge_pib_years: int = 3
    ibge_ipca_months: int = 36
    bcb_history_years: int = 3


def get_settings() -> Settings:
    """Carrega configurações a partir das variáveis de ambiente."""
    return Settings(
        database_url=os.getenv("DATABASE_URL", "").strip(),
        request_timeout_sec=int(os.getenv("REQUEST_TIMEOUT_SEC", "30")),
        request_delay_sec=float(os.getenv("IBGE_REQUEST_DELAY", "0.15")),
        max_retries=int(os.getenv("MAX_RETRIES", "3")),
        ibge_pop_years=int(os.getenv("IBGE_POP_YEARS", "5")),
        ibge_pib_years=int(os.getenv("IBGE_PIB_YEARS", "3")),
        ibge_ipca_months=int(os.getenv("IBGE_IPCA_MONTHS", "36")),
        bcb_history_years=int(os.getenv("BCB_HISTORY_YEARS", "3")),
    )


# Constantes oficiais das APIs (conforme spec.md)
IBGE_POPULACAO_AGREGADO = "6579"
IBGE_POPULACAO_VARIAVEL = "9324"

IBGE_PIB_AGREGADO = "5938"
IBGE_PIB_VARIAVEL = "37"

IBGE_IPCA_AGREGADO = "7060"
IBGE_IPCA_VARIAVEL = "63"

BCB_SERIES = {
    432: "selic_meta",
    10813: "dolar_comercial",
}

# Pesos oficiais do ranking PetViva (conforme prd.md)
PESOS_RANKING = {
    "pib_per_capita": 0.40,
    "populacao": 0.30,
    "crescimento_pop": 0.20,
    "pib_total": 0.10,
}
