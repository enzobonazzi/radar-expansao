-- Silver: modelo estrela. Cada fato guarda bronze_id para rastrear até o dado bruto.
-- Idempotente: pode rodar mais de uma vez.

-- Dimensões ---------------------------------------------------------------

create table if not exists silver.dim_regiao (
    regiao_id  smallint primary key,
    nome       text not null,
    sigla      text not null
);

create table if not exists silver.dim_estado (
    uf_id      smallint primary key,
    sigla      char(2)  not null unique,
    nome       text     not null,
    regiao_id  smallint not null references silver.dim_regiao (regiao_id)
);

create table if not exists silver.dim_municipio (
    municipio_id  integer primary key,          -- 7 dígitos IBGE
    nome          text     not null,
    uf_id         smallint not null references silver.dim_estado (uf_id),
    area_km2      numeric                        -- Censo 2022 (agregado 4714, variável 6318)
);

create table if not exists silver.dim_calendario (
    data       date primary key,
    ano        smallint not null,
    mes        smallint not null,
    trimestre  smallint not null
);

-- Uma linha por vertical atendida pelo Radar. Guarda o que muda de uma para outra
-- na medida de concorrência e na elegibilidade. Os pesos ficam em gold.criterios_vertical.
-- As linhas são carregadas por sql/05_verticais.sql.
create table if not exists silver.dim_vertical (
    vertical_id            text primary key,          -- ex.: 'farmacia'
    nome                   text    not null,
    cnae_id                integer not null unique,   -- id da classe na classificação 12762 do IBGE
    cnae_codigo            text    not null,          -- ex.: '47.71-7'
    cnae_descricao         text    not null,
    concorrencia_precisao  text    not null check (concorrencia_precisao in ('exata', 'aproximada')),
    populacao_minima       integer not null check (populacao_minima >= 0),
    observacao             text,
    leitura_momento        text                       -- o que juros, inflação e dólar significam para o ramo
);

-- Fatos -------------------------------------------------------------------

-- Estimativas (agregado 6579) e Censo 2022 (agregado 4714). A origem importa
-- porque as estimativas mudam de base entre 2021 e 2024.
create table if not exists silver.fato_populacao (
    municipio_id  integer  not null references silver.dim_municipio (municipio_id),
    ano           smallint not null,
    origem        text     not null check (origem in ('estimativa', 'censo')),
    populacao     integer,
    bronze_id     bigint   not null,
    primary key (municipio_id, ano, origem)
);

create table if not exists silver.fato_pib (
    municipio_id   integer  not null references silver.dim_municipio (municipio_id),
    ano            smallint not null,
    pib_mil_reais  numeric,
    bronze_id      bigint   not null,
    primary key (municipio_id, ano)
);

-- Crescimento Censo 2010 a Censo 2022 (agregado 4709, variável 10605).
create table if not exists silver.fato_crescimento_censo (
    municipio_id      integer  not null references silver.dim_municipio (municipio_id),
    ano_final         smallint not null,            -- 2022
    taxa_aa_pct       numeric,                       -- taxa geométrica anual, em %
    bronze_id         bigint   not null,
    primary key (municipio_id, ano_final)
);

-- Rendimento domiciliar per capita médio dos Censos: 2022 (agregado 10295, variável 13431)
-- e 2010 (agregado 3578, variável 2012). É a renda de quem mora na cidade, em R$ por mês,
-- em valores da época. O PIB per capita não mede isso.
create table if not exists silver.fato_renda_censo (
    municipio_id                 integer  not null references silver.dim_municipio (municipio_id),
    ano                          smallint not null,            -- 2010 ou 2022
    renda_domiciliar_per_capita  numeric,                      -- R$ por mês
    bronze_id                    bigint   not null,
    primary key (municipio_id, ano)
);

-- indicador: 'selic', 'cambio' (diários) ou 'ipca' (mensal, data = 1º dia do mês).
create table if not exists silver.fato_macro (
    indicador  text    not null check (indicador in ('selic', 'cambio', 'ipca')),
    data       date    not null,
    valor      numeric,
    bronze_id  bigint  not null,
    primary key (indicador, data)
);

-- CEMPRE: unidades locais por município e atividade (CNAE).
-- '-' vira 0; 'X' e '...' viram nulo. serie = tabela de origem. Só a 9528 (2022 em diante)
-- é carregada: a 6450 (até 2021) não se emenda com ela.
-- A descrição da classe fica em silver.dim_vertical.
create table if not exists silver.fato_unidades_locais (
    municipio_id    integer  not null references silver.dim_municipio (municipio_id),
    ano             smallint not null,
    cnae_id         integer  not null,               -- id da categoria na classificação 12762
    serie           text     not null check (serie in ('6450', '9528')),
    unidades        integer,
    bronze_id       bigint   not null,
    primary key (municipio_id, ano, cnae_id)
);

create index if not exists ix_fato_pop_ano   on silver.fato_populacao (ano);
create index if not exists ix_fato_pib_ano   on silver.fato_pib (ano);
create index if not exists ix_fato_ul_cnae   on silver.fato_unidades_locais (cnae_id, ano);

-- Ajuste de bancos criados com o modelo anterior (a descrição do CNAE saiu do fato).
alter table silver.fato_unidades_locais drop column if exists cnae_descricao;
alter table silver.dim_vertical add column if not exists leitura_momento text;
