-- Transformação bronze -> silver, em SQL dentro do banco.
-- Quem chama: o Python (src/transformacao/atualizar.py) e o workflow semanal do n8n.
--     select silver.atualizar();
-- Idempotente: lê a bronze inteira e grava com "on conflict do update". Quando um período
-- aparece em mais de um lote, vale o lote ingerido por último.
-- A linha que não mudou não é regravada (o "where ... is distinct from"): sem isso, cada
-- execução criava uma versão nova de todas as linhas e o banco crescia à toa.
-- Regras: spec.md, seção 5.1.

-- Texto da API para número. '-', '...', 'X' e vazio viram nulo.
create or replace function silver.para_numero(valor text)
returns numeric
language sql
immutable
as $$
    select case when valor ~ '^-?[0-9]+(\.[0-9]+)?$' then valor::numeric end
$$;

-- Achata o JSON aninhado dos agregados do IBGE: uma linha por localidade + período + valor.
-- categoria_id é a categoria da classificação pedida (a classe do CNAE, no CEMPRE).
-- É plpgsql de propósito: assim o Postgres não funde esta consulta com a de quem chama.
-- Fundida, cada linha carregava o JSON inteiro da resposta até a ordenação, e a carga do
-- CEMPRE estourava o espaço temporário do banco.
create or replace function silver.achatar_ibge(p_conjunto text)
returns table (
    bronze_id      bigint,
    ingerido_em    timestamptz,
    categoria_id   text,
    localidade_id  text,
    periodo        text,
    valor          text
)
language plpgsql
stable
as $$
begin
    return query
    select b.id,
           b.ingerido_em,
           c.categoria_id,
           s.item -> 'localidade' ->> 'id',
           p.key,
           p.value
      from bronze.ibge_raw b
     cross join lateral jsonb_array_elements(b.resposta) v(item)
     cross join lateral jsonb_array_elements(v.item -> 'resultados') r(item)
     cross join lateral (
            select (select k from jsonb_object_keys(coalesce(r.item -> 'classificacoes' -> 0 -> 'categoria', '{}'::jsonb)) k limit 1) as categoria_id,
                   r.item -> 'series' as series
           ) c
     cross join lateral jsonb_array_elements(c.series) s(item)
     cross join lateral jsonb_each_text(s.item -> 'serie') p
     where b.conjunto = p_conjunto;
end;
$$;

create or replace function silver.atualizar()
returns jsonb
language plpgsql
as $$
declare
    resumo jsonb;
begin
    -- Dimensões ------------------------------------------------------------

    with lote as (
        select resposta from bronze.ibge_raw
         where conjunto = 'localidades_estados' order by ingerido_em desc, id desc limit 1
    ), estado as (
        select jsonb_array_elements(resposta) as j from lote
    )
    insert into silver.dim_regiao as t (regiao_id, nome, sigla)
    select distinct (j -> 'regiao' ->> 'id')::smallint, j -> 'regiao' ->> 'nome', j -> 'regiao' ->> 'sigla'
      from estado
    on conflict (regiao_id) do update set nome = excluded.nome, sigla = excluded.sigla
     where (t.nome, t.sigla) is distinct from (excluded.nome, excluded.sigla);

    with lote as (
        select resposta from bronze.ibge_raw
         where conjunto = 'localidades_estados' order by ingerido_em desc, id desc limit 1
    ), estado as (
        select jsonb_array_elements(resposta) as j from lote
    )
    insert into silver.dim_estado as t (uf_id, sigla, nome, regiao_id)
    select (j ->> 'id')::smallint, j ->> 'sigla', j ->> 'nome', (j -> 'regiao' ->> 'id')::smallint
      from estado
    on conflict (uf_id) do update set sigla = excluded.sigla, nome = excluded.nome, regiao_id = excluded.regiao_id
     where (t.sigla, t.nome, t.regiao_id) is distinct from (excluded.sigla, excluded.nome, excluded.regiao_id);

    -- A UF vem pela microrregião. Um município vem com ela nula: usa-se a região imediata.
    with lote as (
        select resposta from bronze.ibge_raw
         where conjunto = 'localidades_municipios' order by ingerido_em desc, id desc limit 1
    ), municipio as (
        select jsonb_array_elements(resposta) as j from lote
    ), area as (
        select distinct on (localidade_id) localidade_id::integer as municipio_id, silver.para_numero(valor) as area_km2
          from silver.achatar_ibge('area_censo')
         order by localidade_id, ingerido_em desc, bronze_id desc
    )
    insert into silver.dim_municipio as t (municipio_id, nome, uf_id, area_km2)
    select (m.j ->> 'id')::integer,
           m.j ->> 'nome',
           coalesce(m.j #>> '{microrregiao,mesorregiao,UF,id}', m.j #>> '{regiao-imediata,regiao-intermediaria,UF,id}')::smallint,
           a.area_km2
      from municipio m
      left join area a on a.municipio_id = (m.j ->> 'id')::integer
    on conflict (municipio_id) do update set nome = excluded.nome, uf_id = excluded.uf_id, area_km2 = excluded.area_km2
     where (t.nome, t.uf_id, t.area_km2) is distinct from (excluded.nome, excluded.uf_id, excluded.area_km2);

    -- Fatos municipais -----------------------------------------------------

    insert into silver.fato_populacao as t (municipio_id, ano, origem, populacao, bronze_id)
    select distinct on (x.municipio_id, x.ano, x.origem) x.municipio_id, x.ano, x.origem, x.populacao, x.bronze_id
      from (
            select localidade_id::integer as municipio_id, periodo::smallint as ano, 'estimativa' as origem,
                   silver.para_numero(valor)::integer as populacao, bronze_id, ingerido_em
              from silver.achatar_ibge('populacao_estimada') where periodo ~ '^[0-9]{4}$'
            union all
            select localidade_id::integer, periodo::smallint, 'censo',
                   silver.para_numero(valor)::integer, bronze_id, ingerido_em
              from silver.achatar_ibge('populacao_censo') where periodo ~ '^[0-9]{4}$'
           ) x
      join silver.dim_municipio d using (municipio_id)
     order by x.municipio_id, x.ano, x.origem, x.ingerido_em desc, x.bronze_id desc
    on conflict (municipio_id, ano, origem) do update set populacao = excluded.populacao, bronze_id = excluded.bronze_id
     where (t.populacao, t.bronze_id) is distinct from (excluded.populacao, excluded.bronze_id);

    insert into silver.fato_pib as t (municipio_id, ano, pib_mil_reais, bronze_id)
    select distinct on (x.municipio_id, x.ano) x.municipio_id, x.ano, x.pib_mil_reais, x.bronze_id
      from (
            select localidade_id::integer as municipio_id, periodo::smallint as ano,
                   silver.para_numero(valor) as pib_mil_reais, bronze_id, ingerido_em
              from silver.achatar_ibge('pib') where periodo ~ '^[0-9]{4}$'
           ) x
      join silver.dim_municipio d using (municipio_id)
     order by x.municipio_id, x.ano, x.ingerido_em desc, x.bronze_id desc
    on conflict (municipio_id, ano) do update set pib_mil_reais = excluded.pib_mil_reais, bronze_id = excluded.bronze_id
     where (t.pib_mil_reais, t.bronze_id) is distinct from (excluded.pib_mil_reais, excluded.bronze_id);

    insert into silver.fato_crescimento_censo as t (municipio_id, ano_final, taxa_aa_pct, bronze_id)
    select distinct on (x.municipio_id, x.ano_final) x.municipio_id, x.ano_final, x.taxa_aa_pct, x.bronze_id
      from (
            select localidade_id::integer as municipio_id, periodo::smallint as ano_final,
                   silver.para_numero(valor) as taxa_aa_pct, bronze_id, ingerido_em
              from silver.achatar_ibge('crescimento_censo') where periodo ~ '^[0-9]{4}$'
           ) x
      join silver.dim_municipio d using (municipio_id)
     order by x.municipio_id, x.ano_final, x.ingerido_em desc, x.bronze_id desc
    on conflict (municipio_id, ano_final) do update set taxa_aa_pct = excluded.taxa_aa_pct, bronze_id = excluded.bronze_id
     where (t.taxa_aa_pct, t.bronze_id) is distinct from (excluded.taxa_aa_pct, excluded.bronze_id);

    insert into silver.fato_renda_censo as t (municipio_id, ano, renda_domiciliar_per_capita, bronze_id)
    select distinct on (x.municipio_id, x.ano) x.municipio_id, x.ano, x.renda, x.bronze_id
      from (
            select localidade_id::integer as municipio_id, periodo::smallint as ano,
                   silver.para_numero(valor) as renda, bronze_id, ingerido_em
              from silver.achatar_ibge('renda_censo') where periodo ~ '^[0-9]{4}$'
            union all
            select localidade_id::integer, periodo::smallint, silver.para_numero(valor), bronze_id, ingerido_em
              from silver.achatar_ibge('renda_censo_2010') where periodo ~ '^[0-9]{4}$'
           ) x
      join silver.dim_municipio d using (municipio_id)
     order by x.municipio_id, x.ano, x.ingerido_em desc, x.bronze_id desc
    on conflict (municipio_id, ano) do update
       set renda_domiciliar_per_capita = excluded.renda_domiciliar_per_capita, bronze_id = excluded.bronze_id
     where (t.renda_domiciliar_per_capita, t.bronze_id) is distinct from (excluded.renda_domiciliar_per_capita, excluded.bronze_id);

    -- CEMPRE: '-' é zero pela convenção do IBGE. Só as classes das verticais atendidas.
    insert into silver.fato_unidades_locais as t (municipio_id, ano, cnae_id, serie, unidades, bronze_id)
    select distinct on (x.municipio_id, x.ano, x.cnae_id) x.municipio_id, x.ano, x.cnae_id, '9528', x.unidades, x.bronze_id
      from (
            select localidade_id::integer as municipio_id, periodo::smallint as ano, categoria_id::integer as cnae_id,
                   case when valor = '-' then 0 else silver.para_numero(valor)::integer end as unidades,
                   bronze_id, ingerido_em
              from silver.achatar_ibge('unidades_locais') where periodo ~ '^[0-9]{4}$' and categoria_id ~ '^[0-9]+$'
           ) x
      join silver.dim_municipio d using (municipio_id)
      join silver.dim_vertical v using (cnae_id)
     order by x.municipio_id, x.ano, x.cnae_id, x.ingerido_em desc, x.bronze_id desc
    on conflict (municipio_id, ano, cnae_id) do update set unidades = excluded.unidades, serie = excluded.serie, bronze_id = excluded.bronze_id
     where (t.unidades, t.serie, t.bronze_id) is distinct from (excluded.unidades, excluded.serie, excluded.bronze_id);

    -- Fatos macro ----------------------------------------------------------

    -- A meta da Selic vem com datas futuras (até a próxima reunião do Copom).
    -- Fica só o que tem data até o dia em que o lote foi ingerido.
    insert into silver.fato_macro as t (indicador, data, valor, bronze_id)
    select distinct on (x.indicador, x.data) x.indicador, x.data, x.valor, x.bronze_id
      from (
            select b.conjunto as indicador, to_date(e.item ->> 'data', 'DD/MM/YYYY') as data,
                   silver.para_numero(e.item ->> 'valor') as valor, b.id as bronze_id, b.ingerido_em
              from bronze.bcb_raw b
             cross join lateral jsonb_array_elements(b.resposta) e(item)
             where b.conjunto in ('selic', 'cambio')
           ) x
     where x.data <= (x.ingerido_em at time zone 'America/Sao_Paulo')::date
     order by x.indicador, x.data, x.ingerido_em desc, x.bronze_id desc
    on conflict (indicador, data) do update set valor = excluded.valor, bronze_id = excluded.bronze_id
     where (t.valor, t.bronze_id) is distinct from (excluded.valor, excluded.bronze_id);

    -- IPCA mensal: o período vem como AAAAMM e vira o 1º dia do mês.
    insert into silver.fato_macro as t (indicador, data, valor, bronze_id)
    select distinct on (x.data) 'ipca', x.data, x.valor, x.bronze_id
      from (
            select to_date(periodo || '01', 'YYYYMMDD') as data, silver.para_numero(valor) as valor, bronze_id, ingerido_em
              from silver.achatar_ibge('ipca') where periodo ~ '^[0-9]{6}$'
           ) x
     order by x.data, x.ingerido_em desc, x.bronze_id desc
    on conflict (indicador, data) do update set valor = excluded.valor, bronze_id = excluded.bronze_id
     where (t.valor, t.bronze_id) is distinct from (excluded.valor, excluded.bronze_id);

    insert into silver.dim_calendario (data, ano, mes, trimestre)
    select d::date, extract(year from d)::smallint, extract(month from d)::smallint, extract(quarter from d)::smallint
      from generate_series((select min(data) from silver.fato_macro), (select max(data) from silver.fato_macro), interval '1 day') d
    on conflict (data) do nothing;

    select jsonb_build_object(
        'dim_regiao', (select count(*) from silver.dim_regiao),
        'dim_estado', (select count(*) from silver.dim_estado),
        'dim_municipio', (select count(*) from silver.dim_municipio),
        'dim_calendario', (select count(*) from silver.dim_calendario),
        'fato_populacao', (select count(*) from silver.fato_populacao),
        'fato_pib', (select count(*) from silver.fato_pib),
        'fato_crescimento_censo', (select count(*) from silver.fato_crescimento_censo),
        'fato_renda_censo', (select count(*) from silver.fato_renda_censo),
        'fato_unidades_locais', (select count(*) from silver.fato_unidades_locais),
        'fato_macro', (select count(*) from silver.fato_macro)
    ) into resumo;
    return resumo;
end;
$$;
