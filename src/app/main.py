"""Radar de Expansão: a tela.

Uso: uv run streamlit run src/app/main.py

A tela só lê a gold, filtra e apresenta. Notas, pesos e indicadores vêm prontos do banco
(sql/07_gold_atualizar.sql). O que muda por ramo fica em dado, e não em `if` por ramo.
"""
import html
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

MARINHO = "#0f2742"
SINAIS = {
    "favoravel": ("✓", "Momento favorável", "Nenhum dos três indicadores pesa contra abrir agora.", "#0b7a2a"),
    "atencao": ("!", "Momento de atenção", "Um dos três indicadores pesa contra. Vale rever o custo do investimento.", "#b26a00"),
    "cautela": ("✕", "Momento de cautela", "Dois ou mais indicadores pesam contra. A melhor cidade não compensa um momento ruim.", "#c62828"),
}

ESTILO = """
<style>
.stApp { background: #f4f6f9; }
[data-testid="stToolbar"], [data-testid="stDecoration"], footer, #MainMenu { display: none !important; }
header[data-testid="stHeader"] { background: transparent; height: 0; }
.block-container { max-width: 1680px; width: 100%; padding: 1.5rem clamp(0.75rem, 3vw, 3rem) 3rem; }
.topo { background: linear-gradient(120deg, #0f2742 0%, #173a63 100%); border-radius: 16px; padding: 28px 32px; color: #fff; margin-bottom: 18px; display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; flex-wrap: wrap; }
.topo .marca { font-size: 12px; letter-spacing: .14em; text-transform: uppercase; opacity: .7; font-weight: 600; }
.topo h1 { font-size: clamp(24px, 2.4vw, 38px); font-weight: 700; margin: 4px 0 6px; padding: 0; color: #fff; }
.topo p { margin: 0; font-size: 15px; opacity: .85; max-width: 560px; }
.topo .atualizado { font-size: 12px; opacity: .75; text-align: right; line-height: 1.5; }
.momento { background: #fff; border: 1px solid #e3e7ee; border-left: 5px solid var(--cor); border-radius: 14px; padding: 18px 22px; display: flex; gap: 28px; align-items: center; flex-wrap: wrap; margin-bottom: 8px; }
.momento .sinal { flex: 1 1 300px; }
.momento .selo { display: inline-flex; align-items: center; gap: 8px; font-weight: 700; font-size: 18px; color: #191919; }
.momento .selo i { font-style: normal; background: var(--cor); color: #fff; width: 24px; height: 24px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 14px; }
.momento .sinal p { margin: 6px 0 0; color: #5b6472; font-size: 13.5px; }
.kpi { flex: 0 1 215px; }
.kpi .delta { white-space: nowrap; }
.kpi .rotulo { font-size: 12px; color: #5b6472; text-transform: uppercase; letter-spacing: .06em; font-weight: 600; }
.kpi .valor { font-size: 26px; font-weight: 700; color: #191919; line-height: 1.25; }
.kpi .delta { display: inline-block; font-size: 12px; padding: 2px 8px; border-radius: 999px; font-weight: 500; color: #191919; }
.delta.ruim { background: #fde7e7; } .delta.bom { background: #dff3e4; } .delta.neutro { background: #eceff3; }
[class*="st-key-cidade"] { background: #fff; border-radius: 16px !important; border-color: #e3e7ee !important; box-shadow: 0 1px 2px rgba(15,39,66,.04), 0 6px 20px rgba(15,39,66,.05); padding: 22px 24px !important; }
[class*="st-key-cidade"] [data-testid="stExpander"] details { border-color: #e3e7ee; border-radius: 10px; background: #fafbfc; }
.cidade-topo { display: flex; align-items: center; gap: 16px; }
.posicao { width: 44px; height: 44px; border-radius: 12px; background: #0f2742; color: #fff; font-weight: 700; font-size: 20px; display: flex; align-items: center; justify-content: center; flex: none; }
.cidade-nome { flex: 1; }
.cidade-nome .nome { font-size: 23px; font-weight: 700; color: #191919; line-height: 1.2; }
.cidade-nome .nome span { font-weight: 600; color: #5b6472; font-size: 14px; margin-left: 8px; background: #eef1f5; border-radius: 6px; padding: 2px 7px; vertical-align: middle; }
.cidade-nome p { margin: 2px 0 0; font-size: 13px; color: #5b6472; }
.cidade-nota { text-align: right; min-width: 150px; }
.cidade-nota .valor { font-size: 34px; font-weight: 700; color: #0f2742; line-height: 1; }
.cidade-nota .de { font-size: 14px; color: #5b6472; margin-left: 2px; }
.trilho { height: 6px; background: #e9edf2; border-radius: 999px; overflow: hidden; margin-top: 8px; }
.trilho i { display: block; height: 100%; background: #257de0; border-radius: 999px; }
.cidade-corpo { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: clamp(18px, 3vw, 56px); margin-top: 18px; }
.cidade-corpo h4, .obs h4 { font-size: 12px; text-transform: uppercase; letter-spacing: .08em; color: #5b6472; font-weight: 600; margin: 0 0 10px; padding: 0; }
.motivo { display: flex; gap: 10px; margin-bottom: 10px; font-size: 14.5px; line-height: 1.45; color: #191919; }
.motivo::before { content: ''; width: 6px; height: 6px; border-radius: 50%; background: #257de0; margin-top: 8px; flex: none; }
.motivo b { font-weight: 600; }
.crit { display: grid; grid-template-columns: 235px 1fr 30px; gap: 10px; align-items: center; font-size: 13px; color: #191919; margin-bottom: 7px; }
.crit > span:first-child { white-space: nowrap; }
.crit small { color: #5b6472; font-size: 11.5px; margin-left: 6px; }
.crit .trilho { margin-top: 0; }
.crit .n { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }
.obs { background: #fff8e8; border: 1px solid #f3dfae; border-radius: 12px; padding: 14px 16px; margin-top: 16px; }
.obs h4 { color: #8a5a00; }
.obs div { font-size: 14px; line-height: 1.45; color: #191919; margin-bottom: 6px; }
.obs div:last-child { margin-bottom: 0; }
.nota-rodape { color: #5b6472; font-size: 13px; margin: 6px 0 14px; line-height: 1.5; }
.escopo { background: #fff; border: 1px solid #e3e7ee; border-radius: 10px; padding: 9px 14px; font-size: 13.5px; color: #5b6472; margin-top: 28px; line-height: 1.4; }
.escopo b { color: #191919; }
.momento .gatilhos { margin: 8px 0 0; font-size: 12.5px; color: #5b6472; }
.momento .ramo { margin: 8px 0 0; font-size: 13.5px; color: #191919; }
[class*="st-key-bloco"] { background: #fff; border-radius: 14px !important; border-color: #e3e7ee !important; padding: 16px 18px !important; }
.stTabs [data-baseweb="tab"] { font-size: 15px; font-weight: 600; }
.stTabs [data-baseweb="tab-list"] { gap: 4px; }
@media (max-width: 900px) {
  .cidade-corpo { grid-template-columns: minmax(0, 1fr); }
  .topo { padding: 22px 20px; align-items: flex-start; }
  .topo .atualizado { text-align: left; }
}
@media (max-width: 640px) {
  .momento { padding: 16px; gap: 14px 10px; }
  .escopo { margin-top: 4px; }
  .kpi .delta { white-space: normal; }
  .momento .sinal { flex: 1 1 100%; }
  .kpi { flex: 1 1 30%; min-width: 0; }
  .kpi .valor { font-size: 19px; }
  .kpi .rotulo { font-size: 10.5px; }
  .kpi .delta { font-size: 11px; padding: 2px 6px; }
  [class*="st-key-cidade"] { padding: 16px 14px !important; }
  .cidade-topo { flex-wrap: wrap; gap: 12px; }
  .posicao { width: 38px; height: 38px; font-size: 17px; }
  .cidade-nome .nome { font-size: 20px; }
  .cidade-nota { flex: 1 1 100%; text-align: left; }
  .crit { grid-template-columns: minmax(0, 1fr) 84px 28px; }
  .crit > span:first-child { white-space: normal; }
  .crit small { display: block; margin-left: 0; }
  .stTabs [data-baseweb="tab"] { font-size: 13.5px; }
}
</style>
"""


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
    """Motivo em linguagem simples: (rótulo, texto), com o valor e a nota que já estão na gold."""
    nota = numero(cidade[f"nota_{criterio}"])
    valor = cidade[f"valor_{criterio}"]
    if criterio == "populacao":
        return "População", f"{numero(valor)} habitantes, mais que {nota}% das cidades avaliadas."
    if criterio == "renda":
        return "Renda", f"{reais(valor)} por pessoa ao mês (Censo {int(cidade['ano_renda'])}), mais que {nota}% das cidades avaliadas."
    if criterio == "crescimento_estrutural":
        return "Crescimento de longo prazo", f"A população variou {com_sinal(valor, 2)}% ao ano entre 2010 e 2022, mais que {nota}% das cidades avaliadas."
    if criterio == "crescimento_recente":
        return "Crescimento recente", f"A população variou {com_sinal(valor, 2)}% ao ano desde 2022 (estimativa do IBGE), mais que {nota}% das cidades avaliadas."
    if criterio == "estabilidade_economica":
        return "Estabilidade da economia", f"O PIB oscila {numero(valor, 1)} pontos de um ano para o outro, menos que {nota}% das cidades avaliadas."
    if criterio == "concorrencia":
        return "Concorrência", (f"{numero(cidade['unidades_atual'])} estabelecimentos do ramo "
                f"({numero(valor, 1)} por 100 mil habitantes), menos que {nota}% das cidades avaliadas.")
    if cidade["ano_unidades_atual"] == cidade["ano_unidades_inicio"]:
        return "Ritmo de abertura", (f"Só há um ano de dados ({int(cidade['ano_unidades_atual'])}), então ainda não dá para medir o ritmo. "
                                     "O critério não diferencia as cidades por enquanto.")
    saldo = cidade["unidades_atual"] - cidade["unidades_inicio"]
    return "Ritmo de abertura", (f"Saldo de {com_sinal(saldo, 0)} estabelecimentos entre {int(cidade['ano_unidades_inicio'])} e "
            f"{int(cidade['ano_unidades_atual'])} (de {numero(cidade['unidades_inicio'])} para {numero(cidade['unidades_atual'])}), "
            f"menor que em {nota}% das cidades avaliadas.")


def observacoes(cidade, pesos):
    """Pontos em que a cidade foge do padrão. Não mudam a nota: só avisam quem lê."""
    avisos = []
    for criterio, rotulo in CRITERIOS.items():
        peso, nota = pesos.get(criterio, 0), cidade[f"nota_{criterio}"]
        if peso >= PESO_IMPORTANTE and nota < NOTA_BAIXA:
            avisos.append((f"{rotulo} abaixo do esperado para o ramo", f"O critério pesa {numero(peso)}% na nota e a cidade supera "
                          f"só {numero(nota)}% das avaliadas. Ela entrou na lista pelos outros critérios."))
    if cidade["nota_estabilidade_economica"] < NOTA_EXTREMA:
        avisos.append(("Economia instável", f"O PIB oscila {numero(cidade['valor_estabilidade_economica'], 1)} pontos de um ano para o outro, "
                      "entre as 10% que mais oscilam. Costuma indicar dependência de um setor só."))
    if cidade["nota_ritmo_abertura"] < NOTA_EXTREMA:
        avisos.append(("Concorrência crescendo rápido", f"Eram {numero(cidade['unidades_inicio'])} estabelecimentos do ramo em "
                      f"{int(cidade['ano_unidades_inicio'])} e são {numero(cidade['unidades_atual'])} em {int(cidade['ano_unidades_atual'])}, "
                      "entre as 10% com maior saldo. O dado é o saldo entre dois anos, e não mostra quantas abriram e quantas fecharam. Pode ser mercado aquecido ou corrida de concorrentes."))
    if pd.notna(cidade["renda_variacao_real_pct"]) and cidade["renda_variacao_real_pct"] < 0:
        avisos.append(("Renda perdeu poder de compra", f"Entre {int(cidade['ano_renda_anterior'])} e {int(cidade['ano_renda'])} a renda por pessoa "
                      f"variou {com_sinal(cidade['renda_variacao_real_pct'])}% já descontada a inflação."))
    return avisos


# Blocos da tela --------------------------------------------------------------------

def h(texto):
    return html.escape(str(texto))


def mostrar_topo(atualizado):
    st.markdown(
        '<div class="topo"><div><div class="marca">Bússola Pública</div><h1>Radar de Expansão</h1>'
        '<p>Escolha o ramo de negócio e veja até cinco cidades indicadas para abrir a próxima unidade, com os motivos.</p></div>'
        f'<div class="atualizado">Dados do IBGE e do Banco Central<br>Atualizado em {atualizado.strftime("%d/%m/%Y às %H:%M")}<br>Atualização automática pelo n8n</div></div>',
        unsafe_allow_html=True,
    )


def kpi(rotulo, valor, delta, classe):
    return f'<div class="kpi"><div class="rotulo">{h(rotulo)}</div><div class="valor">{h(valor)}</div><span class="delta {classe}">{h(delta)}</span></div>'


def mostrar_momento(macro, vertical):
    com_sinal_definido = macro[macro["sinal_momento"].notna()]
    if com_sinal_definido.empty:
        return
    mes = com_sinal_definido.iloc[-1]
    icone, titulo, leitura, cor = SINAIS[mes["sinal_momento"]]
    seta = lambda v: "▲ " if v > 0 else "▼ " if v < 0 else ""
    # Direção da inflação: o acumulado de 12 meses contra o de três meses antes, os dois já na gold.
    direcao = ""
    if len(com_sinal_definido) > 3:
        antes = com_sinal_definido.iloc[-4]["ipca_12m"]
        direcao = " · ▲ subindo em 3 meses" if mes["ipca_12m"] > antes else " · ▼ caindo em 3 meses" if mes["ipca_12m"] < antes else " · estável em 3 meses"
    do_ramo = ""
    if pd.notna(vertical.get("leitura_momento")):
        do_ramo = f'<p class="ramo"><b>Para {h(vertical["nome"].lower())}:</b> {h(vertical["leitura_momento"])}</p>'
    st.markdown(
        f'<div class="momento" style="--cor:{cor}"><div class="sinal"><div class="selo"><i>{icone}</i>{h(titulo)}</div>'
        f'<p>{h(leitura)} Referência: {pd.Timestamp(mes["mes"]).strftime("%m/%Y")}.</p>{do_ramo}'
        '<p class="gatilhos">Contam contra: Selic mais alta que há 12 meses, inflação acima de 4,5% em 12 meses e dólar mais de 10% acima de 12 meses atrás.</p></div>'
        + kpi("Selic", f"{numero(mes['selic_meta'], 2)}% a.a.", f"{seta(mes['selic_var_12m'])}{com_sinal(mes['selic_var_12m'], 2)} p.p. em 12 meses", "ruim" if mes["selic_var_12m"] > 0 else "bom")
        + kpi("Inflação em 12 meses", f"{numero(mes['ipca_12m'], 2)}%", ("acima de 4,5%" if mes["ipca_12m"] > 4.5 else "até 4,5%") + direcao, "ruim" if mes["ipca_12m"] > 4.5 else "bom")
        + kpi("Dólar", reais(mes["cambio_medio"], 2), f"{seta(mes['cambio_var_12m_pct'])}{com_sinal(mes['cambio_var_12m_pct'], 1)}% em 12 meses", "ruim" if mes["cambio_var_12m_pct"] > 10 else "bom")
        + "</div>",
        unsafe_allow_html=True,
    )


def mostrar_cidade(posicao, cidade, pesos):
    contribuicao = {c: cidade[f"nota_{c}"] * pesos.get(c, 0) for c in CRITERIOS}
    fortes = sorted(contribuicao, key=contribuicao.get, reverse=True)[:3]
    motivos = "".join(f'<div class="motivo"><span><b>{h(rotulo)}.</b> {h(texto)}</span></div>' for rotulo, texto in (frase(c, cidade) for c in fortes))
    barras = "".join(
        f'<div class="crit"><span>{h(rotulo)}<small>peso {numero(pesos.get(c, 0))}</small></span>'
        f'<div class="trilho"><i style="width:{cidade[f"nota_{c}"]:.0f}%"></i></div><span class="n">{numero(cidade[f"nota_{c}"])}</span></div>'
        for c, rotulo in CRITERIOS.items()
    )
    avisos = observacoes(cidade, pesos)
    bloco_avisos = ""
    if avisos:
        bloco_avisos = '<div class="obs"><h4>Observações</h4>' + "".join(f"<div><b>{h(t)}.</b> {h(x)}</div>" for t, x in avisos) + "</div>"

    with st.container(border=True, key=f"cidade_{posicao}"):
        st.markdown(
            f'<div class="cidade-topo"><div class="posicao">{posicao}</div>'
            f'<div class="cidade-nome"><div class="nome">{h(cidade["municipio"])}<span>{h(cidade["uf"])}</span></div>'
            f'<p>{h(cidade["regiao"])} · {cidade["posicao_brasil"]}ª no Brasil · {cidade["posicao_uf"]}ª no estado</p></div>'
            f'<div class="cidade-nota"><span class="valor">{numero(cidade["nota_final"], 1)}</span><span class="de">/100</span>'
            f'<div class="trilho"><i style="width:{cidade["nota_final"]:.0f}%"></i></div></div></div>'
            f'<div class="cidade-corpo"><div><h4>Por que foi recomendada</h4>{motivos}</div>'
            f'<div><h4>Nota por critério (0 a 100)</h4>{barras}</div></div>{bloco_avisos}',
            unsafe_allow_html=True,
        )
        with st.expander("Ver os números de cada critério e a evolução da renda"):
            for criterio in CRITERIOS:
                rotulo, texto = frase(criterio, cidade)
                st.markdown(f"- **{rotulo}.** {texto}")
            if pd.notna(cidade["renda_anterior"]):
                st.markdown(
                    f"**Evolução da renda (referência, fora da nota):** {reais(cidade['renda_anterior'])} por pessoa em "
                    f"{int(cidade['ano_renda_anterior'])} e {reais(cidade['valor_renda'])} em {int(cidade['ano_renda'])}, "
                    f"variação de {com_sinal(cidade['renda_variacao_nominal_pct'])}%. A inflação do período foi de "
                    f"{numero(cidade['inflacao_entre_censos_pct'], 1)}%, então a variação real foi de "
                    f"{com_sinal(cidade['renda_variacao_real_pct'])}%."
                )
            st.caption(f"PIB per capita de {int(cidade['ano_pib'])}: {reais(cidade['pib_per_capita'])}. Fica fora da nota, porque mede o que a cidade produz, e não o que o morador ganha.")


def grafico_linha(dados, coluna, titulo, sufixo, casas, legenda, chave):
    figura = go.Figure(go.Scatter(
        x=dados["mes"], y=dados[coluna], mode="lines", line=dict(color=AZUL, width=2),
        hovertemplate="%{x|%m/%Y}: %{y:,." + str(casas) + "f}" + sufixo + "<extra></extra>",
    ))
    figura.update_layout(
        title=dict(text=titulo, font=dict(size=15, color="#191919")), height=300, margin=dict(l=4, r=8, t=42, b=4),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", hovermode="x unified", showlegend=False, separators=",.",
        xaxis=dict(showgrid=False, linecolor=CINZA_GRADE, tickfont=dict(color=CINZA_TEXTO), tickformat="%m/%Y", nticks=4),
        yaxis=dict(gridcolor=CINZA_GRADE, zeroline=False, ticksuffix=sufixo, tickfont=dict(color=CINZA_TEXTO)),
    )
    with st.container(border=True, key=f"bloco_{chave}"):
        st.plotly_chart(figura, width="stretch", config={"displayModeBar": False})
        st.caption(legenda)


def escolher_recorte(ranking, verticais, criterios, municipios):
    """Ramo e recorte ficam acima das abas: valem para a tela inteira."""
    seletor_ramo, seletor_tipo, seletor_local = st.columns([2, 1, 2])
    nome = seletor_ramo.selectbox("Ramo de negócio", verticais["nome"])
    vertical = verticais[verticais["nome"] == nome].iloc[0]
    tipo = seletor_tipo.selectbox("Onde procurar", ["Brasil", "Região", "Estado"])
    do_ramo = ranking[ranking["vertical_id"] == vertical["vertical_id"]]
    local = "Brasil"
    if tipo == "Região":
        local = seletor_local.selectbox("Região", sorted(municipios["regiao"].unique()))
        do_ramo = do_ramo[do_ramo["regiao"] == local]
    elif tipo == "Estado":
        local = seletor_local.selectbox("Estado", sorted(municipios["uf"].unique()))
        do_ramo = do_ramo[do_ramo["uf"] == local]
    else:
        seletor_local.markdown(f'<div class="escopo"><b>{numero(len(do_ramo))} cidades avaliadas</b> no Brasil, com '
                               f'{numero(vertical["populacao_minima"])} habitantes ou mais.</div>', unsafe_allow_html=True)
    pesos = criterios[criterios["vertical_id"] == vertical["vertical_id"]].set_index("criterio")["peso_pct"].to_dict()
    # Cidades do recorte com o porte mínimo que ficaram fora por falta de dado em algum critério.
    do_recorte = municipios if tipo == "Brasil" else municipios[municipios["regiao" if tipo == "Região" else "uf"] == local]
    com_porte = do_recorte[do_recorte["populacao"] >= vertical["populacao_minima"]]
    sem_dado = com_porte[~com_porte["municipio_id"].isin(do_ramo["municipio_id"])]
    return vertical, pesos, do_ramo, tipo, local, sem_dado


# O que pode faltar a uma cidade para entrar no ranking, na ordem em que a tela explica.
DADOS_DO_RANKING = {
    "renda_domiciliar_per_capita": "renda",
    "crescimento_estrutural_aa": "crescimento de 2010 a 2022",
    "crescimento_recente_aa": "crescimento recente",
    "oscilacao_pib": "histórico do PIB",
}


def mostrar_sem_dado(sem_dado):
    """Lista pelo nome as cidades com o porte mínimo que ficaram fora, e o dado que faltou."""
    if sem_dado.empty:
        return
    linhas = []
    for _, cidade in sem_dado.sort_values("populacao", ascending=False).head(15).iterrows():
        faltas = [rotulo for coluna, rotulo in DADOS_DO_RANKING.items() if pd.isna(cidade[coluna])]
        linhas.append(f"{cidade['municipio']} ({cidade['uf']}): sem {', '.join(faltas) if faltas else 'contagem de estabelecimentos do ramo'}")
    titulo = "Uma cidade com o porte mínimo ficou" if len(sem_dado) == 1 else f"{numero(len(sem_dado))} cidades com o porte mínimo ficaram"
    resto = f" e mais {numero(len(sem_dado) - 15)}" if len(sem_dado) > 15 else ""
    st.warning(f"**Sem dado suficiente.** {titulo} fora da lista, porque falta dado em algum critério: {'; '.join(linhas)}{resto}. Nenhum valor é inventado.", icon="⚠️")


def aba_recomendacao(vertical, pesos, do_ramo, local, sem_dado):
    observacao = f' {h(vertical["observacao"])}' if pd.notna(vertical["observacao"]) and vertical["concorrencia_precisao"] != "aproximada" else ""
    st.markdown(
        f'<div class="nota-rodape"><b>{numero(len(do_ramo))} {"cidade" if len(do_ramo) == 1 else "cidades"}</b> com {numero(vertical["populacao_minima"])} habitantes ou mais em: {h(local)}. '
        "As notas são calculadas uma vez, sobre o Brasil inteiro, e o recorte só filtra a lista: a nota de uma cidade é a mesma em qualquer recorte. "
        f'A concorrência é medida pela atividade “{h(vertical["cnae_descricao"])}” (CNAE {h(vertical["cnae_codigo"])}).{observacao}</div>',
        unsafe_allow_html=True)
    if vertical["concorrencia_precisao"] == "aproximada":
        st.warning(vertical["observacao"], icon="⚠️")
    mostrar_sem_dado(sem_dado)
    if do_ramo.empty:
        if sem_dado.empty:
            st.info(f"Nenhuma cidade desse recorte atinge o porte mínimo de {numero(vertical['populacao_minima'])} habitantes.")
        else:
            st.info("Nenhuma cidade desse recorte pôde ser avaliada: as que têm o porte mínimo estão sem dado suficiente.")
        return
    if len(do_ramo) < 5:
        quantas = "Apenas uma cidade desse recorte entrou" if len(do_ramo) == 1 else f"Apenas {numero(len(do_ramo))} cidades desse recorte entraram"
        st.info(f"{quantas} na avaliação, com o porte mínimo de {numero(vertical['populacao_minima'])} habitantes e dado em todos os critérios.")
    for posicao, (_, cidade) in enumerate(do_ramo.sort_values("posicao_brasil").head(5).iterrows(), start=1):
        mostrar_cidade(posicao, cidade, pesos)


def aba_calculo(vertical, criterios, verticais):
    st.markdown(f"#### Como a nota de {vertical['nome'].lower()} é calculada")
    st.markdown(
        "Cada cidade recebe, em cada critério, uma nota de 0 a 100: a porcentagem das cidades avaliadas que ela supera. "
        "A nota final é a soma das notas multiplicadas pelos pesos. Os pesos mudam de um ramo para outro. "
        "As notas aparecem arredondadas na tela, mas a nota final é calculada com todas as casas. "
        "Por isso, quem refizer a conta com os números da tela pode chegar a um décimo de diferença."
    )
    do_ramo = criterios[criterios["vertical_id"] == vertical["vertical_id"]].set_index("criterio").reindex(list(CRITERIOS))
    with st.container(border=True, key="bloco_pesos"):
        st.dataframe(pd.DataFrame({
            "Critério": list(CRITERIOS.values()),
            "Peso (%)": do_ramo["peso_pct"].values,
            "O que conta a favor": ["Valor maior" if s == "maior_melhor" else "Valor menor" for s in do_ramo["sentido"]],
            "Por que esse peso": do_ramo["justificativa"].values,
        }), hide_index=True, width="stretch", column_config={"Peso (%)": st.column_config.NumberColumn(format="%d")})

    st.markdown("#### Os pesos dos seis ramos, lado a lado")
    comparativo = criterios.pivot(index="vertical_id", columns="criterio", values="peso_pct")[list(CRITERIOS)]
    comparativo = comparativo.rename(columns=CRITERIOS).join(verticais.set_index("vertical_id")["nome"]).set_index("nome").sort_index()
    comparativo.index.name = "Ramo"
    with st.container(border=True, key="bloco_comparativo"):
        st.dataframe(comparativo, width="stretch", column_config={c: st.column_config.NumberColumn(format="%d") for c in comparativo.columns})
    st.caption("Pesos em porcentagem. Cada linha soma 100.")

    st.markdown(
        "- **Fontes:** IBGE (população, Censo, PIB, cadastro de empresas) e Banco Central (Selic e dólar).\n"
        "- **Renda:** rendimento domiciliar por pessoa do Censo 2022. Só existe nos Censos.\n"
        "- **Estabilidade da economia:** quanto o PIB da cidade oscila de um ano para o outro, nos últimos 10 anos.\n"
        "- **Concorrência:** estabelecimentos da atividade por 100 mil habitantes, em 2024. A contagem não distingue loja pequena de rede grande.\n"
        "- **Ritmo de abertura:** variação líquida do número de estabelecimentos entre 2022 e 2024, por 100 mil habitantes. É um saldo: dez aberturas e oito fechamentos aparecem como duas.\n"
        "- **Momento econômico:** não entra na nota. Aparece como um sinal separado, no topo da tela."
    )


def aba_cidades(municipios, tipo, local):
    st.markdown(f"#### Consulta por cidade: {local}")
    st.caption("Mostra todos os municípios do recorte escolhido no topo da tela, inclusive os que ficam abaixo do porte mínimo do ramo. "
               "Os números desta aba não dependem do ramo.")
    do_recorte = municipios
    if tipo == "Região":
        do_recorte = municipios[municipios["regiao"] == local]
    elif tipo == "Estado":
        do_recorte = municipios[municipios["uf"] == local]
    filtro_busca, filtro_visao = st.columns([1, 2])
    busca = filtro_busca.text_input("Buscar cidade pelo nome", placeholder="Ex.: Chapecó")
    visao = filtro_visao.selectbox("O que você quer ver", [
        "Todas as cidades",
        "As 10 cidades mais populosas",
        "As que mais cresceram entre 2010 e 2022",
        "As que mais cresceram desde 2022",
        "As de maior PIB per capita",
        "Cidades médias (100 a 500 mil habitantes) com PIB per capita acima da média do estado",
    ])
    dados = do_recorte
    if busca.strip():
        dados = dados[dados["municipio"].str.contains(busca.strip(), case=False, regex=False)]
    if visao.startswith("Todas"):
        dados = dados.sort_values("populacao", ascending=False)
    elif visao.startswith("As 10"):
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

    if dados.empty:
        st.info("Nenhuma cidade encontrada com esses filtros.")
    else:
        # O ano vai no título da coluna quando é o mesmo em todas as linhas.
        def com_ano(titulo, coluna_ano, unidade=""):
            anos = dados[coluna_ano].dropna().unique()
            ano = f" {int(anos[0])}" if len(anos) == 1 else ""
            return f"{titulo}{ano}{unidade}"

        dados = dados.round({"pib_mil_reais": 0, "pib_per_capita": 0, "pib_per_capita_media_uf": 0, "renda_domiciliar_per_capita": 0,
                             "crescimento_estrutural_aa": 2, "crescimento_recente_aa": 2, "renda_variacao_real_pct": 1})
        with st.container(border=True, key="bloco_cidades"):
            st.caption(("Uma cidade" if len(dados) == 1 else f"{numero(len(dados))} cidades") + ". Clique no título de uma coluna para ordenar.")
            st.dataframe(dados[[
                "municipio", "uf", "regiao", "populacao", "pib_mil_reais", "pib_per_capita",
                "pib_per_capita_media_uf", "crescimento_estrutural_aa", "crescimento_recente_aa",
                "renda_domiciliar_per_capita", "renda_variacao_real_pct",
            ]], hide_index=True, width="stretch", column_config={
                "municipio": "Cidade", "uf": "UF", "regiao": "Região",
                "populacao": st.column_config.NumberColumn(com_ano("População", "ano_populacao"), format="localized"),
                "pib_mil_reais": st.column_config.NumberColumn(com_ano("PIB", "ano_pib", " (R$ mil)"), format="localized"),
                "pib_per_capita": st.column_config.NumberColumn("PIB per capita (R$)", format="localized"),
                "pib_per_capita_media_uf": st.column_config.NumberColumn("PIB per capita do estado (R$)", format="localized"),
                "crescimento_estrutural_aa": st.column_config.NumberColumn("Cresc. 2010-2022 (% a.a.)", format="localized"),
                "crescimento_recente_aa": st.column_config.NumberColumn("Cresc. desde 2022 (% a.a.)", format="localized"),
                "renda_domiciliar_per_capita": st.column_config.NumberColumn(com_ano("Renda por pessoa", "ano_renda", " (R$/mês)"), format="localized"),
                "renda_variacao_real_pct": st.column_config.NumberColumn("Renda real 2010-2022 (%)", format="localized"),
            })
        sem_pib = int(dados["pib_mil_reais"].isna().sum())
        notas = ["População estimada pelo IBGE e renda do Censo."]
        if dados["populacao_pib_interpolada"].fillna(False).any():
            notas.append("O IBGE não publicou estimativa de população para o ano do PIB, então o PIB per capita usa a média geométrica entre a população do ano anterior e a do ano seguinte.")
        if sem_pib:
            notas.append("Uma cidade dessa lista não tem PIB publicado pelo IBGE." if sem_pib == 1 else f"{numero(sem_pib)} cidades dessa lista não têm PIB publicado pelo IBGE.")
        st.caption(" ".join(notas))

    st.markdown("#### Panorama do Brasil: onde estão as cidades com PIB per capita acima da média do próprio estado")
    acima = municipios[municipios["pib_per_capita"] > municipios["pib_per_capita_media_uf"]]
    por_regiao = acima.groupby("regiao").size().sort_values()
    figura = go.Figure(go.Bar(
        x=por_regiao.values, y=por_regiao.index, orientation="h", marker=dict(color=AZUL, cornerradius=4),
        text=por_regiao.values, textposition="outside", hovertemplate="%{y}: %{x} cidades<extra></extra>",
    ))
    figura.update_layout(height=260, margin=dict(l=10, r=40, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", bargap=0.45,
                         xaxis=dict(visible=False), yaxis=dict(tickfont=dict(color="#191919")))
    with st.container(border=True, key="bloco_regioes"):
        st.plotly_chart(figura, width="stretch", config={"displayModeBar": False})
        st.caption("Número de cidades por região, no Brasil inteiro. Este gráfico não muda com o recorte nem com a busca.")


def aba_cenario(macro):
    st.markdown("#### Juros, inflação e dólar")
    periodo = st.radio("Período", ["5 anos", "10 anos", "Desde 2000"], horizontal=True)
    meses = {"5 anos": 60, "10 anos": 120}.get(periodo, len(macro))
    dados = macro.tail(meses)
    selic, ipca, dolar = st.columns(3)
    with selic:
        grafico_linha(dados, "selic_meta", "Selic (meta, % ao ano)", "%", 2, "Selic mais alta encarece o financiamento de uma nova unidade.", "selic")
    with ipca:
        grafico_linha(dados.dropna(subset=["ipca_12m"]), "ipca_12m", "Inflação em 12 meses (IPCA, %)", "%", 2,
                      "Acima de 4,5% em 12 meses, conta contra no sinal de momento.", "ipca")
    with dolar:
        grafico_linha(dados, "cambio_medio", "Dólar (média do mês, R$)", "", 2, "Dólar mais caro encarece equipamentos e produtos importados.", "dolar")
    st.caption("Datas no formato mês/ano. Os três gráficos usam o mesmo período.")


def main():
    st.set_page_config(page_title="Radar de Expansão", page_icon="📍", layout="wide")
    st.markdown(ESTILO, unsafe_allow_html=True)
    try:
        verticais, criterios, ranking, municipios, macro = carregar()
    except Exception as erro:
        st.title("Radar de Expansão")
        st.error(f"Não foi possível ler os dados. Tente de novo em alguns minutos. ({type(erro).__name__})")
        st.stop()

    if ranking.empty:
        st.title("Radar de Expansão")
        st.warning("O ranking ainda não foi calculado. Rode a transformação e recarregue a página.")
        st.stop()
    mostrar_topo(pd.Timestamp(ranking["atualizado_em"].max()).tz_convert("America/Sao_Paulo"))
    vertical, pesos, do_ramo, tipo, local, sem_dado = escolher_recorte(ranking, verticais, criterios, municipios)
    mostrar_momento(macro, vertical)
    recomendacao, calculo, cidades, cenario = st.tabs(["Recomendação", "Cálculo da nota", "Cidades", "Cenário"])
    with recomendacao:
        aba_recomendacao(vertical, pesos, do_ramo, local, sem_dado)
    with calculo:
        aba_calculo(vertical, criterios, verticais)
    with cidades:
        aba_cidades(municipios, tipo, local)
    with cenario:
        aba_cenario(macro)


main()
