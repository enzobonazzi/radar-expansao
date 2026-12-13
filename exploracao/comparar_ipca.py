"""Compara o IPCA mensal das duas tabelas do IBGE que estão na bronze.

Uso: uv run python -m exploracao.comparar_ipca

O desafio cita a tabela 7060 (variável 63). O pipeline usa a 1737 (variável 63), que tem a
mesma série com histórico maior. Este script lê os dois lotes da bronze e mostra, nos meses
em comum, se algum valor difere. Só lê: não grava nada.
"""
from src.ingestao.comum import conectar

SQL = """
with valores as (
    select case when b.endpoint like '%/agregados/7060/%' then '7060' else '1737' end as tabela,
           a.periodo, a.valor
      from silver.achatar_ibge('ipca') a
      join bronze.ibge_raw b on b.id = a.bronze_id
), lado_a_lado as (
    select periodo,
           max(valor) filter (where tabela = '7060') as v7060,
           max(valor) filter (where tabela = '1737') as v1737
      from valores group by periodo
)
select count(*) filter (where v7060 is not null) as meses_7060,
       count(*) filter (where v1737 is not null) as meses_1737,
       count(*) filter (where v7060 is not null and v1737 is not null) as meses_em_comum,
       min(periodo) filter (where v7060 is not null and v1737 is not null) as primeiro,
       max(periodo) filter (where v7060 is not null and v1737 is not null) as ultimo,
       count(*) filter (where v7060 is distinct from v1737 and v7060 is not null and v1737 is not null) as diferentes
  from lado_a_lado
"""


def main():
    with conectar() as conexao, conexao.cursor() as cursor:
        cursor.execute(SQL)
        meses_7060, meses_1737, comuns, primeiro, ultimo, diferentes = cursor.fetchone()
    print(f"Tabela 7060: {meses_7060} meses. Tabela 1737: {meses_1737} meses.")
    print(f"Meses em comum: {comuns}, de {primeiro} a {ultimo}. Valores diferentes: {diferentes}.")


if __name__ == "__main__":
    main()
