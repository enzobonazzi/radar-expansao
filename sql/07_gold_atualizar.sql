-- Transformação silver -> gold, em SQL dentro do banco.
-- Quem chama: o Python (src/transformacao/atualizar.py) e o workflow semanal do n8n.
--     select gold.atualizar();
-- Idempotente: apaga e refaz as três tabelas calculadas, numa transação só.
-- gold.criterios_vertical não é tocada: ela é a entrada (os pesos), carregada por 05_verticais.sql.
-- Regras: spec.md, seção 5.2.

create or replace function gold.atualizar()
returns jsonb
language plpgsql
as $$
declare
    resumo jsonb;
    v_ufs integer;
    v_classes integer;
    v_ano_populacao smallint;      -- anos de referência: o mais recente que cobre todas as UFs
    v_ano_pib smallint;
    v_ano_renda smallint;
    v_ano_unidades smallint;
    v_ano_unidades_inicio smallint;
begin
    -- 0. Anos de referência ---------------------------------------------------
    -- Um ano só vale para o Brasil quando todas as UFs já têm dado nele. Se a atualização
    -- trouxer um ano novo para parte das UFs, a gold continua no ano anterior, que está
    -- completo, em vez de comparar cidades de anos diferentes ou tirar do ranking as UFs
    -- que ainda não chegaram.
    select count(*) into v_ufs from silver.dim_estado;
    select count(*) into v_classes from silver.dim_vertical;

    select max(ano) into v_ano_populacao from (
        select f.ano from silver.fato_populacao f join silver.dim_municipio m using (municipio_id)
         where f.origem = 'estimativa' and f.populacao is not null
         group by f.ano having count(distinct m.uf_id) = v_ufs) x;

    select max(ano) into v_ano_pib from (
        select f.ano from silver.fato_pib f join silver.dim_municipio m using (municipio_id)
         where f.pib_mil_reais is not null
         group by f.ano having count(distinct m.uf_id) = v_ufs) x;

    select max(ano) into v_ano_renda from (
        select f.ano from silver.fato_renda_censo f join silver.dim_municipio m using (municipio_id)
         where f.renda_domiciliar_per_capita is not null
         group by f.ano having count(distinct m.uf_id) = v_ufs) x;

    -- No CEMPRE o ano só vale com todas as UFs em todas as classes das verticais: sem isso,
    -- um ano novo poderia entrar com uma vertical inteira faltando.
    -- Com um ano só, o ritmo de abertura é zero para todas as cidades e não muda a ordem.
    select max(ano), min(ano) into v_ano_unidades, v_ano_unidades_inicio from (
        select f.ano from silver.fato_unidades_locais f
          join silver.dim_municipio m using (municipio_id)
          join silver.dim_vertical v using (cnae_id)
         where f.unidades is not null
         group by f.ano having count(distinct (m.uf_id, f.cnae_id)) = v_ufs * v_classes) x;

    -- 1. Indicadores por município (perguntas 1 a 5) -------------------------

    delete from gold.indicadores_municipio;

    with populacao_ano as (       -- uma população por município e ano: a estimativa, ou o Censo
        select municipio_id, ano,
               coalesce(max(populacao) filter (where origem = 'estimativa'),
                        max(populacao) filter (where origem = 'censo')) as populacao
          from silver.fato_populacao
         group by municipio_id, ano
    ), populacao_recente as (     -- estimativa do ano de referência
        select municipio_id, ano, populacao
          from silver.fato_populacao
         where origem = 'estimativa' and populacao is not null and ano = v_ano_populacao
    ), censo as (
        select municipio_id, populacao from silver.fato_populacao where origem = 'censo' and ano = 2022
    ), pib_recente as (           -- PIB do ano de referência
        select municipio_id, ano, pib_mil_reais
          from silver.fato_pib
         where pib_mil_reais is not null and ano = v_ano_pib
    ), pib_com_populacao as (
        -- População do ano do PIB. Se o IBGE não tem estimativa para o ano, usa a média
        -- geométrica entre o ano anterior e o seguinte, e marca como interpolada.
        select p.municipio_id, p.ano, p.pib_mil_reais,
               coalesce(no_ano.populacao, sqrt(antes.populacao::numeric * depois.populacao)) as populacao_pib,
               (no_ano.populacao is null and antes.populacao is not null and depois.populacao is not null) as interpolada
          from pib_recente p
          left join populacao_ano no_ano on no_ano.municipio_id = p.municipio_id and no_ano.ano = p.ano
          left join populacao_ano antes  on antes.municipio_id  = p.municipio_id and antes.ano  = p.ano - 1
          left join populacao_ano depois on depois.municipio_id = p.municipio_id and depois.ano = p.ano + 1
    ), renda as (                 -- rendimento domiciliar per capita do Censo de referência.
                                  -- Quem não tem esse ano fica sem renda: não vale o Censo anterior.
        select municipio_id, ano, renda_domiciliar_per_capita
          from silver.fato_renda_censo
         where renda_domiciliar_per_capita is not null and ano = v_ano_renda
    ), renda_anterior as (        -- a mesma medida no Censo anterior
        select distinct on (f.municipio_id) f.municipio_id, f.ano, f.renda_domiciliar_per_capita
          from silver.fato_renda_censo f
          join renda r on r.municipio_id = f.municipio_id and f.ano < r.ano
         where f.renda_domiciliar_per_capita > 0
         order by f.municipio_id, f.ano desc
    ), inflacao as (              -- IPCA acumulado entre julho dos dois Censos (mês de referência da renda)
        select p.ano_anterior, p.ano, (exp(sum(ln(1 + m.valor / 100))) - 1) * 100 as inflacao_pct
          from (select distinct ra.ano as ano_anterior, r.ano from renda r join renda_anterior ra using (municipio_id)) p
          join silver.fato_macro m on m.indicador = 'ipca' and m.valor is not null
                                  and m.data > make_date(p.ano_anterior, 7, 1) and m.data <= make_date(p.ano, 7, 1)
         group by p.ano_anterior, p.ano
        having count(*) = (p.ano - p.ano_anterior) * 12      -- sem todos os meses, fica nulo
    ), variacao_pib as (          -- variação do PIB nominal de um ano para o seguinte, em %
        select a.municipio_id, a.ano, (a.pib_mil_reais / nullif(b.pib_mil_reais, 0) - 1) * 100 as variacao_pct
          from silver.fato_pib a
          join silver.fato_pib b on b.municipio_id = a.municipio_id and b.ano = a.ano - 1
    ), oscilacao as (             -- desvio padrão das 10 últimas variações. Sem as 10, fica nulo
        select municipio_id, stddev_samp(variacao_pct) as oscilacao_pib
          from variacao_pib
         where ano > v_ano_pib - 10 and ano <= v_ano_pib
         group by municipio_id
        having count(variacao_pct) = 10
    ), media_uf as (
        select m.uf_id, sum(p.pib_mil_reais * 1000) / nullif(sum(p.populacao_pib), 0) as pib_per_capita_media_uf
          from pib_com_populacao p
          join silver.dim_municipio m using (municipio_id)
         where p.populacao_pib is not null
         group by m.uf_id
    )
    insert into gold.indicadores_municipio
        (municipio_id, municipio, uf, regiao, populacao, ano_populacao, pib_mil_reais, ano_pib,
         populacao_pib, populacao_pib_interpolada, pib_per_capita, pib_per_capita_media_uf,
         crescimento_estrutural_aa, crescimento_recente_aa,
         renda_domiciliar_per_capita, ano_renda, oscilacao_pib,
         renda_anterior, ano_renda_anterior, renda_variacao_nominal_pct,
         inflacao_entre_censos_pct, renda_variacao_real_pct)
    select m.municipio_id, m.nome, e.sigla, r.nome,
           pr.populacao, pr.ano,
           p.pib_mil_reais, p.ano,
           round(p.populacao_pib), p.interpolada,
           round(p.pib_mil_reais * 1000 / nullif(p.populacao_pib, 0), 2),
           round(mu.pib_per_capita_media_uf, 2),
           cc.taxa_aa_pct,
           case when pr.ano > 2022 and c.populacao > 0
                then round(((power(pr.populacao::numeric / c.populacao, 1.0 / (pr.ano - 2022)) - 1) * 100)::numeric, 4)
           end,
           rd.renda_domiciliar_per_capita, rd.ano, round(o.oscilacao_pib, 2),
           ra.renda_domiciliar_per_capita, ra.ano,
           round((rd.renda_domiciliar_per_capita / ra.renda_domiciliar_per_capita - 1) * 100, 1),
           round(inf.inflacao_pct, 1),
           round(((rd.renda_domiciliar_per_capita / ra.renda_domiciliar_per_capita) / (1 + inf.inflacao_pct / 100) - 1) * 100, 1)
      from silver.dim_municipio m
      join silver.dim_estado e using (uf_id)
      join silver.dim_regiao r using (regiao_id)
      left join populacao_recente pr using (municipio_id)
      left join censo c using (municipio_id)
      left join pib_com_populacao p using (municipio_id)
      left join media_uf mu using (uf_id)
      left join renda rd using (municipio_id)
      left join oscilacao o using (municipio_id)
      left join renda_anterior ra using (municipio_id)
      left join inflacao inf on inf.ano_anterior = ra.ano and inf.ano = rd.ano
      left join silver.fato_crescimento_censo cc on cc.municipio_id = m.municipio_id and cc.ano_final = 2022;

    -- 2. Contexto macro (perguntas 6, 7, 8 e 10) -----------------------------

    delete from gold.contexto_macro;

    with meses as (
        select generate_series(date_trunc('month', min(data)), date_trunc('month', max(data)), interval '1 month')::date as mes
          from silver.fato_macro
    ), selic as (                 -- último valor do mês
        select distinct on (date_trunc('month', data)) date_trunc('month', data)::date as mes, valor
          from silver.fato_macro
         where indicador = 'selic' and valor is not null
         order by date_trunc('month', data), data desc
    ), cambio as (                -- média do mês
        select date_trunc('month', data)::date as mes, avg(valor) as valor
          from silver.fato_macro
         where indicador = 'cambio' and valor is not null
         group by 1
    ), ipca as (
        select data as mes, valor from silver.fato_macro where indicador = 'ipca'
    ), base as (
        select m.mes, s.valor as selic, c.valor as cambio, i.valor as ipca
          from meses m
          left join selic s using (mes)
          left join cambio c using (mes)
          left join ipca i using (mes)
    ), calculado as (
        select mes, selic, cambio, ipca,
               selic - lag(selic, 12) over (order by mes) as selic_var_12m,
               (cambio / nullif(lag(cambio, 12) over (order by mes), 0) - 1) * 100 as cambio_var_12m_pct,
               case when count(ipca) over ultimos_12 = 12
                    then (exp(sum(ln(1 + ipca / 100)) over ultimos_12) - 1) * 100
               end as ipca_12m
          from base
        window ultimos_12 as (order by mes rows between 11 preceding and current row)
    )
    insert into gold.contexto_macro
        (mes, selic_meta, selic_var_12m, cambio_medio, cambio_var_12m_pct, ipca_mensal, ipca_12m, sinal_momento)
    select mes, selic, round(selic_var_12m, 2), round(cambio, 4), round(cambio_var_12m_pct, 2), ipca, round(ipca_12m, 2),
           -- Sinal de momento: quantas das três condições valem no mês.
           case when selic_var_12m is null or cambio_var_12m_pct is null or ipca_12m is null then null
                else case (selic_var_12m > 0)::integer + (ipca_12m > 4.5)::integer + (cambio_var_12m_pct > 10)::integer
                         when 0 then 'favoravel'
                         when 1 then 'atencao'
                         else 'cautela'
                     end
           end
      from calculado
     where selic is not null or cambio is not null or ipca is not null;

    -- 3. Ranking por vertical (pergunta 9) ----------------------------------

    delete from gold.ranking_expansao;

    with pesos as (
        select vertical_id,
               max(peso_pct) filter (where criterio = 'populacao')              as peso_populacao,
               max(peso_pct) filter (where criterio = 'renda')                  as peso_renda,
               max(peso_pct) filter (where criterio = 'crescimento_estrutural') as peso_estrutural,
               max(peso_pct) filter (where criterio = 'crescimento_recente')    as peso_recente,
               max(peso_pct) filter (where criterio = 'estabilidade_economica') as peso_estabilidade,
               max(peso_pct) filter (where criterio = 'concorrencia')           as peso_concorrencia,
               max(peso_pct) filter (where criterio = 'ritmo_abertura')         as peso_ritmo
          from gold.criterios_vertical
         group by vertical_id
    ), anos_cempre as (           -- primeiro e último ano do CEMPRE com todas as UFs
        select v_ano_unidades_inicio as ano_inicio, v_ano_unidades as ano_atual
    ), unidades as (              -- unidades da classe nos dois anos
        select u.cnae_id, u.municipio_id, a.ano_inicio, a.ano_atual,
               max(u.unidades) filter (where u.ano = a.ano_atual)  as unidades_atual,
               max(u.unidades) filter (where u.ano = a.ano_inicio) as unidades_inicio
          from silver.fato_unidades_locais u
         cross join anos_cempre a
         where u.ano in (a.ano_inicio, a.ano_atual)
         group by u.cnae_id, u.municipio_id, a.ano_inicio, a.ano_atual
    ), elegiveis as (             -- porte mínimo da vertical e valor em todos os critérios
        select v.vertical_id, i.municipio_id, i.uf, i.populacao,
               i.renda_domiciliar_per_capita as renda,
               i.crescimento_estrutural_aa, i.crescimento_recente_aa, i.oscilacao_pib,
               u.unidades_atual, u.unidades_inicio, u.ano_atual, u.ano_inicio,
               u.unidades_atual * 100000.0 / i.populacao as concorrencia,
               -- Pela população, e não em %, para não dividir por zero onde não havia unidade.
               (u.unidades_atual - u.unidades_inicio) * 100000.0 / i.populacao as ritmo_abertura
          from silver.dim_vertical v
          join gold.indicadores_municipio i on i.populacao >= v.populacao_minima
          join unidades u on u.cnae_id = v.cnae_id and u.municipio_id = i.municipio_id
         where i.renda_domiciliar_per_capita is not null
           and i.crescimento_estrutural_aa is not null
           and i.crescimento_recente_aa is not null
           and i.oscilacao_pib is not null
           and u.unidades_atual is not null
           and u.unidades_inicio is not null
    ), notas as (                 -- posição percentual entre os elegíveis, de 0 a 100
        select e.*,
               percent_rank() over (partition by vertical_id order by populacao) * 100                 as nota_populacao,
               percent_rank() over (partition by vertical_id order by renda) * 100                     as nota_renda,
               percent_rank() over (partition by vertical_id order by crescimento_estrutural_aa) * 100 as nota_estrutural,
               percent_rank() over (partition by vertical_id order by crescimento_recente_aa) * 100    as nota_recente,
               percent_rank() over (partition by vertical_id order by oscilacao_pib desc) * 100        as nota_estabilidade,
               percent_rank() over (partition by vertical_id order by concorrencia desc) * 100         as nota_concorrencia,
               percent_rank() over (partition by vertical_id order by ritmo_abertura desc) * 100       as nota_ritmo
          from elegiveis e
    ), final as (
        select n.*,
               (n.nota_populacao * p.peso_populacao + n.nota_renda * p.peso_renda + n.nota_estrutural * p.peso_estrutural
                + n.nota_recente * p.peso_recente + n.nota_estabilidade * p.peso_estabilidade
                + n.nota_concorrencia * p.peso_concorrencia + n.nota_ritmo * p.peso_ritmo) / 100 as nota_final
          from notas n
          join pesos p using (vertical_id)
    )
    insert into gold.ranking_expansao
        (vertical_id, municipio_id,
         valor_populacao, nota_populacao, valor_renda, nota_renda,
         valor_crescimento_estrutural, nota_crescimento_estrutural,
         valor_crescimento_recente, nota_crescimento_recente,
         valor_estabilidade_economica, nota_estabilidade_economica,
         valor_concorrencia, nota_concorrencia,
         valor_ritmo_abertura, nota_ritmo_abertura,
         unidades_atual, unidades_inicio, ano_unidades_atual, ano_unidades_inicio,
         nota_final, posicao_brasil, posicao_uf)
    select vertical_id, municipio_id,
           populacao, round(nota_populacao::numeric, 1), round(renda, 2), round(nota_renda::numeric, 1),
           crescimento_estrutural_aa, round(nota_estrutural::numeric, 1),
           crescimento_recente_aa, round(nota_recente::numeric, 1),
           oscilacao_pib, round(nota_estabilidade::numeric, 1),
           round(concorrencia, 1), round(nota_concorrencia::numeric, 1),
           round(ritmo_abertura, 1), round(nota_ritmo::numeric, 1),
           unidades_atual, unidades_inicio, ano_atual, ano_inicio,
           round(nota_final::numeric, 1),
           row_number() over (partition by vertical_id order by nota_final desc, populacao desc),
           row_number() over (partition by vertical_id, uf order by nota_final desc, populacao desc)
      from final;

    select jsonb_build_object(
        'anos_referencia', jsonb_build_object('populacao', v_ano_populacao, 'pib', v_ano_pib, 'renda', v_ano_renda,
                                              'unidades', v_ano_unidades, 'unidades_inicio', v_ano_unidades_inicio),
        'indicadores_municipio', (select count(*) from gold.indicadores_municipio),
        'contexto_macro', (select count(*) from gold.contexto_macro),
        'ranking_expansao', (select count(*) from gold.ranking_expansao),
        'ranking_por_vertical', (select jsonb_object_agg(vertical_id, n) from (select vertical_id, count(*) n from gold.ranking_expansao group by 1) x)
    ) into resumo;
    return resumo;
end;
$$;
