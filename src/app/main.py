"""Radar de Expansão: a tela.

Uso: uv run streamlit run src/app/main.py

A tela só lê a gold, filtra e apresenta. Notas, pesos e indicadores vêm prontos do banco
(sql/07_gold_atualizar.sql). O que muda por ramo fica em dado, e não em `if` por ramo.
"""
import os

import pandas as pd
import plotly.graph_objects as go
import psycopg
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

AZUL = "#257de0"
CINZA_TEXTO = "#666666"
CINZA_GRADE = "#e6e8eb"

# Ordem e rótulo dos critérios na tela. Os pesos e os sentidos vêm de gold.criterios_vertical.
CRITERIOS = {
    "populacao": "População",
    "renda": "Renda",
    "crescimento_estrutural": "Crescimento de longo prazo",
    "crescimento_recente": "Crescimento recente",
    "estabilidade_economica": "Estabilidade da economia",
    "concorrencia": "Concorrência",
    "ritmo_abertura": "Ritmo de abertura",
}
# Quando a tela avisa que a cidade foge do padrão. Vale para qualquer ramo.
PESO_IMPORTANTE = 20      # critério com esse peso ou mais é central para o ramo
NOTA_BAIXA = 40           # nota abaixo disso num critério central vira observação
NOTA_EXTREMA = 10         # entre as 10% piores das cidades avaliadas

SINAIS = {
    "favoravel": ("✅", "Momento favorável", "Nenhum dos três indicadores pesa contra abrir agora."),
    "atencao": ("⚠️", "Momento de atenção", "Um dos três indicadores pesa contra. Vale rever o custo do investimento."),
    "cautela": ("🛑", "Momento de cautela", "Dois ou mais indicadores pesam contra. A melhor cidade não compensa um momento ruim."),
}


# Dados -----------------------------------------------------------------------------

def url_do_banco():
    try:
        return st.secrets["DATABASE_URL"]
    except Exception:
        return os.environ.get("DATABASE_URL")


@st.cache_data(ttl=3600, show_spinner="Carregando os dados...")
def consultar(sql):
    url = url_do_banco()
    if not url:
        raise RuntimeError("DATABASE_URL não configurada.")
    with psycopg.connect(url, connect_timeout=20) as conexao:
        with conexao.cursor() as cursor:
            cursor.execute(sql)
            colunas = [coluna.name for coluna in cursor.description]
            tabela = pd.DataFrame(cursor.fetchall(), columns=colunas)
    for coluna in tabela.columns:  # numeric do Postgres chega como Decimal
        if tabela[coluna].dtype == object and tabela[coluna].notna().any() and hasattr(tabela[coluna].dropna().iloc[0], "as_tuple"):
            tabela[coluna] = tabela[coluna].astype(float)
    return tabela


def carregar():
    verticais = consultar("select * from gold.verticais order by nome")
    criterios = consultar("select * from gold.criterios_vertical")
    ranking = consultar(
        """select r.*, i.municipio, i.uf, i.regiao, i.ano_populacao, i.ano_renda, i.renda_anterior,
                  i.ano_renda_anterior, i.renda_variacao_nominal_pct, i.inflacao_entre_censos_pct,
                  i.renda_variacao_real_pct, i.pib_per_capita, i.ano_pib
             from gold.ranking_expansao r
             join gold.indicadores_municipio i using (municipio_id)"""
    )
    municipios = consultar("select * from gold.indicadores_municipio")
    macro = consultar("select * from gold.contexto_macro order by mes")
    return verticais, criterios, ranking, municipios, macro


# Formatação ------------------------------------------------------------------------

def numero(valor, casas=0):
    if pd.isna(valor):
        return "sem dado"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def reais(valor, casas=0):
    return "sem dado" if pd.isna(valor) else "R$ " + numero(valor, casas)


def com_sinal(valor, casas=1):
    return "sem dado" if pd.isna(valor) else ("+" if valor > 0 else "") + numero(valor, casas)


def frase(criterio, cidade):
    """Motivo em linguagem simples, montado com o valor e a nota que já estão na gold."""
    nota = numero(cidade[f"nota_{criterio}"])
    valor = cidade[f"valor_{criterio}"]
    if criterio == "populacao":
        return f"**População:** {numero(valor)} habitantes, mais que {nota}% das cidades avaliadas."
    if criterio == "renda":
        return f"**Renda:** {reais(valor)} por pessoa ao mês (Censo {int(cidade['ano_renda'])}), mais que {nota}% das cidades avaliadas."
    if criterio == "crescimento_estrutural":
        return f"**Crescimento de longo prazo:** a população variou {com_sinal(valor, 2)}% ao ano entre 2010 e 2022, mais que {nota}% das cidades avaliadas."
    if criterio == "crescimento_recente":
        return f"**Crescimento recente:** a população variou {com_sinal(valor, 2)}% ao ano desde 2022 (estimativa do IBGE), mais que {nota}% das cidades avaliadas."
    if criterio == "estabilidade_economica":
        return f"**Estabilidade da economia:** o PIB oscila {numero(valor, 1)} pontos de um ano para o outro, menos que {nota}% das cidades avaliadas."
    if criterio == "concorrencia":
        return (f"**Concorrência:** {numero(cidade['unidades_atual'])} estabelecimentos do ramo "
                f"({numero(valor, 1)} por 100 mil habitantes), menos que {nota}% das cidades avaliadas.")
    return (f"**Ritmo de abertura:** eram {numero(cidade['unidades_inicio'])} estabelecimentos em {int(cidade['ano_unidades_inicio'])} "
            f"e são {numero(cidade['unidades_atual'])} em {int(cidade['ano_unidades_atual'])}. Abriu menos que {nota}% das cidades avaliadas.")


def observacoes(cidade, pesos):
    """Pontos em que a cidade foge do padrão. Não mudam a nota: só avisam quem lê."""
    avisos = []
    for criterio, rotulo in CRITERIOS.items():
        peso, nota = pesos.get(criterio, 0), cidade[f"nota_{criterio}"]
        if peso >= PESO_IMPORTANTE and nota < NOTA_BAIXA:
            avisos.append(f"**{rotulo} abaixo do esperado para o ramo.** O critério pesa {numero(peso)}% na nota e a cidade supera "
                          f"só {numero(nota)}% das avaliadas. Ela entrou na lista pelos outros critérios.")
    if cidade["nota_estabilidade_economica"] < NOTA_EXTREMA:
        avisos.append(f"**Economia instável.** O PIB oscila {numero(cidade['valor_estabilidade_economica'], 1)} pontos de um ano para o outro, "
                      "entre as 10% que mais oscilam. Costuma indicar dependência de um setor só.")
    if cidade["nota_ritmo_abertura"] < NOTA_EXTREMA:
        avisos.append(f"**Concorrentes abrindo rápido.** Eram {numero(cidade['unidades_inicio'])} estabelecimentos do ramo em "
                      f"{int(cidade['ano_unidades_inicio'])} e são {numero(cidade['unidades_atual'])} em {int(cidade['ano_unidades_atual'])}, "
                      "entre as 10% que mais abriram. Pode ser mercado aquecido ou corrida de concorrentes.")
    if pd.notna(cidade["renda_variacao_real_pct"]) and cidade["renda_variacao_real_pct"] < 0:
        avisos.append(f"**Renda perdeu poder de compra.** Entre {int(cidade['ano_renda_anterior'])} e {int(cidade['ano_renda'])} a renda por pessoa "
                      f"variou {com_sinal(cidade['renda_variacao_real_pct'])}% já descontada a inflação.")
    return avisos


# Blocos da tela --------------------------------------------------------------------

def mostrar_momento(macro):
    com_sinal_definido = macro[macro["sinal_momento"].notna()]
    if com_sinal_definido.empty:
        return
    mes = com_sinal_definido.iloc[-1]
    icone, titulo, leitura = SINAIS[mes["sinal_momento"]]
    with st.container(border=True):
        esquerda, selic, ipca, dolar = st.columns([2.2, 1, 1, 1])
        esquerda.markdown(f"#### {icone} {titulo}")
        esquerda.caption(f"{leitura} Referência: {pd.Timestamp(mes['mes']).strftime('%m/%Y')}.")
        selic.metric("Selic", f"{numero(mes['selic_meta'], 2)}% a.a.", f"{com_sinal(mes['selic_var_12m'], 2)} p.p. em 12 meses", delta_color="inverse")
        ipca.metric("Inflação em 12 meses", f"{numero(mes['ipca_12m'], 2)}%", "acima de 4,5%" if mes["ipca_12m"] > 4.5 else "até 4,5%",
                    delta_color="inverse" if mes["ipca_12m"] > 4.5 else "off")
        dolar.metric("Dólar", reais(mes["cambio_medio"], 2), f"{com_sinal(mes['cambio_var_12m_pct'], 1)}% em 12 meses", delta_color="inverse")


def mostrar_cidade(posicao, cidade, pesos):
    contribuicao = {c: cidade[f"nota_{c}"] * pesos.get(c, 0) for c in CRITERIOS}
    fortes = sorted(contribuicao, key=contribuicao.get, reverse=True)[:3]

    with st.container(border=True):
        titulo, nota = st.columns([4, 1])
        titulo.markdown(f"### {posicao}º {cidade['municipio']} ({cidade['uf']})")
        titulo.caption(f"{cidade['regiao']} · {cidade['posicao_brasil']}ª no Brasil · {cidade['posicao_uf']}ª no estado")
        nota.metric("Nota", f"{numero(cidade['nota_final'], 1)} de 100")
        st.markdown("**Por que foi recomendada**")
        for criterio in fortes:
            st.markdown("- " + frase(criterio, cidade))
        avisos = observacoes(cidade, pesos)
        if avisos:
            st.markdown("**Observações**")
            for aviso in avisos:
                st.markdown("- ⚠️ " + aviso)
        with st.expander("Ver todos os critérios e a evolução da renda"):
            linhas = pd.DataFrame({
                "Critério": [CRITERIOS[c] for c in CRITERIOS],
                "Peso (%)": [pesos.get(c, 0) for c in CRITERIOS],
                "Nota (0 a 100)": [cidade[f"nota_{c}"] for c in CRITERIOS],
            })
            st.dataframe(linhas, hide_index=True, width="stretch", column_config={
                "Nota (0 a 100)": st.column_config.ProgressColumn(format="%.0f", min_value=0, max_value=100),
                "Peso (%)": st.column_config.NumberColumn(format="%d"),
            })
            for criterio in CRITERIOS:
                st.markdown("- " + frase(criterio, cidade))
            if pd.notna(cidade["renda_anterior"]):
                st.markdown(
                    f"**Evolução da renda (referência, fora da nota):** {reais(cidade['renda_anterior'])} por pessoa em "
                    f"{int(cidade['ano_renda_anterior'])} e {reais(cidade['valor_renda'])} em {int(cidade['ano_renda'])}, "
                    f"variação de {com_sinal(cidade['renda_variacao_nominal_pct'])}%. A inflação do período foi de "
                    f"{numero(cidade['inflacao_entre_censos_pct'], 1)}%, então a variação real foi de "
                    f"{com_sinal(cidade['renda_variacao_real_pct'])}%."
                )
            st.caption(f"PIB per capita de {int(cidade['ano_pib'])}: {reais(cidade['pib_per_capita'])}. Fica fora da nota, porque mede o que a cidade produz, e não o que o morador ganha.")


def grafico_linha(dados, coluna, titulo, sufixo, casas):
    figura = go.Figure(go.Scatter(
        x=dados["mes"], y=dados[coluna], mode="lines", line=dict(color=AZUL, width=2),
        hovertemplate="%{x|%m/%Y}: %{y:,." + str(casas) + "f}" + sufixo + "<extra></extra>",
    ))
    figura.update_layout(
        title=dict(text=titulo, font=dict(size=15, color="#191919")), height=280, margin=dict(l=10, r=10, t=45, b=10),
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", hovermode="x unified", showlegend=False, separators=",.",
        xaxis=dict(showgrid=False, linecolor=CINZA_GRADE, tickfont=dict(color=CINZA_TEXTO)),
        yaxis=dict(gridcolor=CINZA_GRADE, zeroline=False, ticksuffix=sufixo, tickfont=dict(color=CINZA_TEXTO)),
    )
    st.plotly_chart(figura, width="stretch", config={"displayModeBar": False})


def aba_recomendacao(ranking, verticais, criterios, municipios):
    seletor_ramo, seletor_tipo, seletor_local = st.columns([2, 1, 2])
    nome = seletor_ramo.selectbox("Ramo de negócio", verticais["nome"])
    vertical = verticais[verticais["nome"] == nome].iloc[0]
    tipo = seletor_tipo.selectbox("Onde procurar", ["Brasil", "Região", "Estado"])
    do_ramo = ranking[ranking["vertical_id"] == vertical["vertical_id"]]
    if tipo == "Região":
        local = seletor_local.selectbox("Região", sorted(municipios["regiao"].unique()))
        do_ramo = do_ramo[do_ramo["regiao"] == local]
    elif tipo == "Estado":
        local = seletor_local.selectbox("Estado", sorted(municipios["uf"].unique()))
        do_ramo = do_ramo[do_ramo["uf"] == local]
    pesos = criterios[criterios["vertical_id"] == vertical["vertical_id"]].set_index("criterio")["peso_pct"].to_dict()

    st.caption(f"Foram avaliadas {numero(len(do_ramo))} cidades com {numero(vertical['populacao_minima'])} habitantes ou mais. "
               f"A concorrência é medida pela atividade “{vertical['cnae_descricao']}” (CNAE {vertical['cnae_codigo']}).")
    if vertical["concorrencia_precisao"] == "aproximada":
        st.warning(vertical["observacao"], icon="⚠️")
    if do_ramo.empty:
        st.info("Nenhuma cidade desse recorte atinge o porte mínimo do ramo.")
        return vertical, pesos
    for posicao, (_, cidade) in enumerate(do_ramo.sort_values("posicao_brasil").head(5).iterrows(), start=1):
        mostrar_cidade(posicao, cidade, pesos)
    return vertical, pesos


def aba_calculo(vertical, criterios):
    st.markdown(f"#### Como a nota de **{vertical['nome']}** é calculada")
    st.markdown(
        "Cada cidade recebe, em cada critério, uma nota de 0 a 100: a porcentagem das cidades avaliadas que ela supera. "
        "A nota final é a soma das notas multiplicadas pelos pesos. Os pesos mudam de um ramo para outro."
    )
    do_ramo = criterios[criterios["vertical_id"] == vertical["vertical_id"]].set_index("criterio").reindex(list(CRITERIOS))
    st.dataframe(pd.DataFrame({
        "Critério": list(CRITERIOS.values()),
        "Peso (%)": do_ramo["peso_pct"].values,
        "O que conta a favor": ["Valor maior" if s == "maior_melhor" else "Valor menor" for s in do_ramo["sentido"]],
        "Por que esse peso": do_ramo["justificativa"].values,
    }), hide_index=True, width="stretch", column_config={"Peso (%)": st.column_config.NumberColumn(format="%d")})
    st.markdown(
        "- **Fontes:** IBGE (população, Censo, PIB, cadastro de empresas) e Banco Central (Selic e dólar).\n"
        "- **Renda:** rendimento domiciliar por pessoa do Censo 2022. Só existe nos Censos.\n"
        "- **Estabilidade da economia:** quanto o PIB da cidade oscila de um ano para o outro, nos últimos 10 anos.\n"
        "- **Concorrência e ritmo de abertura:** contagem de estabelecimentos da atividade, de 2022 a 2024. A contagem não distingue loja pequena de rede grande.\n"
        "- **Momento econômico:** não entra na nota. Aparece como um sinal separado, no topo da tela."
    )


def aba_cidades(municipios):
    st.markdown("#### Consulta por cidade")
    filtro_uf, filtro_visao = st.columns([1, 3])
    uf = filtro_uf.selectbox("Estado", ["Todos"] + sorted(municipios["uf"].unique()), key="uf_consulta")
    visao = filtro_visao.selectbox("O que você quer ver", [
        "As 10 cidades mais populosas",
        "As que mais cresceram entre 2010 e 2022",
        "As que mais cresceram desde 2022",
        "As de maior PIB per capita",
        "Cidades médias (100 a 500 mil habitantes) com PIB per capita acima da média do estado",
    ])
    dados = municipios if uf == "Todos" else municipios[municipios["uf"] == uf]
    if visao.startswith("As 10"):
        dados = dados.sort_values("populacao", ascending=False).head(10)
    elif "2010" in visao:
        dados = dados.sort_values("crescimento_estrutural_aa", ascending=False).head(20)
    elif "desde 2022" in visao:
        dados = dados.sort_values("crescimento_recente_aa", ascending=False).head(20)
    elif visao.startswith("As de maior"):
        dados = dados.sort_values("pib_per_capita", ascending=False).head(20)
    else:
        dados = dados[dados["populacao"].between(100000, 500000) & (dados["pib_per_capita"] > dados["pib_per_capita_media_uf"])]
        dados = dados.sort_values("pib_per_capita", ascending=False)
    st.dataframe(dados[[
        "municipio", "uf", "regiao", "populacao", "crescimento_estrutural_aa", "crescimento_recente_aa",
        "pib_per_capita", "pib_per_capita_media_uf", "renda_domiciliar_per_capita", "renda_variacao_real_pct",
    ]], hide_index=True, width="stretch", column_config={
        "municipio": "Cidade", "uf": "UF", "regiao": "Região",
        "populacao": st.column_config.NumberColumn("População", format="localized"),
        "crescimento_estrutural_aa": st.column_config.NumberColumn("Cresc. 2010-2022 (% a.a.)", format="%.2f"),
        "crescimento_recente_aa": st.column_config.NumberColumn("Cresc. desde 2022 (% a.a.)", format="%.2f"),
        "pib_per_capita": st.column_config.NumberColumn("PIB per capita (R$)", format="localized"),
        "pib_per_capita_media_uf": st.column_config.NumberColumn("Média do estado (R$)", format="localized"),
        "renda_domiciliar_per_capita": st.column_config.NumberColumn("Renda por pessoa (R$/mês)", format="localized"),
        "renda_variacao_real_pct": st.column_config.NumberColumn("Renda real 2010-2022 (%)", format="%.1f"),
    })
    st.caption("PIB per capita de 2023, renda do Censo 2022 e população estimada pelo IBGE para o ano mais recente.")

    st.markdown("#### Onde estão as cidades com PIB per capita acima da média do próprio estado")
    acima = municipios[municipios["pib_per_capita"] > municipios["pib_per_capita_media_uf"]]
    por_regiao = acima.groupby("regiao").size().sort_values()
    figura = go.Figure(go.Bar(
        x=por_regiao.values, y=por_regiao.index, orientation="h", marker=dict(color=AZUL, cornerradius=4),
        text=por_regiao.values, textposition="outside", hovertemplate="%{y}: %{x} cidades<extra></extra>",
    ))
    figura.update_layout(height=260, margin=dict(l=10, r=40, t=10, b=10), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff", bargap=0.45,
                         xaxis=dict(visible=False), yaxis=dict(tickfont=dict(color="#191919")))
    st.plotly_chart(figura, width="stretch", config={"displayModeBar": False})


def aba_cenario(macro):
    st.markdown("#### Juros, inflação e dólar")
    periodo = st.radio("Período", ["5 anos", "10 anos", "Desde 2000"], horizontal=True)
    meses = {"5 anos": 60, "10 anos": 120}.get(periodo, len(macro))
    dados = macro.tail(meses)
    grafico_linha(dados, "selic_meta", "Selic (meta, % ao ano)", "%", 2)
    st.caption("Selic mais alta encarece o financiamento de uma nova unidade.")
    grafico_linha(dados.dropna(subset=["ipca_12m"]), "ipca_12m", "Inflação acumulada em 12 meses (IPCA, %)", "%", 2)
    st.caption("Inflação acima de 4,5% em 12 meses conta contra no sinal de momento.")
    grafico_linha(dados, "cambio_medio", "Dólar (média do mês, R$)", "", 2)
    st.caption("Dólar mais caro encarece equipamentos e produtos importados.")


def main():
    st.set_page_config(page_title="Radar de Expansão", page_icon="📍", layout="wide")
    st.title("Radar de Expansão")
    st.markdown("Escolha o ramo de negócio e veja as cinco cidades mais indicadas para abrir a próxima unidade, com os motivos.")
    try:
        verticais, criterios, ranking, municipios, macro = carregar()
    except Exception as erro:
        st.error(f"Não foi possível ler os dados. Tente de novo em alguns minutos. ({type(erro).__name__})")
        st.stop()

    mostrar_momento(macro)
    recomendacao, calculo, cidades, cenario = st.tabs(["Recomendação", "Como a nota é calculada", "Consulta por cidade", "Cenário econômico"])
    with recomendacao:
        vertical, _ = aba_recomendacao(ranking, verticais, criterios, municipios)
    with calculo:
        aba_calculo(vertical, criterios)
    with cidades:
        aba_cidades(municipios)
    with cenario:
        aba_cenario(macro)
    atualizado = pd.Timestamp(ranking["atualizado_em"].max()).tz_convert("America/Sao_Paulo")
    st.caption(f"Dados do IBGE e do Banco Central. Última atualização: {atualizado.strftime('%d/%m/%Y às %H:%M')}. A atualização é automática, toda segunda-feira.")


main()
