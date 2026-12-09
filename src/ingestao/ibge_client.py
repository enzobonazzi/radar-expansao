"""Cliente HTTP resiliente para a API de Localidades e Agregados do IBGE."""

from __future__ import annotations

import logging
import time
from typing import Any

import requests

from src.config import Settings

logger = logging.getLogger(__name__)


class IBGEClient:
    """Consulta a API pública do IBGE com retry, backoff e divisão em lotes."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.base_url = settings.ibge_base_url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "User-Agent": "RadarExpansao-PetViva/1.0",
            }
        )

    def _get_json(self, url: str, params: dict[str, Any] | None = None) -> Any:
        """Executa GET com retry exponencial para lidar com instabilidades da API."""
        last_error: Exception | None = None
        for attempt in range(1, self.settings.max_retries + 1):
            try:
                response = self.session.get(
                    url,
                    params=params,
                    timeout=self.settings.request_timeout_sec,
                )
                response.raise_for_status()
                return response.json()
            except (requests.RequestException, ValueError) as exc:
                last_error = exc
                wait_sec = 2 ** (attempt - 1)
                logger.warning(
                    "Tentativa %d/%d falhou para %s (%s). Aguardando %ds...",
                    attempt,
                    self.settings.max_retries,
                    url,
                    exc,
                    wait_sec,
                )
                time.sleep(wait_sec)
        raise RuntimeError(f"Falha ao consultar IBGE em {url}: {last_error}") from last_error

    def fetch_localidades(self, entidade: str) -> tuple[str, dict[str, Any], Any]:
        """Busca regioes, estados ou municipios em /api/v1/localidades."""
        if entidade not in {"regioes", "estados", "municipios"}:
            raise ValueError(f"Entidade de localidade inválida: {entidade}")
        endpoint = f"{self.base_url}/v1/localidades/{entidade}"
        payload = self._get_json(endpoint)
        return endpoint, {}, payload

    def list_periodos(self, agregado: str) -> list[str]:
        """Lista os códigos de períodos disponíveis para um agregado (ordem crescente)."""
        endpoint = f"{self.base_url}/v3/agregados/{agregado}/periodos"
        data = self._get_json(endpoint)
        periodos = [str(item["id"]) for item in data if "id" in item]
        return sorted(periodos)

    def fetch_agregado_por_uf(
        self,
        agregado: str,
        variavel: str,
        periodo: str,
        uf_id: int,
    ) -> tuple[str, dict[str, Any], Any]:
        """Busca um agregado municipal filtrado por UF e ano para respeitar limites da API."""
        endpoint = (
            f"{self.base_url}/v3/agregados/{agregado}/periodos/{periodo}"
            f"/variaveis/{variavel}"
        )
        params = {"localidades": f"N6[N3[{uf_id}]]"}
        payload = self._get_json(endpoint, params=params)
        time.sleep(self.settings.request_delay_sec)
        return endpoint, params, payload

    def fetch_agregado_nacional(
        self,
        agregado: str,
        variavel: str,
        periodos: list[str],
    ) -> tuple[str, dict[str, Any], Any]:
        """Busca um agregado nacional (ex.: IPCA mensal) para uma lista de períodos."""
        periodos_str = "|".join(periodos)
        endpoint = (
            f"{self.base_url}/v3/agregados/{agregado}/periodos/{periodos_str}"
            f"/variaveis/{variavel}"
        )
        params = {"localidades": "N1[all]"}
        payload = self._get_json(endpoint, params=params)
        time.sleep(self.settings.request_delay_sec)
        return endpoint, params, payload
