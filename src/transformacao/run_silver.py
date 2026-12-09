"""Transformação Bronze -> Silver (Modelo Estrela limpo, tipado e deduplicado)."""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config import (
    IBGE_IPCA_AGREGADO,
    IBGE_PIB_AGREGADO,
    IBGE_POPULACAO_AGREGADO,
)

logger = logging.getLogger(__name__)

MISSING_TOKENS = {"", "-", "..", "...", "x", "X", "null", "None", "nan", "NaN"}

MESES_PT = {
    1: "Janeiro",
    2: "Fevereiro",
    3: "Março",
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


def parse_numeric_value(raw: Any) -> float | None:
    """Converte valores do IBGE/BCB em float, tratando ausentes ('-', '...') como None."""
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        return None if pd.isna(raw) else float(raw)

    cleaned = str(raw).strip()
    if cleaned in MISSING_TOKENS:
        return None

    # Trata padrão brasileiro com vírgula decimal
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")

    try:
        return float(cleaned)
    except ValueError:
        return None


def flatten_ibge_agregado(payload: Any, bronze_id: int) -> list[dict[str, Any]]:
    """Achata o JSON aninhado do IBGE v3 em linhas (localidade_id, periodo, valor)."""
    rows: list[dict[str, Any]] = []
    if not isinstance(payload, list):
        return rows

    for var_block in payload:
        for resultado in var_block.get("resultados", []):
            for serie_item in resultado.get("series", []):
                localidade = serie_item.get("localidade", {})
                loc_id_raw = localidade.get("id")
                if loc_id_raw is None:
                    continue
                try:
                    loc_id = int(str(loc_id_raw).strip())
                except ValueError:
                    continue

                serie_dict = serie_item.get("serie", {})
                for periodo, raw_val in serie_dict.items():
                    rows.append(
                        {
                            "localidade_id": loc_id,
                            "periodo": str(periodo).strip(),
                            "valor": parse_numeric_value(raw_val),
                            "bronze_id": bronze_id,
                        }
                    )
    return rows


def _load_latest_localidade(engine: Engine, entidade: str) -> tuple[int, list[dict[str, Any]]]:
    stmt = text(
        """
        SELECT id, payload
        FROM bronze.ibge_localidades
        WHERE entidade = :entidade
        ORDER BY ingerido_em DESC, id DESC
        LIMIT 1
        """
    )
    with engine.connect() as conn:
        row = conn.execute(stmt, {"entidade": entidade}).fetchone()
    if not row:
        raise RuntimeError(f"Nenhum registro encontrado em bronze.ibge_localidades para '{entidade}'.")
    return int(row[0]), row[1]


def _upsert_dimensoes_geograficas(engine: Engine) -> dict[str, int]:
    reg_bronze_id, regioes_payload = _load_latest_localidade(engine, "regioes")
    est_bronze_id, estados_payload = _load_latest_localidade(engine, "estados")
    mun_bronze_id, municipios_payload = _load_latest_localidade(engine, "municipios")

    regioes_rows = [
        {
            "regiao_id": int(r["id"]),
            "sigla": str(r["sigla"]).strip(),
            "nome": str(r["nome"]).strip(),
            "bronze_id": reg_bronze_id,
        }
        for r in regioes_payload
    ]

    estados_rows = [
        {
            "estado_id": int(e["id"]),
            "sigla": str(e["sigla"]).strip().upper(),
            "nome": str(e["nome"]).strip(),
            "regiao_id": int(e["regiao"]["id"]),
            "bronze_id": est_bronze_id,
        }
        for e in estados_payload
    ]

    municipios_rows: list[dict[str, Any]] = []
    for m in municipios_payload:
        microrregiao = m.get("microrregiao") or {}
        mesorregiao = microrregiao.get("mesorregiao") or {}
        uf = mesorregiao.get("UF")
        if not uf:
            regiao_imediata = m.get("regiao-imediata") or {}
            regiao_interm = regiao_imediata.get("regiao-intermediaria") or {}
            uf = regiao_interm.get("UF")
        if not uf:
            continue
        municipios_rows.append(
            {
                "municipio_id": int(m["id"]),
                "nome": str(m["nome"]).strip(),
                "estado_id": int(uf["id"]),
                "regiao_id": int(uf["regiao"]["id"]),
                "bronze_id": mun_bronze_id,
            }
        )

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO silver.dim_regiao (regiao_id, sigla, nome, bronze_id, atualizado_em)
                VALUES (:regiao_id, :sigla, :nome, :bronze_id, NOW())
                ON CONFLICT (regiao_id) DO UPDATE SET
                    sigla = EXCLUDED.sigla,
                    nome = EXCLUDED.nome,
                    bronze_id = EXCLUDED.bronze_id,
                    atualizado_em = NOW()
                """
            ),
            regioes_rows,
        )
        conn.execute(
            text(
                """
                INSERT INTO silver.dim_estado (estado_id, sigla, nome, regiao_id, bronze_id, atualizado_em)
                VALUES (:estado_id, :sigla, :nome, :regiao_id, :bronze_id, NOW())
                ON CONFLICT (estado_id) DO UPDATE SET
                    sigla = EXCLUDED.sigla,
                    nome = EXCLUDED.nome,
                    regiao_id = EXCLUDED.regiao_id,
                    bronze_id = EXCLUDED.bronze_id,
                    atualizado_em = NOW()
                """
            ),
            estados_rows,
        )
        conn.execute(
            text(
                """
                INSERT INTO silver.dim_municipio (municipio_id, nome, estado_id, regiao_id, bronze_id, atualizado_em)
                VALUES (:municipio_id, :nome, :estado_id, :regiao_id, :bronze_id, NOW())
                ON CONFLICT (municipio_id) DO UPDATE SET
                    nome = EXCLUDED.nome,
                    estado_id = EXCLUDED.estado_id,
                    regiao_id = EXCLUDED.regiao_id,
                    bronze_id = EXCLUDED.bronze_id,
                    atualizado_em = NOW()
                """
            ),
            municipios_rows,
        )

    return {
        "dim_regiao": len(regioes_rows),
        "dim_estado": len(estados_rows),
        "dim_municipio": len(municipios_rows),
    }


def _upsert_fato_municipais(engine: Engine) -> int:
    stmt = text(
        """
        SELECT id, agregado, payload, ingerido_em
        FROM bronze.ibge_agregados
        WHERE agregado IN (:pop_agr, :pib_agr)
        ORDER BY ingerido_em ASC, id ASC
        """
    )
    with engine.connect() as conn:
        bronze_rows = conn.execute(
            stmt,
            {"pop_agr": IBGE_POPULACAO_AGREGADO, "pib_agr": IBGE_PIB_AGREGADO},
        ).fetchall()

    pop_map: dict[tuple[int, int], tuple[int | None, int]] = {}
    pib_map: dict[tuple[int, int], tuple[float | None, int]] = {}

    for bronze_id, agregado, payload, _ in bronze_rows:
        for item in flatten_ibge_agregado(payload, int(bronze_id)):
            try:
                ano = int(item["periodo"][:4])
            except ValueError:
                continue
            key = (int(item["localidade_id"]), ano)
            val = item["valor"]
            if agregado == IBGE_POPULACAO_AGREGADO:
                pop_map[key] = (int(round(val)) if val is not None else None, int(bronze_id))
            elif agregado == IBGE_PIB_AGREGADO:
                pib_map[key] = (round(val, 2) if val is not None else None, int(bronze_id))

    all_keys = sorted(set(pop_map.keys()) | set(pib_map.keys()))
    if not all_keys:
        return 0

    records: list[dict[str, Any]] = []
    for mun_id, ano in all_keys:
        pop_val, pop_bid = pop_map.get((mun_id, ano), (None, None))
        pib_mil, pib_bid = pib_map.get((mun_id, ano), (None, None))
        records.append(
            {
                "municipio_id": mun_id,
                "ano": ano,
                "populacao": pop_val,
                "pib_mil_reais": pib_mil,
                "pib_reais": round(pib_mil * 1000.0, 2) if pib_mil is not None else None,
                "bronze_pop_id": pop_bid,
                "bronze_pib_id": pib_bid,
            }
        )

    upsert_stmt = text(
        """
        INSERT INTO silver.fato_indicadores_municipais
            (municipio_id, ano, populacao, pib_mil_reais, pib_reais,
             bronze_pop_id, bronze_pib_id, atualizado_em)
        VALUES
            (:municipio_id, :ano, :populacao, :pib_mil_reais, :pib_reais,
             :bronze_pop_id, :bronze_pib_id, NOW())
        ON CONFLICT (municipio_id, ano) DO UPDATE SET
            populacao = COALESCE(EXCLUDED.populacao, silver.fato_indicadores_municipais.populacao),
            pib_mil_reais = COALESCE(EXCLUDED.pib_mil_reais, silver.fato_indicadores_municipais.pib_mil_reais),
            pib_reais = COALESCE(EXCLUDED.pib_reais, silver.fato_indicadores_municipais.pib_reais),
            bronze_pop_id = COALESCE(EXCLUDED.bronze_pop_id, silver.fato_indicadores_municipais.bronze_pop_id),
            bronze_pib_id = COALESCE(EXCLUDED.bronze_pib_id, silver.fato_indicadores_municipais.bronze_pib_id),
            atualizado_em = NOW()
        """
    )

    chunk_size = 2000
    with engine.begin() as conn:
        for i in range(0, len(records), chunk_size):
            conn.execute(upsert_stmt, records[i : i + chunk_size])

    return len(records)


def _upsert_calendario_e_fato_macro(engine: Engine) -> tuple[int, int]:
    macro_map: dict[tuple[date, str], dict[str, Any]] = {}

    # 1. Séries do BCB (Selic e Dólar)
    with engine.connect() as conn:
        bcb_rows = conn.execute(
            text(
                """
                SELECT id, serie_nome, payload
                FROM bronze.bcb_series
                ORDER BY ingerido_em ASC, id ASC
                """
            )
        ).fetchall()

    for bronze_id, serie_nome, payload in bcb_rows:
        if not isinstance(payload, list):
            continue
        for item in payload:
            raw_date = item.get("data")
            raw_val = item.get("valor")
            if not raw_date:
                continue
            try:
                dt = datetime.strptime(str(raw_date).strip(), "%d/%m/%Y").date()
            except ValueError:
                continue
            macro_map[(dt, str(serie_nome))] = {
                "data": dt,
                "indicador": str(serie_nome),
                "valor": parse_numeric_value(raw_val),
                "granularidade": "diaria",
                "fonte": "BCB",
                "bronze_id": int(bronze_id),
            }

    # 2. IPCA mensal do IBGE (agregado 7060)
    with engine.connect() as conn:
        ipca_rows = conn.execute(
            text(
                """
                SELECT id, payload
                FROM bronze.ibge_agregados
                WHERE agregado = :ipca_agr
                ORDER BY ingerido_em ASC, id ASC
                """
            ),
            {"ipca_agr": IBGE_IPCA_AGREGADO},
        ).fetchall()

    for bronze_id, payload in ipca_rows:
        for item in flatten_ibge_agregado(payload, int(bronze_id)):
            periodo = item["periodo"]
            if len(periodo) != 6 or not periodo.isdigit():
                continue
            dt = date(int(periodo[:4]), int(periodo[4:6]), 1)
            macro_map[(dt, "ipca_mensal")] = {
                "data": dt,
                "indicador": "ipca_mensal",
                "valor": item["valor"],
                "granularidade": "mensal",
                "fonte": "IBGE",
                "bronze_id": int(bronze_id),
            }

    if not macro_map:
        return 0, 0

    unique_dates = sorted({dt for dt, _ in macro_map.keys()})
    cal_rows = [
        {
            "data": dt,
            "ano": dt.year,
            "mes": dt.month,
            "trimestre": (dt.month - 1) // 3 + 1,
            "ano_mes": dt.strftime("%Y-%m"),
            "nome_mes": MESES_PT[dt.month],
        }
        for dt in unique_dates
    ]

    macro_rows = list(macro_map.values())

    with engine.begin() as conn:
        conn.execute(
            text(
                """
                INSERT INTO silver.dim_calendario (data, ano, mes, trimestre, ano_mes, nome_mes)
                VALUES (:data, :ano, :mes, :trimestre, :ano_mes, :nome_mes)
                ON CONFLICT (data) DO NOTHING
                """
            ),
            cal_rows,
        )
        conn.execute(
            text(
                """
                INSERT INTO silver.fato_indicadores_macro
                    (data, indicador, valor, granularidade, fonte, bronze_id, atualizado_em)
                VALUES
                    (:data, :indicador, :valor, :granularidade, :fonte, :bronze_id, NOW())
                ON CONFLICT (data, indicador) DO UPDATE SET
                    valor = EXCLUDED.valor,
                    bronze_id = EXCLUDED.bronze_id,
                    atualizado_em = NOW()
                """
            ),
            macro_rows,
        )

    return len(cal_rows), len(macro_rows)


def run_silver_transformation(engine: Engine) -> dict[str, int]:
    """Executa a transformação completa da camada Bronze para a Silver."""
    logger.info("Iniciando transformação Bronze -> Silver...")
    stats = _upsert_dimensoes_geograficas(engine)
    stats["fato_indicadores_municipais"] = _upsert_fato_municipais(engine)
    cal_count, macro_count = _upsert_calendario_e_fato_macro(engine)
    stats["dim_calendario"] = cal_count
    stats["fato_indicadores_macro"] = macro_count
    logger.info("Transformação Silver concluída: %s", stats)
    return stats
