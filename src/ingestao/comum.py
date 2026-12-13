"""Peças comuns da ingestão: configuração, chamada HTTP com retentativas e gravação na bronze.

A ingestão não transforma nada. Ela grava a resposta da API como veio, com a fonte,
o endpoint, os parâmetros e a data. A transformação é feita em SQL, na silver e na gold.
"""
import os
import time
from dataclasses import dataclass, field

import psycopg
import requests
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

load_dotenv()

IBGE_BASE_URL = os.environ.get("IBGE_BASE_URL", "https://servicodados.ibge.gov.br").rstrip("/")
BCB_BASE_URL = os.environ.get("BCB_BASE_URL", "https://api.bcb.gov.br").rstrip("/")
REQUEST_TIMEOUT_SECONDS = int(os.environ.get("REQUEST_TIMEOUT_SECONDS", "60"))
MAX_RETRIES = int(os.environ.get("MAX_RETRIES", "3"))

TABELAS_BRONZE = {"IBGE": "bronze.ibge_raw", "BCB": "bronze.bcb_raw"}


class ErroDeBusca(Exception):
    """A API não respondeu com sucesso depois de todas as tentativas."""


@dataclass
class Lote:
    """Um pedido a uma API, que vira uma linha na bronze."""

    fonte: str  # 'IBGE' ou 'BCB'
    conjunto: str  # o que o lote contém, ex.: 'pib'
    chave_lote: str  # identidade do lote: conjunto, localidades e períodos
    endpoint: str  # URL chamada, sem a query string
    parametros: dict = field(default_factory=dict)  # query string enviada


def conectar():
    """Abre a conexão com o Postgres a partir da DATABASE_URL do .env."""
    url = os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("DATABASE_URL não definida. Copie .env.example para .env e preencha.")
    return psycopg.connect(url, connect_timeout=30)


def buscar_json(url, parametros=None):
    """Chama a API e devolve o JSON. Tenta de novo, com espera crescente, em erro ou timeout."""
    ultimo_erro = None
    for tentativa in range(1, MAX_RETRIES + 1):
        try:
            resposta = requests.get(url, params=parametros, timeout=REQUEST_TIMEOUT_SECONDS)
            resposta.raise_for_status()
            return resposta.json()
        except (requests.RequestException, ValueError) as erro:
            ultimo_erro = erro
            if tentativa < MAX_RETRIES:
                time.sleep(5 * tentativa)
    raise ErroDeBusca(f"{url} {parametros or ''}: {ultimo_erro}")


def listar_chaves_gravadas(conexao):
    """Chaves dos lotes que já estão na bronze, para não chamar a API de novo."""
    chaves = set()
    with conexao.cursor() as cursor:
        for tabela in TABELAS_BRONZE.values():
            cursor.execute(f"select chave_lote from {tabela}")
            chaves.update(linha[0] for linha in cursor.fetchall())
    return chaves


def gravar_na_bronze(conexao, lote, resposta):
    """Grava a resposta exatamente como veio. Devolve False se o lote já existia.

    Resposta vazia ou fora do formato não é gravada: ela ocuparia a chave do lote, e o lote
    nunca mais seria buscado. A regra é a função bronze.resposta_valida, a mesma que o n8n usa.
    """
    tabela = TABELAS_BRONZE[lote.fonte]
    with conexao.cursor() as cursor:
        cursor.execute("select bronze.resposta_valida(%s, %s, %s, %s)",
                       (lote.conjunto, Jsonb(resposta), lote.endpoint, Jsonb(lote.parametros)))
        if not cursor.fetchone()[0]:
            conexao.rollback()
            raise ErroDeBusca(f"{lote.chave_lote[:80]}: resposta vazia, fora do formato ou sem parte do que foi pedido")
        cursor.execute(
            f"""insert into {tabela} (conjunto, chave_lote, endpoint, parametros, resposta)
                values (%s, %s, %s, %s, %s)
                on conflict (chave_lote) do nothing""",
            (lote.conjunto, lote.chave_lote, lote.endpoint, Jsonb(lote.parametros), Jsonb(resposta)),
        )
        gravou = cursor.rowcount == 1
    conexao.commit()
    return gravou


def registrar_execucao(conexao, workflow, status, mensagem):
    """Deixa o resultado da execução em ops.log_execucoes."""
    with conexao.cursor() as cursor:
        cursor.execute(
            "insert into ops.log_execucoes (workflow, status, mensagem) values (%s, %s, %s)",
            (workflow, status, mensagem),
        )
    conexao.commit()
