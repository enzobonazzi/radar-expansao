"""Testes unitários das regras de limpeza (Silver), scoring (Gold) e janelas BCB."""

from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from src.config import PESOS_RANKING
from src.ingestao.bcb_client import split_date_windows
from src.transformacao.run_gold import (
    classify_porte,
    classify_semaforo_macro,
    compute_contexto_macro,
    compute_indicadores_municipio,
    compute_ranking_expansao,
)
from src.transformacao.run_silver import flatten_ibge_agregado, parse_numeric_value


def test_parse_numeric_value_handles_ibge_missing_and_decimals() -> None:
    assert parse_numeric_value("-") is None
    assert parse_numeric_value("...") is None
    assert parse_numeric_value("..") is None
    assert parse_numeric_value("X") is None
    assert parse_numeric_value("") is None
    assert parse_numeric_value(None) is None
    assert parse_numeric_value("12345") == 12345.0
    assert parse_numeric_value("10,75") == 10.75
    assert parse_numeric_value("1.234,56") == 1234.56


def test_flatten_ibge_agregado_extracts_series() -> None:
    sample_payload = [
        {
            "id": "9324",
            "resultados": [
                {
                    "series": [
                        {
                            "localidade": {"id": "3509502", "nome": "Campinas - SP"},
                            "serie": {"2024": "1185977", "2023": "..."},
                        }
                    ]
                }
            ],
        }
    ]
    rows = flatten_ibge_agregado(sample_payload, bronze_id=99)
    assert len(rows) == 2
    by_period = {r["periodo"]: r for r in rows}
    assert by_period["2024"]["localidade_id"] == 3509502
    assert by_period["2024"]["valor"] == 1185977.0
    assert by_period["2024"]["bronze_id"] == 99
    assert by_period["2023"]["valor"] is None


def test_split_date_windows_respects_max_days() -> None:
    # 2024 é ano bissexto (366 dias), portanto 2022..2024 = 1096 dias -> 4 janelas de até 365 dias
    windows = split_date_windows(date(2022, 1, 1), date(2024, 12, 31), max_days=365)
    assert len(windows) == 4
    assert windows[0][0] == date(2022, 1, 1)
    assert windows[-1][1] == date(2024, 12, 31)
    for start, end in windows:
        assert (end - start).days < 365


def test_ranking_weights_sum_to_one() -> None:
    assert pytest.approx(sum(PESOS_RANKING.values()), rel=1e-9) == 1.0


def test_indicadores_e_ranking_gold() -> None:
    df_mun = pd.DataFrame(
        [
            {
                "municipio_id": 1,
                "municipio_nome": "Cidade Forte",
                "estado_sigla": "SP",
                "estado_nome": "São Paulo",
                "regiao_nome": "Sudeste",
            },
            {
                "municipio_id": 2,
                "municipio_nome": "Cidade Menor",
                "estado_sigla": "SP",
                "estado_nome": "São Paulo",
                "regiao_nome": "Sudeste",
            },
        ]
    )
    # PIB disponível apenas em 2021, população em 2021 e 2024
    df_fato = pd.DataFrame(
        [
            {"municipio_id": 1, "ano": 2021, "populacao": 200_000, "pib_mil_reais": 12_000_000, "pib_reais": 12_000_000_000},
            {"municipio_id": 1, "ano": 2024, "populacao": 220_000, "pib_mil_reais": None, "pib_reais": None},
            {"municipio_id": 2, "ano": 2021, "populacao": 40_000, "pib_mil_reais": 800_000, "pib_reais": 800_000_000},
            {"municipio_id": 2, "ano": 2024, "populacao": 40_400, "pib_mil_reais": None, "pib_reais": None},
        ]
    )

    df_ind = compute_indicadores_municipio(df_mun, df_fato)
    forte = df_ind[df_ind["municipio_id"] == 1].iloc[0]
    # PIB per capita deve usar a população de 2021 (200k), não 2024 (220k)
    assert forte["pib_per_capita"] == 60000.0
    assert forte["crescimento_pop_pct"] == 10.0
    assert forte["porte_municipio"] == "Médio (100k–500k)"
    assert bool(forte["acima_media_pib_uf"]) is True

    df_rank = compute_ranking_expansao(df_ind)
    assert df_rank.iloc[0]["municipio_nome"] == "Cidade Forte"
    assert df_rank.iloc[0]["ranking_nacional"] == 1
    assert df_rank.iloc[0]["nota_final"] > df_rank.iloc[1]["nota_final"]


def test_contexto_macro_compounded_ipca_and_semaforo() -> None:
    # 12 meses de IPCA constante de 0.5% => acumulado composto = (1.005^12 - 1)*100 = 6.17%
    rows = []
    for month in range(1, 13):
        dt = date(2024, month, 1)
        rows.append({"data": dt, "indicador": "ipca_mensal", "valor": 0.5})
        rows.append({"data": dt, "indicador": "selic_meta", "valor": 10.5})
        rows.append({"data": dt, "indicador": "dolar_comercial", "valor": 5.0})

    df_macro = compute_contexto_macro(pd.DataFrame(rows))
    last_row = df_macro.iloc[-1]
    assert last_row["ipca_acumulado_12m_pct"] == 6.17
    assert last_row["semaforo_expansao"] == "Cauteloso"

    label_fav, _ = classify_semaforo_macro(10.0, -1.0, 3.8, 1.5)
    assert label_fav == "Favorável"
    assert classify_porte(30_000) == "Pequeno (< 50k)"
