"""Dashboard Executivo Streamlit — Radar de Expansão PetViva (Camada Gold)."""

from __future__ import annotations

import os
import sys
from datetime import date
from pathlib import Path

ROOT_DIR = str(Path(__file__).resolve().parents[2])
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.config import PESOS_RANKING
from src.db import get_engine

st.set_page_config(
    page_title="Radar de Expansão — PetViva",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _resolve_database_url() -> str:
    """Lê DATABASE_URL do Streamlit Secrets (cloud) ou variável de ambiente (.env)."""
    try:
        if "DATABASE_URL" in st.secrets:
            return str(st.secrets["DATABASE_URL"]).strip()
    except Exception:
        pass
    return os.getenv("DATABASE_URL", "").strip()


def _build_demo_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Gera amostra ilustrativa para pré-visualização quando DATABASE_URL não está configurada."""
    ranking = pd.DataFrame(
        [
            {
                "municipio_id": 3509502,
                "ranking_nacional": 1,
                "ranking_estadual": 1,
                "municipio_nome": "Campinas",
                "estado_sigla": "SP",
                "estado_nome": "São Paulo",
                "regiao_nome": "Sudeste",
                "porte_municipio": "Grande (> 500k)",
                "populacao_atual": 1185977,
                "crescimento_pop_pct": 4.8,
                "pib_reais": 72900000000.0,
                "pib_per_capita": 61468.0,
                "acima_media_pib_uf": True,
                "nota_pib_per_capita": 96.5,
                "nota_populacao": 99.7,
                "nota_crescimento_pop": 82.0,
                "nota_pib_total": 99.8,
                "nota_final": 94.89,
                "tier_prioridade": "Tier 1 — Prioridade Máxima (Top 5%)",
            },
            {
                "municipio_id": 4202404,
                "ranking_nacional": 2,
                "ranking_estadual": 1,
                "municipio_nome": "Blumenau",
                "estado_sigla": "SC",
                "estado_nome": "Santa Catarina",
                "regiao_nome": "Sul",
                "porte_municipio": "Médio (100k–500k)",
                "populacao_atual": 380597,
                "crescimento_pop_pct": 6.4,
                "pib_reais": 22100000000.0,
                "pib_per_capita": 58066.0,
                "acima_media_pib_uf": True,
                "nota_pib_per_capita": 95.1,
                "nota_populacao": 98.4,
                "nota_crescimento_pop": 89.2,
                "nota_pib_total": 98.6,
                "nota_final": 95.26,
                "tier_prioridade": "Tier 1 — Prioridade Máxima (Top 5%)",
            },
            {
                "municipio_id": 3520509,
                "ranking_nacional": 3,
                "ranking_estadual": 2,
                "municipio_nome": "Indaiatuba",
                "estado_sigla": "SP",
                "estado_nome": "São Paulo",
                "regiao_nome": "Sudeste",
                "porte_municipio": "Médio (100k–500k)",
                "populacao_atual": 267800,
                "crescimento_pop_pct": 8.9,
                "pib_reais": 18400000000.0,
                "pib_per_capita": 68708.0,
                "acima_media_pib_uf": True,
                "nota_pib_per_capita": 97.4,
                "nota_populacao": 97.2,
                "nota_crescimento_pop": 94.1,
                "nota_pib_total": 98.1,
                "nota_final": 96.75,
                "tier_prioridade": "Tier 1 — Prioridade Máxima (Top 5%)",
            },
            {
                "municipio_id": 3170206,
                "ranking_nacional": 4,
                "ranking_estadual": 1,
                "municipio_nome": "Uberlândia",
                "estado_sigla": "MG",
                "estado_nome": "Minas Gerais",
                "regiao_nome": "Sudeste",
                "porte_municipio": "Grande (> 500k)",
                "populacao_atual": 754954,
                "crescimento_pop_pct": 7.1,
                "pib_reais": 43100000000.0,
                "pib_per_capita": 57090.0,
                "acima_media_pib_uf": True,
                "nota_pib_per_capita": 94.6,
                "nota_populacao": 99.4,
                "nota_crescimento_pop": 90.5,
                "nota_pib_total": 99.3,
                "nota_final": 95.69,
                "tier_prioridade": "Tier 1 — Prioridade Máxima (Top 5%)",
            },
            {
                "municipio_id": 4115200,
                "ranking_nacional": 5,
                "ranking_estadual": 1,
                "municipio_nome": "Maringá",
                "estado_sigla": "PR",
                "estado_nome": "Paraná",
                "regiao_nome": "Sul",
                "porte_municipio": "Médio (100k–500k)",
                "populacao_atual": 425983,
                "crescimento_pop_pct": 5.5,
                "pib_reais": 23600000000.0,
                "pib_per_capita": 55401.0,
                "acima_media_pib_uf": True,
                "nota_pib_per_capita": 93.8,
                "nota_populacao": 98.6,
                "nota_crescimento_pop": 85.4,
                "nota_pib_total": 98.8,
                "nota_final": 94.06,
                "tier_prioridade": "Tier 1 — Prioridade Máxima (Top 5%)",
            },
        ]
    ).sort_values("nota_final", ascending=False).reset_index(drop=True)
    ranking["ranking_nacional"] = range(1, len(ranking) + 1)

    macro = pd.DataFrame(
        [
            {
                "ano_mes": f"2025-{m:02d}",
                "data_ref": date(2025, m, 1),
                "selic_media_pct": 11.25 + (m * 0.1),
                "selic_fim_mes_pct": 11.25 + (m * 0.1),
                "selic_var_12m_pp": 0.75,
                "dolar_medio_brl": 5.45 + (m * 0.02),
                "dolar_fim_mes_brl": 5.48 + (m * 0.02),
                "dolar_var_12m_pct": 4.2,
                "ipca_mensal_pct": 0.35,
                "ipca_acumulado_12m_pct": 4.45,
                "semaforo_expansao": "Seletivo",
                "resumo_momento": "Cenário intermediário (dados demonstrativos): conecte o Supabase para dados reais do IBGE e Banco Central.",
            }
            for m in range(1, 13)
        ]
    )
    return ranking, macro


@st.cache_data(ttl=600)
def load_gold_tables(db_url: str) -> tuple[pd.DataFrame, pd.DataFrame, bool]:
    """Lê exclusivamente da camada Gold no Supabase (ou retorna modo demonstração)."""
    if not db_url:
        rank_demo, macro_demo = _build_demo_data()
        return rank_demo, macro_demo, True

    engine = get_engine(db_url)
    df_rank = pd.read_sql(
        "SELECT * FROM gold.ranking_expansao ORDER BY ranking_nacional ASC",
        engine,
    )
    df_macro = pd.read_sql(
        "SELECT * FROM gold.contexto_macro ORDER BY data_ref ASC",
        engine,
    )
    return df_rank, df_macro, False


def format_brl(value: float | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"R$ {value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def format_int(value: float | int | None) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{int(round(value)):,}".replace(",", ".")


def main() -> None:
    db_url = _resolve_database_url()
    try:
        df_rank, df_macro, is_demo = load_gold_tables(db_url)
    except Exception as exc:
        st.error(
            f"Não foi possível conectar ao Supabase para ler a camada Gold: {exc}"
        )
        st.info(
            "Verifique a variável `DATABASE_URL` no arquivo `.env` (ou em Streamlit Secrets) "
            "e garanta que o pipeline `python -m src.run_pipeline --init-db` já foi executado."
        )
        return

    # Cabeçalho Executivo
    st.title("🐾 Radar de Expansão — PetViva")
    st.caption(
        "Inteligência de Mercado para expansão nacional de Pet Shops | "
        "Fontes oficiais: IBGE & Banco Central do Brasil (Lakehouse Bronze → Silver → Gold)"
    )

    if is_demo:
        st.warning(
            "**Modo Demonstração ativo:** `DATABASE_URL` não foi configurada. "
            "Preencha `.env` com a conexão do Supabase e rode `python -m src.run_pipeline --init-db` "
            "para visualizar todos os 5.570 municípios do Brasil."
        )

    # Sidebar — Filtros Globais
    st.sidebar.header("🔎 Filtros de Expansão")

    regioes = sorted(df_rank["regiao_nome"].dropna().unique().tolist())
    regioes_sel = st.sidebar.multiselect("Região", regioes, default=regioes)

    df_step = df_rank[df_rank["regiao_nome"].isin(regioes_sel)] if regioes_sel else df_rank
    estados = sorted(df_step["estado_sigla"].dropna().unique().tolist())
    estados_sel = st.sidebar.multiselect("Estado (UF)", estados, default=[])

    portes = [
        "Grande (> 500k)",
        "Médio (100k–500k)",
        "Médio-Pequeno (50k–100k)",
        "Pequeno (< 50k)",
        "Sem dado",
    ]
    portes_disp = [p for p in portes if p in df_rank["porte_municipio"].unique()]
    portes_sel = st.sidebar.multiselect("Porte do Município", portes_disp, default=portes_disp)

    apenas_acima_uf = st.sidebar.checkbox(
        "Apenas PIB per capita acima da média do estado", value=False
    )
    top_n = st.sidebar.slider("Quantidade de cidades no Top Ranking", 5, 50, 15, step=5)

    # Aplica filtros
    df_filt = df_rank.copy()
    if regioes_sel:
        df_filt = df_filt[df_filt["regiao_nome"].isin(regioes_sel)]
    if estados_sel:
        df_filt = df_filt[df_filt["estado_sigla"].isin(estados_sel)]
    if portes_sel:
        df_filt = df_filt[df_filt["porte_municipio"].isin(portes_sel)]
    if apenas_acima_uf:
        df_filt = df_filt[df_filt["acima_media_pib_uf"] == True]  # noqa: E712

    # Abas principais
    tab_rank, tab_explorar, tab_macro, tab_metodo = st.tabs(
        [
            "🏆 Ranking de Expansão",
            "🏙️ Explorar Municípios",
            "📈 Contexto Macroeconômico",
            "📘 Metodologia & Rastreabilidade",
        ]
    )

    # -------------------------------------------------------------------------
    # TAB 1: RANKING DE EXPANSÃO
    # -------------------------------------------------------------------------
    with tab_rank:
        if df_filt.empty:
            st.info("Nenhum município encontrado para os filtros selecionados.")
        else:
            lider = df_filt.iloc[0]
            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Municípios Filtrados", format_int(len(df_filt)))
            col2.metric(
                "1º Candidato no Filtro",
                f"{lider['municipio_nome']} ({lider['estado_sigla']})",
                f"Nota {lider['nota_final']:.1f}/100",
            )
            col3.metric(
                "PIB per Capita Médio (Filtro)",
                format_brl(df_filt["pib_per_capita"].mean()),
            )
            if not df_macro.empty:
                ultimo_macro = df_macro.iloc[-1]
                col4.metric(
                    "Semáforo Macroeconômico",
                    str(ultimo_macro["semaforo_expansao"]),
                    f"Selic {ultimo_macro['selic_fim_mes_pct']:.2f}% a.a.",
                )

            top_df = df_filt.head(top_n).copy()
            top_df["cidade_uf"] = top_df["municipio_nome"] + " (" + top_df["estado_sigla"] + ")"

            fig_bar = px.bar(
                top_df.sort_values("nota_final", ascending=True),
                x="nota_final",
                y="cidade_uf",
                color="regiao_nome",
                orientation="h",
                text="nota_final",
                title=f"Top {len(top_df)} Municípios Prioritários para Nova Unidade PetViva",
                labels={
                    "nota_final": "Nota Final (0–100)",
                    "cidade_uf": "Município",
                    "regiao_nome": "Região",
                },
            )
            fig_bar.update_traces(texttemplate="%{text:.1f}", textposition="outside")
            fig_bar.update_layout(height=max(420, len(top_df) * 28), xaxis_range=[0, 108])
            st.plotly_chart(fig_bar, use_container_width=True)

            st.subheader("Tabela Detalhada do Ranking")
            display_cols = [
                "ranking_nacional",
                "ranking_estadual",
                "municipio_nome",
                "estado_sigla",
                "regiao_nome",
                "porte_municipio",
                "populacao_atual",
                "crescimento_pop_pct",
                "pib_per_capita",
                "nota_final",
                "tier_prioridade",
            ]
            st.dataframe(
                df_filt[display_cols].rename(
                    columns={
                        "ranking_nacional": "Rank BR",
                        "ranking_estadual": "Rank UF",
                        "municipio_nome": "Município",
                        "estado_sigla": "UF",
                        "regiao_nome": "Região",
                        "porte_municipio": "Porte",
                        "populacao_atual": "População",
                        "crescimento_pop_pct": "Cresc. Pop (%)",
                        "pib_per_capita": "PIB per Capita (R$)",
                        "nota_final": "Nota Final",
                        "tier_prioridade": "Prioridade",
                    }
                ),
                use_container_width=True,
                hide_index=True,
            )

            csv_bytes = df_filt.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "⬇️ Exportar Ranking Filtrado (CSV)",
                data=csv_bytes,
                file_name="ranking_expansao_petviva.csv",
                mime="text/csv",
            )

    # -------------------------------------------------------------------------
    # TAB 2: EXPLORAR MUNICÍPIOS & CIDADES MÉDIAS
    # -------------------------------------------------------------------------
    with tab_explorar:
        if df_filt.empty:
            st.info("Ajuste os filtros na barra lateral para explorar municípios.")
        else:
            st.subheader("Dispersão: População × PIB per Capita")
            scatter_df = df_filt.dropna(subset=["populacao_atual", "pib_per_capita"]).head(500)
            fig_scatter = px.scatter(
                scatter_df,
                x="populacao_atual",
                y="pib_per_capita",
                color="nota_final",
                size="nota_final",
                hover_name="municipio_nome",
                hover_data={
                    "estado_sigla": True,
                    "porte_municipio": True,
                    "crescimento_pop_pct": ":.2f",
                    "nota_final": ":.2f",
                },
                log_x=True,
                color_continuous_scale="Viridis",
                labels={
                    "populacao_atual": "População Estimada (escala log)",
                    "pib_per_capita": "PIB per Capita (R$)",
                    "nota_final": "Nota Final",
                },
            )
            st.plotly_chart(fig_scatter, use_container_width=True)

            st.subheader("Ficha Individual do Município")
            opcoes_mun = (
                df_filt["municipio_nome"] + " - " + df_filt["estado_sigla"]
            ).tolist()
            escolha = st.selectbox("Selecione um município para decompor a nota:", opcoes_mun)
            idx = opcoes_mun.index(escolha)
            row = df_filt.iloc[idx]

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("População", format_int(row["populacao_atual"]))
            c2.metric("PIB per Capita", format_brl(row["pib_per_capita"]))
            c3.metric(
                "Crescimento Pop.",
                f"{row['crescimento_pop_pct']:.2f}%"
                if pd.notna(row["crescimento_pop_pct"])
                else "—",
            )
            c4.metric("Nota Final", f"{row['nota_final']:.2f} / 100")

            subnotas = pd.DataFrame(
                {
                    "Critério": [
                        "PIB per Capita (40%)",
                        "População (30%)",
                        "Crescimento Pop. (20%)",
                        "PIB Total (10%)",
                    ],
                    "Subnota (0–100)": [
                        row["nota_pib_per_capita"],
                        row["nota_populacao"],
                        row["nota_crescimento_pop"],
                        row["nota_pib_total"],
                    ],
                }
            )
            fig_sub = px.bar(
                subnotas,
                x="Critério",
                y="Subnota (0–100)",
                text="Subnota (0–100)",
                range_y=[0, 110],
                title=f"Composição da Nota — {row['municipio_nome']} ({row['estado_sigla']})",
            )
            fig_sub.update_traces(texttemplate="%{text:.1f}", textposition="outside")
            st.plotly_chart(fig_sub, use_container_width=True)

    # -------------------------------------------------------------------------
    # TAB 3: CONTEXTO MACROECONÔMICO
    # -------------------------------------------------------------------------
    with tab_macro:
        if df_macro.empty:
            st.info("Sem dados macroeconômicos carregados na camada Gold.")
        else:
            ultimo = df_macro.iloc[-1]
            cor_banner = {
                "Favorável": st.success,
                "Seletivo": st.warning,
                "Cauteloso": st.error,
            }.get(str(ultimo["semaforo_expansao"]), st.info)

            cor_banner(
                f"**Semáforo de Expansão ({ultimo['ano_mes']}): {ultimo['semaforo_expansao']}** — "
                f"{ultimo['resumo_momento']}"
            )

            m1, m2, m3 = st.columns(3)
            m1.metric(
                "Meta Selic (% a.a.)",
                f"{ultimo['selic_fim_mes_pct']:.2f}%"
                if pd.notna(ultimo["selic_fim_mes_pct"])
                else "—",
                f"{ultimo['selic_var_12m_pp']:+.2f} p.p. (12m)"
                if pd.notna(ultimo["selic_var_12m_pp"])
                else None,
                delta_color="inverse",
            )
            m2.metric(
                "Dólar Comercial (R$)",
                f"R$ {ultimo['dolar_fim_mes_brl']:.2f}"
                if pd.notna(ultimo["dolar_fim_mes_brl"])
                else "—",
                f"{ultimo['dolar_var_12m_pct']:+.2f}% (12m)"
                if pd.notna(ultimo["dolar_var_12m_pct"])
                else None,
                delta_color="inverse",
            )
            m3.metric(
                "IPCA Acumulado 12m",
                f"{ultimo['ipca_acumulado_12m_pct']:.2f}%"
                if pd.notna(ultimo["ipca_acumulado_12m_pct"])
                else "—",
                f"Mês: {ultimo['ipca_mensal_pct']:.2f}%"
                if pd.notna(ultimo["ipca_mensal_pct"])
                else None,
                delta_color="inverse",
            )

            g1, g2 = st.columns(2)
            with g1:
                fig_selic = px.line(
                    df_macro,
                    x="ano_mes",
                    y="selic_fim_mes_pct",
                    markers=True,
                    title="Evolução da Meta Selic (% a.a.)",
                    labels={"ano_mes": "Mês", "selic_fim_mes_pct": "Selic (% a.a.)"},
                )
                st.plotly_chart(fig_selic, use_container_width=True)

            with g2:
                fig_dolar = px.line(
                    df_macro,
                    x="ano_mes",
                    y="dolar_fim_mes_brl",
                    markers=True,
                    title="Evolução do Dólar Comercial (R$)",
                    labels={"ano_mes": "Mês", "dolar_fim_mes_brl": "Dólar (R$)"},
                )
                st.plotly_chart(fig_dolar, use_container_width=True)

            fig_ipca = go.Figure()
            fig_ipca.add_trace(
                go.Bar(
                    x=df_macro["ano_mes"],
                    y=df_macro["ipca_mensal_pct"],
                    name="IPCA Mensal (%)",
                )
            )
            fig_ipca.add_trace(
                go.Scatter(
                    x=df_macro["ano_mes"],
                    y=df_macro["ipca_acumulado_12m_pct"],
                    name="IPCA Acumulado 12m (%)",
                    yaxis="y2",
                    mode="lines+markers",
                )
            )
            fig_ipca.update_layout(
                title="Inflação (IPCA Mensal vs. Acumulado 12 Meses)",
                yaxis={"title": "IPCA Mensal (%)"},
                yaxis2={"title": "Acumulado 12m (%)", "overlaying": "y", "side": "right"},
                legend={"orientation": "h", "y": 1.12},
            )
            st.plotly_chart(fig_ipca, use_container_width=True)

    # -------------------------------------------------------------------------
    # TAB 4: METODOLOGIA & RASTREABILIDADE
    # -------------------------------------------------------------------------
    with tab_metodo:
        st.subheader("Como o Ranking PetViva é Calculado")
        st.markdown(
            f"""
            Cada um dos **5.570 municípios brasileiros** recebe uma subnota de **0 a 100** por **percentil nacional**
            em quatro dimensões alinhadas ao negócio de pet shops:

            - **PIB per Capita ({int(PESOS_RANKING['pib_per_capita'] * 100)}%):** proxy de renda discricionária para rações super premium, estética pet e clínica veterinária.
            - **População Estimada ({int(PESOS_RANKING['populacao'] * 100)}%):** massa crítica de potenciais tutores e animais domésticos.
            - **Crescimento Populacional ({int(PESOS_RANKING['crescimento_pop'] * 100)}%):** dinamismo demográfico e menor saturação competitiva.
            - **PIB Total ({int(PESOS_RANKING['pib_total'] * 100)}%):** densidade comercial e atração regional.

            **Por que percentil?** O uso de percentis impede que municípios extremos (como São Paulo capital ou cidades com PIB distorcido por royalties) comprimam a nota de cidades médias de alto potencial.

            **Alinhamento Temporal (População × PIB):** Como o PIB Municipal do IBGE é divulgado com cerca de 2 anos de defasagem, o cálculo do **PIB per capita** divide o PIB do ano mais recente disponível pela população daquele mesmo ano.

            **Linhagem no Lakehouse (Supabase):**
            `APIs Oficiais (IBGE + BCB)` → `bronze.* (JSONB imutável)` → `silver.* (Modelo Estrela)` → `gold.* (Ranking & Macro)` → `Streamlit`.
            """
        )


if __name__ == "__main__":
    main()
