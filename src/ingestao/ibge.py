"""Lotes do IBGE: localidades e agregados.

Regra de lotes (spec.md, seção 3): uma chamada por UF, com todos os períodos juntos e uma
variável por vez. O filtro por região não é usado, porque duplica municípios.
"""
from datetime import date

from .comum import IBGE_BASE_URL, Lote, buscar_json

# conjunto: (agregado, variável). Todos por município, uma chamada por UF.
AGREGADOS_MUNICIPAIS = {
    "populacao_estimada": ("6579", "9324"),
    "populacao_censo": ("4714", "93"),
    "area_censo": ("4714", "6318"),
    "crescimento_censo": ("4709", "10605"),
    "pib": ("5938", "37"),
    "renda_censo": ("10295", "13431"),  # rendimento domiciliar per capita médio, em R$ por mês
}
# Conjuntos do Censo: só existe o período 2022.
CONJUNTOS_DO_CENSO = ("populacao_censo", "area_censo", "crescimento_censo", "renda_censo")
# Conjuntos que exigem classificação. Na renda, são os totais de sexo, cor ou raça e idade.
CLASSIFICACOES_MUNICIPAIS = {"renda_censo": "2[6794]|86[95251]|58[95253]"}
AGREGADO_UNIDADES_LOCAIS = ("9528", "706")  # CEMPRE
CLASSIFICACAO_CNAE = "12762"
AGREGADO_IPCA = ("7060", "63")
CLASSIFICACAO_IPCA = "315[7169]"  # índice geral


def listar_periodos(agregado):
    """Períodos que o IBGE tem para o agregado (ex.: ['2001', '2002', ...])."""
    return [periodo["id"] for periodo in buscar_json(f"{IBGE_BASE_URL}/api/v3/agregados/{agregado}/periodos")]


def montar_lotes_localidades():
    """Estados e municípios. A chave leva o mês, para permitir uma nova consulta por mês."""
    mes = date.today().strftime("%Y-%m")
    return [
        Lote("IBGE", f"localidades_{nome}", f"localidades_{nome}|{mes}", f"{IBGE_BASE_URL}/api/v1/localidades/{nome}")
        for nome in ("estados", "municipios")
    ]


def montar_lote_agregado(conjunto, agregado, variavel, periodos, localidades, classificacao=None):
    """Um lote de agregado. `periodos` é a lista de períodos pedidos na mesma chamada."""
    endpoint = f"{IBGE_BASE_URL}/api/v3/agregados/{agregado}/periodos/{'|'.join(periodos)}/variaveis/{variavel}"
    parametros = {"localidades": localidades}
    chave = f"{conjunto}|{localidades}|{'|'.join(periodos)}"
    if classificacao:
        parametros["classificacao"] = classificacao
        chave += f"|{classificacao}"
    return Lote("IBGE", conjunto, chave, endpoint, parametros)


def montar_lotes_municipais(ufs, ids_cnae):
    """Todos os lotes por município: 27 chamadas por conjunto."""
    lotes = []
    for conjunto, (agregado, variavel) in AGREGADOS_MUNICIPAIS.items():
        periodos = listar_periodos(agregado)
        if conjunto in CONJUNTOS_DO_CENSO:
            periodos = ["2022"]
        classificacao = CLASSIFICACOES_MUNICIPAIS.get(conjunto)
        for uf in ufs:
            lotes.append(montar_lote_agregado(conjunto, agregado, variavel, periodos, f"N6[N3[{uf}]]", classificacao))

    # CEMPRE: as classes de todas as verticais vão na mesma chamada por UF.
    agregado, variavel = AGREGADO_UNIDADES_LOCAIS
    periodos = listar_periodos(agregado)
    classificacao = f"{CLASSIFICACAO_CNAE}[{','.join(str(i) for i in sorted(ids_cnae))}]"
    for uf in ufs:
        lotes.append(montar_lote_agregado("unidades_locais", agregado, variavel, periodos, f"N6[N3[{uf}]]", classificacao))
    return lotes


def montar_lote_ipca():
    """IPCA mensal do Brasil, todos os meses disponíveis numa chamada."""
    agregado, variavel = AGREGADO_IPCA
    return montar_lote_agregado("ipca", agregado, variavel, listar_periodos(agregado), "N1[all]", CLASSIFICACAO_IPCA)
