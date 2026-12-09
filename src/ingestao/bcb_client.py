"""Cliente HTTP para a API de Séries Temporais (SGS) do Banco Central do Brasil."""

from __future__ import annotations

import logging
import time
from datetime import date, timedelta
from typing import Any

import requests

from src.config import Settings

logger = logging.getLogger(__name__)


def split_date_windows(
    start_date: date,
    end_date: date,
    max_days: int = 365,
) -> list[tuple[date, date]]:
    """Divide um intervalo em janelas menores (sempre abaixo do teto de 10 anos do BCB)."""
    if start_date > end_date:
        return []
    windows: list[tuple[date, date]] = []
    cursor = start_date
    while cursor <= end_date:
        window_end = min(cursor + timedelta(days=max_days - 1), end_date)
        windows.append((cursor, window_end))
        cursor = window_end + timedelta(days=1)
    return windows


class BCBClient:
    """Consulta séries diárias do SGS (Selic 432 e Dólar 10813)."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base_url = settings.bcb_base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "RadarExpansao-PetViva/1.0",
            }
        )

    def fetch_serie_window(
        self,
        serie_codigo: int,
        data_inicial: date,
        data_final: date,
    ) -> tuple[str, dict[str, Any], Any]:
        """Consulta uma janela de datas obrigatórias (dd/MM/yyyy) na API SGS."""
        endpoint = f"{self.base_url}/bcdata.sgs.{serie_codigo}/dados"
        params = {
            "formato": "json",
            "dataInicial": data_inicial.strftime("%d/%m/%Y"),
            "dataFinal": data_final.strftime("%d/%m/%Y"),
        }

        last_error: Exception | None = None
        for attempt in range(1, self.settings.max_retries + 1):
            try:
                response = self.session.get(
                    endpoint,
                    params=params,
                    timeout=self.settings.request_timeout_sec,
                )
                response.raise_for_status()
                payload = response.json()
                time.sleep(self.settings.request_delay_sec)
                return endpoint, params, payload
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                wait_sec = 2 ** (attempt - 1)
                logger.warning(
                    "Tentativa %d/%d falhou para BCB série %d (%s a %s): %s",
                    attempt,
                    self.settings.max_retries,
                    serie_codigo,
                    params["dataInicial"],
                    params["dataFinal"],
                    exc,
                )
                time.sleep(wait_sec)
        raise RuntimeError(
            f"Falha ao consultar BCB série {serie_codigo}: {last_error}"
        ) from last_error
