"""Carga inicial da bronze: todo o histórico do IBGE e do Banco Central.

Uso: uv run python -m src.ingestao.carga_inicial

Idempotente: o lote que já está na bronze é pulado sem chamar a API. Se um lote falhar,
os outros continuam, e basta rodar de novo para buscar só o que faltou.
A atualização semanal (períodos novos) é feita pelo n8n, com as mesmas chaves de lote.
"""
import sys
import time

from . import bcb, ibge
from .comum import ErroDeBusca, buscar_json, conectar, gravar_na_bronze, listar_chaves_gravadas, registrar_execucao


def listar_ufs():
    return sorted(uf["id"] for uf in buscar_json(f"{ibge.IBGE_BASE_URL}/api/v1/localidades/estados"))


def listar_ids_cnae(conexao):
    """As classes do CNAE vêm de silver.dim_vertical, e não do código."""
    with conexao.cursor() as cursor:
        cursor.execute("select cnae_id from silver.dim_vertical order by cnae_id")
        ids = [linha[0] for linha in cursor.fetchall()]
    if not ids:
        raise SystemExit("silver.dim_vertical está vazia. Aplique sql/05_verticais.sql antes da carga.")
    return ids


def montar_todos_os_lotes(conexao):
    lotes = ibge.montar_lotes_localidades()
    lotes += ibge.montar_lotes_municipais(listar_ufs(), listar_ids_cnae(conexao))
    lotes.append(ibge.montar_lote_ipca())
    lotes += bcb.montar_lotes()
    return lotes


def main():
    inicio = time.time()
    with conectar() as conexao:
        lotes = montar_todos_os_lotes(conexao)
        ja_gravadas = listar_chaves_gravadas(conexao)
        gravados, pulados, falhas = 0, 0, []

        for numero, lote in enumerate(lotes, start=1):
            if lote.chave_lote in ja_gravadas:
                pulados += 1
                continue
            try:
                resposta = buscar_json(lote.endpoint, lote.parametros)
                gravar_na_bronze(conexao, lote, resposta)
            except ErroDeBusca as erro:
                falhas.append(lote.chave_lote)
                print(f"[{numero}/{len(lotes)}] FALHA {lote.conjunto}: {erro}", flush=True)
                continue
            gravados += 1
            print(f"[{numero}/{len(lotes)}] {lote.conjunto} {lote.parametros.get('localidades', '')}", flush=True)

        resumo = f"{len(lotes)} lotes: {gravados} gravados, {pulados} já existiam, {len(falhas)} falharam, em {time.time() - inicio:.0f} s"
        if falhas:
            resumo += ". Falhas: " + "; ".join(falhas)[:1500]
        registrar_execucao(conexao, "carga_inicial", "erro" if falhas else "sucesso", resumo)
        print(resumo)
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
