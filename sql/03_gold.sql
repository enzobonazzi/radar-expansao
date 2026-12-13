-- Gold: tabelas que respondem às perguntas do prd.md.
-- O número entre parênteses é a pergunta do PRD que a tabela responde.
-- Idempotente: pode rodar mais de uma vez.

-- Perguntas 1 a 5: uma linha por município, igual para todas as verticais.
create table if not exists gold.indicadores_municipio (
    municipio_id               integer primary key,
    municipio                  text     not null,
    uf                         char(2)  not null,
    regiao                     text     not null,
    populacao                  integer,            -- estimativa mais recente
    ano_populacao              smallint,
    pib_mil_reais              numeric,
    ano_pib                    smallint,
    populacao_pib              numeric,            -- população usada no PIB per capita
    populacao_pib_interpolada  boolean,            -- true quando o ano do PIB não tem estimativa
    pib_per_capita             numeric,
    pib_per_capita_media_uf    numeric,            -- PIB da UF / população da UF, mesmo ano
    crescimento_estrutural_aa  numeric,            -- Censo 2010 a 2022, % ao ano (contagem)
    crescimento_recente_aa     numeric,            -- Censo 2022 a estimativa mais recente, % ao ano
    renda_domiciliar_per_capita numeric,           -- Censo, R$ por mês: a renda de quem mora na cidade
    ano_renda                  smallint,
    renda_anterior             numeric,            -- a mesma medida no Censo anterior, em valores da época
    ano_renda_anterior         smallint,
    renda_variacao_nominal_pct numeric,            -- variação entre os dois Censos, sem descontar a inflação
    inflacao_entre_censos_pct  numeric,            -- IPCA acumulado entre julho dos dois anos
    renda_variacao_real_pct    numeric,            -- variação descontada a inflação
    oscilacao_pib              numeric,            -- desvio padrão das 10 últimas variações anuais do PIB, em pontos percentuais
    atualizado_em              timestamptz not null default now()
);

-- Perguntas 6, 7, 8 e 10: evolução mensal e sinal de momento.
create table if not exists gold.contexto_macro (
    mes             date primary key,              -- 1º dia do mês
    selic_meta      numeric,                       -- último valor do mês
    selic_var_12m   numeric,                       -- diferença para 12 meses antes, em pontos percentuais
    cambio_medio    numeric,                       -- média do mês
    cambio_var_12m_pct numeric,                    -- variação em 12 meses, em %
    ipca_mensal     numeric,
    ipca_12m        numeric,                       -- acumulado dos últimos 12 meses
    sinal_momento   text check (sinal_momento in ('favoravel', 'atencao', 'cautela')),
    atualizado_em   timestamptz not null default now()
);

-- Pergunta 9 (a explicação): critérios e pesos de cada vertical. Única fonte dos pesos:
-- a transformação e a tela leem daqui. As linhas são carregadas por sql/05_verticais.sql.
create table if not exists gold.criterios_vertical (
    vertical_id    text    not null references silver.dim_vertical (vertical_id),
    criterio       text    not null check (criterio in
                       ('populacao', 'renda', 'crescimento_estrutural', 'crescimento_recente',
                        'estabilidade_economica', 'concorrencia', 'ritmo_abertura')),
    peso_pct       numeric not null check (peso_pct >= 0 and peso_pct <= 100),
    sentido        text    not null check (sentido in ('maior_melhor', 'menor_melhor')),
    justificativa  text    not null,
    primary key (vertical_id, criterio)
);

-- Pergunta 9: ranking por vertical. Só os municípios elegíveis de cada vertical.
-- valor_* é o indicador usado e nota_* é a posição percentual entre os elegíveis (0 a 100).
create table if not exists gold.ranking_expansao (
    vertical_id                    text    not null references silver.dim_vertical (vertical_id),
    municipio_id                   integer not null references silver.dim_municipio (municipio_id),
    valor_populacao                numeric,
    nota_populacao                 numeric,
    valor_renda                    numeric,        -- rendimento domiciliar per capita do Censo, R$ por mês
    nota_renda                     numeric,
    valor_crescimento_estrutural   numeric,        -- % ao ano
    nota_crescimento_estrutural    numeric,
    valor_crescimento_recente      numeric,        -- % ao ano
    nota_crescimento_recente       numeric,
    valor_concorrencia             numeric,        -- unidades por 100 mil habitantes
    nota_concorrencia              numeric,        -- escala invertida: menos unidades, nota maior
    valor_estabilidade_economica   numeric,        -- oscilação do PIB em 10 anos, em pontos percentuais
    nota_estabilidade_economica    numeric,        -- escala invertida: menos oscilação, nota maior
    valor_ritmo_abertura           numeric,        -- unidades abertas (ou fechadas) por 100 mil habitantes no período do CEMPRE
    nota_ritmo_abertura            numeric,        -- escala invertida: menos abertura, nota maior
    unidades_atual                 integer,        -- unidades da atividade no ano mais recente do CEMPRE
    unidades_inicio                integer,        -- unidades no primeiro ano do CEMPRE
    ano_unidades_atual             smallint,
    ano_unidades_inicio            smallint,
    nota_final                     numeric not null,
    posicao_brasil                 integer not null,
    posicao_uf                     integer not null,
    atualizado_em                  timestamptz not null default now(),
    primary key (vertical_id, municipio_id)
);

create index if not exists ix_ranking_vertical_posicao on gold.ranking_expansao (vertical_id, posicao_brasil);

-- Ajuste de bancos criados com o modelo anterior.
alter table gold.indicadores_municipio add column if not exists pib_per_capita_media_uf numeric;
alter table gold.contexto_macro add column if not exists selic_var_12m numeric;
alter table gold.contexto_macro add column if not exists cambio_var_12m_pct numeric;
alter table gold.contexto_macro add column if not exists sinal_momento text
    check (sinal_momento in ('favoravel', 'atencao', 'cautela'));

-- Ajuste de bancos criados com cinco critérios (antes da renda do Censo, da estabilidade
-- econômica e do ritmo de abertura).
alter table gold.indicadores_municipio add column if not exists renda_domiciliar_per_capita numeric;
alter table gold.indicadores_municipio add column if not exists ano_renda smallint;
alter table gold.indicadores_municipio add column if not exists oscilacao_pib numeric;
alter table gold.indicadores_municipio add column if not exists renda_anterior numeric;
alter table gold.indicadores_municipio add column if not exists ano_renda_anterior smallint;
alter table gold.indicadores_municipio add column if not exists renda_variacao_nominal_pct numeric;
alter table gold.indicadores_municipio add column if not exists inflacao_entre_censos_pct numeric;
alter table gold.indicadores_municipio add column if not exists renda_variacao_real_pct numeric;
alter table gold.ranking_expansao add column if not exists valor_estabilidade_economica numeric;
alter table gold.ranking_expansao add column if not exists nota_estabilidade_economica numeric;
alter table gold.ranking_expansao add column if not exists valor_ritmo_abertura numeric;
alter table gold.ranking_expansao add column if not exists nota_ritmo_abertura numeric;
alter table gold.ranking_expansao add column if not exists unidades_atual integer;
alter table gold.ranking_expansao add column if not exists unidades_inicio integer;
alter table gold.ranking_expansao add column if not exists ano_unidades_atual smallint;
alter table gold.ranking_expansao add column if not exists ano_unidades_inicio smallint;
alter table gold.criterios_vertical drop constraint if exists criterios_vertical_criterio_check;
alter table gold.criterios_vertical add constraint criterios_vertical_criterio_check check (criterio in
    ('populacao', 'renda', 'crescimento_estrutural', 'crescimento_recente',
     'estabilidade_economica', 'concorrencia', 'ritmo_abertura'));

-- Pergunta 9: as verticais que a tela oferece. É uma visão de silver.dim_vertical, para a
-- tela ler só a gold.
create or replace view gold.verticais as
select vertical_id, nome, cnae_codigo, cnae_descricao, concorrencia_precisao, populacao_minima, observacao, leitura_momento
  from silver.dim_vertical;
