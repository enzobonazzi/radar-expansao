"""Roda a transformação: bronze -> silver -> gold.

Uso: uv run python -m src.transformacao.atualizar

A regra não está aqui. Ela é SQL dentro do banco (sql/06 e sql/07), nas funções
silver.atualizar() e gold.atualizar(), que o workflow semanal do n8n também chama.
"""
import json
import sys
import time

import psycopg

from src.ingestao.comum import conectar, registrar_execucao


def main():
    inicio = time.time()
    with conectar() as conexao:
        try:
            with conexao.cursor() as cursor:
                cursor.execute("select silver.atualizar()")
                silver = cursor.fetchone()[0]
                cursor.execute("select gold.atualizar()")
                gold = cursor.fetchone()[0]
            conexao.commit()
        except psycopg.Error as erro:
            conexao.rollback()
            registrar_execucao(conexao, "transformacao", "erro", str(erro)[:1500])
            print("Falha na transformação:", erro)
            return 1
        resumo = {"silver": silver, "gold": gold, "segundos": round(time.time() - inicio)}
        registrar_execucao(conexao, "transformacao", "sucesso", json.dumps(resumo, ensure_ascii=False))
        print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
