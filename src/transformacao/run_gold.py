"""Transformação Silver -> Gold: indicadores municipais, ranking PetViva e macro."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

from src.config import PESOS_RANKING

logger = logging.getLogger(__name__)


def classify_porte(populacao: float | int | None) -> str:
    """Classifica o porte populacional do município conforme prd.md."""
    if populacao is None or pd.isna(populacao):
        return "Sem dado"
    pop = float(populacao)
    if pop < 50_000:
        return "Pequeno (< 50k)"
    if pop < 100_000:
        return "Médio-Pequeno (50k–100k)"
    if pop <= 500_000:
        return "Médio (100k–500k)"
    return "Grande (> 500k)"


def classify_tier(pct_rank: float) -> str:
    """Classifica a faixa de prioridade com base no percentil da nota final."""
    if pct_rank >= 0.95:
        return "Tier 1 — Prioridade Máxima (Top 5%)"
    if pct_rank >= 0.85:
        return "Tier 2 — Alto Potencial (Top 5%–15%)"
    if pct_rank >= 0.60:
        return "Tier 3 — Monitorar (Top 15%–40%)"
    return "Tier 4 — Baixa Prioridade"


def classify_semaforo_macro(
    selic_fim_mes: float | None,
    selic_var_12m_pp: float | None,
    ipca_12m: float | None,
    dolar_var_12m_pct: float | None,
) -> tuple[str, str]:
    """Determina o semáforo de timing macroeconômico para expansão de lojas."""
    if (
        (selic_fim_mes is not None and selic_fim_mes > 12.5)
        or (ipca_12m is not None and ipca_12m > 6.0)
        or (dolar_var_12m_pct is not None and dolar_var_12m_pct > 15.0)
    ):
        return (
            "Cauteloso",
            "Juros altos, inflação pressionada ou forte alta do dólar exigem priorizar apenas cidades Tier 1 com payback curto.",
        )

    selic_ok = (selic_fim_mes is not None and selic_fim_mes <= 10.5) or (
        selic_var_12m_pp is not None and selic_var_12m_pp < 0
    )
    ipca_ok = ipca_12m is None or ipca_12m <= 4.5
    dolar_ok = dolar_var_12m_pct is None or dolar_var_12m_pct <= 5.0
    if selic_ok and ipca_ok and dolar_ok:
        return (
            "Favorável",
            "Custo de capital controlado, inflação na meta e câmbio estável favorecem acelerar novas aberturas.",
        )

    return (
        "Seletivo",
        "Cenário intermediário: recomenda-se expandir de forma seletiva em cidades médias e polos com PIB per capita acima da média estadual.",
    )


def compute_indicadores_municipio(
    df_mun: pd.DataFrame,
    df_fato: pd.DataFrame,
) -> pd.DataFrame:
    """Consolida 1 linha por município com população atual, crescimento e PIB per capita."""
    if df_mun.empty:
        return pd.DataFrame()

    pop_df = df_fato.dropna(subset=["populacao"]).sort_values(["municipio_id", "ano"])
    pib_df = df_fato.dropna(subset=["pib_reais"]).sort_values(["municipio_id", "ano"])

    # População mais recente e mais antiga na janela
    pop_latest = (
        pop_df.groupby("municipio_id", as_index=False)
        .last()[["municipio_id", "ano", "populacao"]]
        .rename(columns={"ano": "ano_populacao_ref", "populacao": "populacao_atual"})
    )
    pop_oldest = (
        pop_df.groupby("municipio_id", as_index=False)
        .first()[["municipio_id", "ano", "populacao"]]
        .rename(columns={"ano": "ano_populacao_anterior", "populacao": "populacao_anterior"})
    )

    # PIB mais recente disponível
    pib_latest = (
        pib_df.groupby("municipio_id", as_index=False)
        .last()[["municipio_id", "ano", "pib_mil_reais", "pib_reais"]]
        .rename(columns={"ano": "ano_pib_ref"})
    )

    # Alinhamento temporal: população do mesmo ano do PIB (ou ano mais próximo)
    pib_with_pop = pib_latest.merge(
        pop_df[["municipio_id", "ano", "populacao"]].rename(
            columns={"ano": "ano_pib_ref", "populacao": "populacao_ano_pib"}
        ),
        on=["municipio_id", "ano_pib_ref"],
        how="left",
    )

    out = (
        df_mun.merge(pop_latest, on="municipio_id", how="left")
        .merge(pop_oldest, on="municipio_id", how="left")
        .merge(pib_with_pop, on="municipio_id", how="left")
    )

    # Fallback para população_ano_pib quando o IBGE não tiver estimativa no exato ano do PIB
    out["populacao_ano_pib"] = out["populacao_ano_pib"].fillna(out["populacao_atual"])

    # Crescimento populacional (%)
    valid_growth = (
        out["populacao_atual"].notna()
        & out["populacao_anterior"].notna()
        & (out["populacao_anterior"] > 0)
        & (out["ano_populacao_ref"] != out["ano_populacao_anterior"])
    )
    out["crescimento_pop_pct"] = np.where(
        valid_growth,
        ((out["populacao_atual"] - out["populacao_anterior"]) / out["populacao_anterior"]) * 100.0,
        np.nan,
    )
    out["crescimento_pop_pct"] = out["crescimento_pop_pct"].round(2)

    # PIB per capita (R$)
    valid_pc = (
        out["pib_reais"].notna()
        & out["populacao_ano_pib"].notna()
        & (out["populacao_ano_pib"] > 0)
    )
    out["pib_per_capita"] = np.where(
        valid_pc,
        out["pib_reais"] / out["populacao_ano_pib"],
        np.nan,
    )
    out["pib_per_capita"] = out["pib_per_capita"].round(2)

    # Média estadual do PIB per capita e flag acima da média
    uf_mean = out.groupby("estado_sigla")["pib_per_capita"].transform("mean").round(2)
    out["pib_per_capita_media_uf"] = uf_mean
    out["acima_media_pib_uf"] = np.where(
        out["pib_per_capita"].notna() & out["pib_per_capita_media_uf"].notna(),
        out["pib_per_capita"] > out["pib_per_capita_media_uf"],
        False,
    )

    out["porte_municipio"] = out["populacao_atual"].apply(classify_porte)
    return out


def compute_ranking_expansao(df_ind: pd.DataFrame) -> pd.DataFrame:
    """Calcula o ranking ponderado PetViva (40/30/20/10) usando percentis 0-100."""
    if df_ind.empty:
        return pd.DataFrame()

    df = df_ind.copy()

    def pct_score(series: pd.Series) -> pd.Series:
        return (series.rank(pct=True, method="average") * 100.0).fillna(0.0).round(2)

    df["nota_pib_per_capita"] = pct_score(df["pib_per_capita"])
    df["nota_populacao"] = pct_score(df["populacao_atual"])
    df["nota_crescimento_pop"] = pct_score(df["crescimento_pop_pct"])
    df["nota_pib_total"] = pct_score(df["pib_reais"])

    df["nota_final"] = (
        PESOS_RANKING["pib_per_capita"] * df["nota_pib_per_capita"]
        + PESOS_RANKING["populacao"] * df["nota_populacao"]
        + PESOS_RANKING["crescimento_pop"] * df["nota_crescimento_pop"]
        + PESOS_RANKING["pib_total"] * df["nota_pib_total"]
    ).round(2)

    df = df.sort_values(
        ["nota_final", "pib_per_capita", "populacao_atual"],
        ascending=[False, False, False],
        na_position="last",
    ).reset_index(drop=True)

    df["ranking_nacional"] = np.arange(1, len(df) + 1)
    df["ranking_estadual"] = (
        df.groupby("estado_sigla")["nota_final"]
        .rank(ascending=False, method="first")
        .astype(int)
    )

    final_pct = df["nota_final"].rank(pct=True, method="average")
    df["tier_prioridade"] = final_pct.apply(classify_tier)

    cols = [
        "municipio_id",
        "ranking_nacional",
        "ranking_estadual",
        "municipio_nome",
        "estado_sigla",
        "estado_nome",
        "regiao_nome",
        "porte_municipio",
        "populacao_atual",
        "crescimento_pop_pct",
        "pib_reais",
        "pib_per_capita",
        "acima_media_pib_uf",
        "nota_pib_per_capita",
        "nota_populacao",
        "nota_crescimento_pop",
        "nota_pib_total",
        "nota_final",
        "tier_prioridade",
    ]
    return df[cols]


def compute_contexto_macro(df_macro: pd.DataFrame) -> pd.DataFrame:
    """Agrega Selic, Dólar e IPCA por mês e calcula variações de 12 meses e semáforo."""
    if df_macro.empty:
        return pd.DataFrame()

    df = df_macro.copy()
    df["data"] = pd.to_datetime(df["data"])
    df["ano_mes"] = df["data"].dt.strftime("%Y-%m")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    df = df.dropna(subset=["valor"]).sort_values("data")

    selic = df[df["indicador"] == "selic_meta"].groupby("ano_mes").agg(
        selic_media_pct=("valor", "mean"),
        selic_fim_mes_pct=("valor", "last"),
    )
    dolar = df[df["indicador"] == "dolar_comercial"].groupby("ano_mes").agg(
        dolar_medio_brl=("valor", "mean"),
        dolar_fim_mes_brl=("valor", "last"),
    )
    ipca = df[df["indicador"] == "ipca_mensal"].groupby("ano_mes").agg(
        ipca_mensal_pct=("valor", "last"),
    )

    monthly = pd.concat([selic, dolar, ipca], axis=1).sort_index().reset_index()
    monthly["data_ref"] = pd.to_datetime(monthly["ano_mes"] + "-01").dt.date

    # Variações de 12 meses
    monthly["selic_var_12m_pp"] = (
        monthly["selic_fim_mes_pct"] - monthly["selic_fim_mes_pct"].shift(12)
    ).round(4)
    monthly["dolar_var_12m_pct"] = (
        ((monthly["dolar_fim_mes_brl"] / monthly["dolar_fim_mes_brl"].shift(12)) - 1.0) * 100.0
    ).round(2)

    # IPCA acumulado 12m por juros compostos: prod(1 + r/100) - 1
    ipca_factor = 1.0 + (monthly["ipca_mensal_pct"] / 100.0)
    monthly["ipca_acumulado_12m_pct"] = (
        (
            ipca_factor.rolling(window=12, min_periods=12).apply(
                lambda x: float(np.prod(x) - 1.0), raw=True
            )
        )
        * 100.0
    ).round(2)

    for col in ("selic_media_pct", "selic_fim_mes_pct", "dolar_medio_brl", "dolar_fim_mes_brl", "ipca_mensal_pct"):
        monthly[col] = monthly[col].round(4)

    semaforos = [
        classify_semaforo_macro(
            row["selic_fim_mes_pct"] if pd.notna(row["selic_fim_mes_pct"]) else None,
            row["selic_var_12m_pp"] if pd.notna(row["selic_var_12m_pp"]) else None,
            row["ipca_acumulado_12m_pct"] if pd.notna(row["ipca_acumulado_12m_pct"]) else None,
            row["dolar_var_12m_pct"] if pd.notna(row["dolar_var_12m_pct"]) else None,
        )
        for _, row in monthly.iterrows()
    ]
    monthly["semaforo_expansao"] = [s[0] for s in semaforos]
    monthly["resumo_momento"] = [s[1] for s in semaforos]

    return monthly


def _to_python_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Converte NaN/NaT de um DataFrame para None nativo do Python para inserção SQL."""
    records = df.where(pd.notna(df), None).to_dict(orient="records")
    for rec in records:
        for k, v in rec.items():
            if isinstance(v, (np.integer,)):
                rec[k] = int(v)
            elif isinstance(v, (np.floating,)):
                rec[k] = None if np.isnan(v) else float(v)
            elif isinstance(v, (np.bool_,)):
                rec[k] = bool(v)
    return records


def run_gold_transformation(engine: Engine) -> dict[str, int]:
    """Executa a transformação completa Silver -> Gold no Supabase."""
    logger.info("Iniciando transformação Silver -> Gold...")

    df_mun = pd.read_sql(
        """
        SELECT
            m.municipio_id,
            m.nome AS municipio_nome,
            e.sigla AS estado_sigla,
            e.nome AS estado_nome,
            r.nome AS regiao_nome
        FROM silver.dim_municipio m
        JOIN silver.dim_estado e ON e.estado_id = m.estado_id
        JOIN silver.dim_regiao r ON r.regiao_id = m.regiao_id
        """,
        engine,
    )
    df_fato_mun = pd.read_sql(
        """
        SELECT municipio_id, ano, populacao, pib_mil_reais, pib_reais
        FROM silver.fato_indicadores_municipais
        """,
        engine,
    )
    df_fato_macro = pd.read_sql(
        """
        SELECT data, indicador, valor
        FROM silver.fato_indicadores_macro
        """,
        engine,
    )

    df_ind = compute_indicadores_municipio(df_mun, df_fato_mun)
    df_rank = compute_ranking_expansao(df_ind)
    df_macro = compute_contexto_macro(df_fato_macro)

    with engine.begin() as conn:
        if not df_ind.empty:
            conn.execute(text("TRUNCATE TABLE gold.indicadores_municipio"))
            conn.execute(
                text(
                    """
                    INSERT INTO gold.indicadores_municipio (
                        municipio_id, municipio_nome, estado_sigla, estado_nome, regiao_nome,
                        ano_populacao_ref, populacao_atual, ano_populacao_anterior,
                        populacao_anterior, crescimento_pop_pct, ano_pib_ref,
                        pib_mil_reais, pib_reais, populacao_ano_pib, pib_per_capita,
                        pib_per_capita_media_uf, acima_media_pib_uf, porte_municipio, atualizado_em
                    ) VALUES (
                        :municipio_id, :municipio_nome, :estado_sigla, :estado_nome, :regiao_nome,
                        :ano_populacao_ref, :populacao_atual, :ano_populacao_anterior,
                        :populacao_anterior, :crescimento_pop_pct, :ano_pib_ref,
                        :pib_mil_reais, :pib_reais, :populacao_ano_pib, :pib_per_capita,
                        :pib_per_capita_media_uf, :acima_media_pib_uf, :porte_municipio, NOW()
                    )
                    """
                ),
                _to_python_records(df_ind),
            )

        if not df_rank.empty:
            conn.execute(text("TRUNCATE TABLE gold.ranking_expansao"))
            conn.execute(
                text(
                    """
                    INSERT INTO gold.ranking_expansao (
                        municipio_id, ranking_nacional, ranking_estadual, municipio_nome,
                        estado_sigla, estado_nome, regiao_nome, porte_municipio,
                        populacao_atual, crescimento_pop_pct, pib_reais, pib_per_capita,
                        acima_media_pib_uf, nota_pib_per_capita, nota_populacao,
                        nota_crescimento_pop, nota_pib_total, nota_final,
                        tier_prioridade, atualizado_em
                    ) VALUES (
                        :municipio_id, :ranking_nacional, :ranking_estadual, :municipio_nome,
                        :estado_sigla, :estado_nome, :regiao_nome, :porte_municipio,
                        :populacao_atual, :crescimento_pop_pct, :pib_reais, :pib_per_capita,
                        :acima_media_pib_uf, :nota_pib_per_capita, :nota_populacao,
                        :nota_crescimento_pop, :nota_pib_total, :nota_final,
                        :tier_prioridade, NOW()
                    )
                    """
                ),
                _to_python_records(df_rank),
            )

        if not df_macro.empty:
            conn.execute(text("TRUNCATE TABLE gold.contexto_macro"))
            conn.execute(
                text(
                    """
                    INSERT INTO gold.contexto_macro (
                        ano_mes, data_ref, selic_media_pct, selic_fim_mes_pct,
                        selic_var_12m_pp, dolar_medio_brl, dolar_fim_mes_brl,
                        dolar_var_12m_pct, ipca_mensal_pct, ipca_acumulado_12m_pct,
                        semaforo_expansao, resumo_momento, atualizado_em
                    ) VALUES (
                        :ano_mes, :data_ref, :selic_media_pct, :selic_fim_mes_pct,
                        :selic_var_12m_pp, :dolar_medio_brl, :dolar_fim_mes_brl,
                        :dolar_var_12m_pct, :ipca_mensal_pct, :ipca_acumulado_12m_pct,
                        :semaforo_expansao, :resumo_momento, NOW()
                    )
                    """
                ),
                _to_python_records(df_macro),
            )

    stats = {
        "gold.indicadores_municipio": len(df_ind),
        "gold.ranking_expansao": len(df_rank),
        "gold.contexto_macro": len(df_macro),
    }
    logger.info("Transformação Gold concluída: %s", stats)
    return stats
