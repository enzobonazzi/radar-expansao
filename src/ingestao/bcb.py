"""Lotes do Banco Central (SGS): séries diárias em janelas de no máximo 10 anos."""
from datetime import date

from .comum import BCB_BASE_URL, Lote

SERIES = {"selic": 432, "cambio": 10813}  # meta da Selic e dólar
ANO_INICIAL = 2000
ANOS_POR_JANELA = 10  # limite da API para séries diárias


def montar_janelas(hoje=None):
    """Janelas fechadas de 10 anos, e a última até hoje."""
    hoje = hoje or date.today()
    janelas = []
    for ano in range(ANO_INICIAL, hoje.year + 1, ANOS_POR_JANELA):
        fim = min(date(ano + ANOS_POR_JANELA - 1, 12, 31), hoje)
        janelas.append((date(ano, 1, 1), fim))
    return janelas


def montar_lote_serie(conjunto, inicio, fim):
    """Um lote de uma série entre duas datas."""
    endpoint = f"{BCB_BASE_URL}/dados/serie/bcdata.sgs.{SERIES[conjunto]}/dados"
    parametros = {"formato": "json", "dataInicial": inicio.strftime("%d/%m/%Y"), "dataFinal": fim.strftime("%d/%m/%Y")}
    return Lote("BCB", conjunto, f"{conjunto}|{inicio.isoformat()}|{fim.isoformat()}", endpoint, parametros)


def montar_lotes():
    return [montar_lote_serie(conjunto, inicio, fim) for conjunto in SERIES for inicio, fim in montar_janelas()]
