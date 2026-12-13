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
                       ('populacao', 'renda', 'crescimento_estrutural', 'crescimento_recente', 'concorrencia')),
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
    valor_renda                    numeric,        -- PIB per capita, com teto no percentil 95
    nota_renda                     numeric,
    valor_crescimento_estrutural   numeric,        -- % ao ano
    nota_crescimento_estrutural    numeric,
    valor_crescimento_recente      numeric,        -- % ao ano
    nota_crescimento_recente       numeric,
    valor_concorrencia             numeric,        -- unidades por 100 mil habitantes
    nota_concorrencia              numeric,        -- escala invertida: menos unidades, nota maior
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
