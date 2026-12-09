"""Orquestração da Camada Bronze: ingestão bruta (JSONB) das APIs IBGE e BCB."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import date, timedelta
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config import (
    BCB_SERIES,
    IBGE_IPCA_AGREGADO,
    IBGE_IPCA_VARIAVEL,
    IBGE_PIB_AGREGADO,
    IBGE_PIB_VARIAVEL,
    IBGE_POPULACAO_AGREGADO,
    IBGE_POPULACAO_VARIAVEL,
    Settings,
)
from src.ingestao.bcb_client import BCBClient, split_date_windows
from src.ingestao.ibge_client import IBGEClient

logger = logging.getLogger(__name__)


def compute_payload_hash(payload: Any) -> str:
    """Gera hash SHA-256 determinístico para evitar duplicatas idênticas na Bronze."""
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _insert_localidade(
    engine: Engine,
    entidade: str,
    endpoint: str,
    parametros: dict[str, Any],
    payload: Any,
) -> bool:
    payload_hash = compute_payload_hash(payload)
    stmt = text(
        """
        INSERT INTO bronze.ibge_localidades
            (fonte, entidade, endpoint, parametros, payload, payload_hash)
        VALUES
            ('IBGE', :entidade, :endpoint, CAST(:parametros AS jsonb), CAST(:payload AS jsonb), :payload_hash)
        ON CONFLICT (entidade, payload_hash) DO NOTHING
        """
    )
    with engine.begin() as conn:
        result = conn.execute(
            stmt,
            {
                "entidade": entidade,
                "endpoint": endpoint,
                "parametros": json.dumps(parametros, ensure_ascii=False),
                "payload": json.dumps(payload, ensure_ascii=False),
                "payload_hash": payload_hash,
            },
        )
        return result.rowcount > 0


def _insert_agregado(
    engine: Engine,
    agregado: str,
    variavel: str,
    periodo: str,
    uf_id: int | None,
    endpoint: str,
    parametros: dict[str, Any],
    payload: Any,
) -> bool:
    payload_hash = compute_payload_hash(payload)
    stmt = text(
        """
        INSERT INTO bronze.ibge_agregados
            (fonte, agregado, variavel, periodo, uf_id, endpoint, parametros, payload, payload_hash)
        VALUES
            ('IBGE', :agregado, :variavel, :periodo, :uf_id, :endpoint,
             CAST(:parametros AS jsonb), CAST(:payload AS jsonb), :payload_hash)
        ON CONFLICT (agregado, variavel, periodo, COALESCE(uf_id, 0), payload_hash) DO NOTHING
        """
    )
    with engine.begin() as conn:
        result = conn.execute(
            stmt,
            {
                "agregado": agregado,
                "variavel": variavel,
                "periodo": periodo,
                "uf_id": uf_id,
                "endpoint": endpoint,
                "parametros": json.dumps(parametros, ensure_ascii=False),
                "payload": json.dumps(payload, ensure_ascii=False),
                "payload_hash": payload_hash,
            },
        )
        return result.rowcount > 0


def _insert_bcb_serie(
    engine: Engine,
    serie_codigo: int,
    serie_nome: str,
    data_inicial: date,
    data_final: date,
    endpoint: str,
    parametros: dict[str, Any],
    payload: Any,
) -> bool:
    payload_hash = compute_payload_hash(payload)
    stmt = text(
        """
        INSERT INTO bronze.bcb_series
            (fonte, serie_codigo, serie_nome, data_inicial, data_final,
             endpoint, parametros, payload, payload_hash)
        VALUES
            ('BCB', :serie_codigo, :serie_nome, :data_inicial, :data_final,
             :endpoint, CAST(:parametros AS jsonb), CAST(:payload AS jsonb), :payload_hash)
        ON CONFLICT (serie_codigo, data_inicial, data_final, payload_hash) DO NOTHING
        """
    )
    with engine.begin() as conn:
        result = conn.execute(
            stmt,
            {
                "serie_codigo": serie_codigo,
                "serie_nome": serie_nome,
                "data_inicial": data_inicial,
                "data_final": data_final,
                "endpoint": endpoint,
                "parametros": json.dumps(parametros, ensure_ascii=False),
                "payload": json.dumps(payload, ensure_ascii=False),
                "payload_hash": payload_hash,
            },
        )
        return result.rowcount > 0


def _get_existing_ibge_periods(engine: Engine, agregado: str) -> set[str]:
    stmt = text(
        "SELECT DISTINCT periodo FROM bronze.ibge_agregados WHERE agregado = :agregado"
    )
    with engine.connect() as conn:
        rows = conn.execute(stmt, {"agregado": agregado}).fetchall()
    existing: set[str] = set()
    for (periodo_str,) in rows:
        for part in str(periodo_str).split("|"):
            existing.add(part.strip())
    return existing


def _get_last_bcb_date(engine: Engine, serie_codigo: int) -> date | None:
    stmt = text(
        "SELECT MAX(data_final) FROM bronze.bcb_series WHERE serie_codigo = :serie_codigo"
    )
    with engine.connect() as conn:
        return conn.execute(stmt, {"serie_codigo": serie_codigo}).scalar()


def run_bronze_ingestion(
    engine: Engine,
    settings: Settings,
    incremental: bool = False,
) -> dict[str, int]:
    """Executa a ingestão completa ou incremental para a camada Bronze."""
    ibge = IBGEClient(settings)
    bcb = BCBClient(settings)
    stats = {"localidades": 0, "ibge_lotes": 0, "bcb_janelas": 0}

    # 1. Localidades IBGE (regioes, estados, municipios)
    uf_ids: list[int] = []
    for entidade in ("regioes", "estados", "municipios"):
        logger.info("Ingerindo localidades IBGE: %s", entidade)
        endpoint, params, payload = ibge.fetch_localidades(entidade)
        if _insert_localidade(engine, entidade, endpoint, params, payload):
            stats["localidades"] += 1
        if entidade == "estados":
            uf_ids = sorted(int(item["id"]) for item in payload)

    # 2. População Estimada (6579 / 9324) — lotes UF x Ano
    pop_periodos_all = ibge.list_periodos(IBGE_POPULACAO_AGREGADO)
    pop_target = pop_periodos_all[-settings.ibge_pop_years :]
    if incremental:
        existing_pop = _get_existing_ibge_periods(engine, IBGE_POPULACAO_AGREGADO)
        pop_target = [p for p in pop_target if p not in existing_pop]

    logger.info("População IBGE — períodos alvo: %s (%d UFs)", pop_target, len(uf_ids))
    for periodo in pop_target:
        for uf_id in uf_ids:
            try:
                endpoint, params, payload = ibge.fetch_agregado_por_uf(
                    IBGE_POPULACAO_AGREGADO, IBGE_POPULACAO_VARIAVEL, periodo, uf_id
                )
                if _insert_agregado(
                    engine,
                    IBGE_POPULACAO_AGREGADO,
                    IBGE_POPULACAO_VARIAVEL,
                    periodo,
                    uf_id,
                    endpoint,
                    params,
                    payload,
                ):
                    stats["ibge_lotes"] += 1
            except Exception as exc:
                logger.error(
                    "Erro ao ingerir População ano=%s uf=%d: %s", periodo, uf_id, exc
                )

    # 3. PIB dos Municípios (5938 / 37) — lotes UF x Ano
    pib_periodos_all = ibge.list_periodos(IBGE_PIB_AGREGADO)
    pib_target = pib_periodos_all[-settings.ibge_pib_years :]
    if incremental:
        existing_pib = _get_existing_ibge_periods(engine, IBGE_PIB_AGREGADO)
        pib_target = [p for p in pib_target if p not in existing_pib]

    logger.info("PIB Municipal IBGE — períodos alvo: %s (%d UFs)", pib_target, len(uf_ids))
    for periodo in pib_target:
        for uf_id in uf_ids:
            try:
                endpoint, params, payload = ibge.fetch_agregado_por_uf(
                    IBGE_PIB_AGREGADO, IBGE_PIB_VARIAVEL, periodo, uf_id
                )
                if _insert_agregado(
                    engine,
                    IBGE_PIB_AGREGADO,
                    IBGE_PIB_VARIAVEL,
                    periodo,
                    uf_id,
                    endpoint,
                    params,
                    payload,
                ):
                    stats["ibge_lotes"] += 1
            except Exception as exc:
                logger.error(
                    "Erro ao ingerir PIB ano=%s uf=%d: %s", periodo, uf_id, exc
                )

    # 4. IPCA Mensal Brasil (7060 / 63) — lotes de até 12 meses
    ipca_periodos_all = ibge.list_periodos(IBGE_IPCA_AGREGADO)
    ipca_target = ipca_periodos_all[-settings.ibge_ipca_months :]
    if incremental:
        existing_ipca = _get_existing_ibge_periods(engine, IBGE_IPCA_AGREGADO)
        ipca_target = [p for p in ipca_target if p not in existing_ipca]

    logger.info("IPCA IBGE — %d meses alvo", len(ipca_target))
    for i in range(0, len(ipca_target), 12):
        chunk = ipca_target[i : i + 12]
        if not chunk:
            continue
        try:
            endpoint, params, payload = ibge.fetch_agregado_nacional(
                IBGE_IPCA_AGREGADO, IBGE_IPCA_VARIAVEL, chunk
            )
            if _insert_agregado(
                engine,
                IBGE_IPCA_AGREGADO,
                IBGE_IPCA_VARIAVEL,
                "|".join(chunk),
                None,
                endpoint,
                params,
                payload,
            ):
                stats["ibge_lotes"] += 1
        except Exception as exc:
            logger.error("Erro ao ingerir IPCA chunk=%s: %s", chunk, exc)

    # 5. Banco Central SGS — Selic (432) e Dólar (10813)
    today = date.today()
    default_start = today - timedelta(days=365 * settings.bcb_history_years)
    for serie_codigo, serie_nome in BCB_SERIES.items():
        start_dt = default_start
        if incremental:
            last_dt = _get_last_bcb_date(engine, serie_codigo)
            if last_dt is not None:
                start_dt = max(default_start, last_dt - timedelta(days=5))

        windows = split_date_windows(start_dt, today, max_days=365)
        logger.info(
            "BCB %s (%d): %d janela(s) de %s até %s",
            serie_nome,
            serie_codigo,
            len(windows),
            start_dt,
            today,
        )
        for win_start, win_end in windows:
            try:
                endpoint, params, payload = bcb.fetch_serie_window(
                    serie_codigo, win_start, win_end
                )
                if _insert_bcb_serie(
                    engine,
                    serie_codigo,
                    serie_nome,
                    win_start,
                    win_end,
                    endpoint,
                    params,
                    payload,
                ):
                    stats["bcb_janelas"] += 1
            except Exception as exc:
                logger.error(
                    "Erro ao ingerir BCB %s (%s a %s): %s",
                    serie_nome,
                    win_start,
                    win_end,
                    exc,
                )

    logger.info("Ingestão Bronze finalizada: %s", stats)
    return stats
