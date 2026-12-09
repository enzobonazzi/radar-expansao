-- =============================================================================
-- 03_create_gold.sql
-- Tabelas analiticas da camada GOLD voltadas para as perguntas de negocio
-- definidas no prd.md (Cliente: PetViva - Rede de Pet Shops).
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS gold;

-- 1. Indicadores consolidados por municipio (1 linha por municipio)
CREATE TABLE IF NOT EXISTS gold.indicadores_municipio (
    municipio_id             INTEGER         PRIMARY KEY,
    municipio_nome           TEXT            NOT NULL,
    estado_sigla             CHAR(2)         NOT NULL,
    estado_nome              TEXT            NOT NULL,
    regiao_nome              TEXT            NOT NULL,
    ano_populacao_ref        INTEGER,
    populacao_atual          BIGINT,
    ano_populacao_anterior   INTEGER,
    populacao_anterior       BIGINT,
    crescimento_pop_pct      NUMERIC(8, 2),
    ano_pib_ref              INTEGER,
    pib_mil_reais            NUMERIC(18, 2),
    pib_reais                NUMERIC(20, 2),
    populacao_ano_pib        BIGINT,
    pib_per_capita           NUMERIC(14, 2),
    pib_per_capita_media_uf  NUMERIC(14, 2),
    acima_media_pib_uf       BOOLEAN,
    porte_municipio          TEXT            NOT NULL,
    atualizado_em            TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gold_ind_mun_uf
    ON gold.indicadores_municipio (estado_sigla);

CREATE INDEX IF NOT EXISTS idx_gold_ind_mun_regiao
    ON gold.indicadores_municipio (regiao_nome);

-- 2. Ranking de expansao PetViva (1 linha por municipio)
CREATE TABLE IF NOT EXISTS gold.ranking_expansao (
    municipio_id          INTEGER         PRIMARY KEY,
    ranking_nacional      INTEGER         NOT NULL,
    ranking_estadual      INTEGER         NOT NULL,
    municipio_nome        TEXT            NOT NULL,
    estado_sigla          CHAR(2)         NOT NULL,
    estado_nome           TEXT            NOT NULL,
    regiao_nome           TEXT            NOT NULL,
    porte_municipio       TEXT            NOT NULL,
    populacao_atual       BIGINT,
    crescimento_pop_pct   NUMERIC(8, 2),
    pib_reais             NUMERIC(20, 2),
    pib_per_capita        NUMERIC(14, 2),
    acima_media_pib_uf    BOOLEAN,
    nota_pib_per_capita   NUMERIC(6, 2)   NOT NULL,
    nota_populacao        NUMERIC(6, 2)   NOT NULL,
    nota_crescimento_pop  NUMERIC(6, 2)   NOT NULL,
    nota_pib_total        NUMERIC(6, 2)   NOT NULL,
    nota_final            NUMERIC(6, 2)   NOT NULL,
    tier_prioridade       TEXT            NOT NULL,
    atualizado_em         TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gold_ranking_nacional
    ON gold.ranking_expansao (ranking_nacional ASC);

CREATE INDEX IF NOT EXISTS idx_gold_ranking_uf
    ON gold.ranking_expansao (estado_sigla, ranking_estadual ASC);

-- 3. Contexto macroeconomico mensal (Selic, Dolar, IPCA e Semaforo de Expansao)
CREATE TABLE IF NOT EXISTS gold.contexto_macro (
    ano_mes                 CHAR(7)         PRIMARY KEY,
    data_ref                DATE            NOT NULL,
    selic_media_pct         NUMERIC(8, 4),
    selic_fim_mes_pct       NUMERIC(8, 4),
    selic_var_12m_pp        NUMERIC(8, 4),
    dolar_medio_brl         NUMERIC(8, 4),
    dolar_fim_mes_brl       NUMERIC(8, 4),
    dolar_var_12m_pct       NUMERIC(8, 2),
    ipca_mensal_pct         NUMERIC(8, 4),
    ipca_acumulado_12m_pct  NUMERIC(8, 2),
    semaforo_expansao       TEXT            NOT NULL,
    resumo_momento          TEXT            NOT NULL,
    atualizado_em           TIMESTAMPTZ     NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_gold_macro_data_ref
    ON gold.contexto_macro (data_ref DESC);
