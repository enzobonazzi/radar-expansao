-- =============================================================================
-- 02_create_silver.sql
-- Modelo Estrela na camada SILVER (Dimensoes e Fatos limpos e tipados).
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS silver;

-- Dimensao: Regioes do Brasil
CREATE TABLE IF NOT EXISTS silver.dim_regiao (
    regiao_id      INTEGER      PRIMARY KEY,
    sigla          VARCHAR(5)   NOT NULL UNIQUE,
    nome           VARCHAR(50)  NOT NULL,
    bronze_id      BIGINT,
    atualizado_em  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- Dimensao: Estados (UFs)
CREATE TABLE IF NOT EXISTS silver.dim_estado (
    estado_id      INTEGER      PRIMARY KEY,
    sigla          CHAR(2)      NOT NULL UNIQUE,
    nome           VARCHAR(60)  NOT NULL,
    regiao_id      INTEGER      NOT NULL REFERENCES silver.dim_regiao (regiao_id),
    bronze_id      BIGINT,
    atualizado_em  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_silver_dim_estado_regiao
    ON silver.dim_estado (regiao_id);

-- Dimensao: Municipios (5.570 municipios do Brasil)
CREATE TABLE IF NOT EXISTS silver.dim_municipio (
    municipio_id   INTEGER       PRIMARY KEY,
    nome           VARCHAR(120)  NOT NULL,
    estado_id      INTEGER       NOT NULL REFERENCES silver.dim_estado (estado_id),
    regiao_id      INTEGER       NOT NULL REFERENCES silver.dim_regiao (regiao_id),
    bronze_id      BIGINT,
    atualizado_em  TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_silver_dim_municipio_estado
    ON silver.dim_municipio (estado_id);

-- Dimensao: Calendario
CREATE TABLE IF NOT EXISTS silver.dim_calendario (
    data           DATE         PRIMARY KEY,
    ano            INTEGER      NOT NULL,
    mes            INTEGER      NOT NULL CHECK (mes BETWEEN 1 AND 12),
    trimestre      INTEGER      NOT NULL CHECK (trimestre BETWEEN 1 AND 4),
    ano_mes        CHAR(7)      NOT NULL,
    nome_mes       VARCHAR(20)  NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_silver_dim_calendario_ano_mes
    ON silver.dim_calendario (ano_mes);

-- Fato: Indicadores Municipais (Populacao e PIB anuais)
CREATE TABLE IF NOT EXISTS silver.fato_indicadores_municipais (
    municipio_id   INTEGER        NOT NULL REFERENCES silver.dim_municipio (municipio_id),
    ano            INTEGER        NOT NULL,
    populacao      BIGINT,
    pib_mil_reais  NUMERIC(18, 2),
    pib_reais      NUMERIC(20, 2),
    bronze_pop_id  BIGINT,
    bronze_pib_id  BIGINT,
    atualizado_em  TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    PRIMARY KEY (municipio_id, ano)
);

CREATE INDEX IF NOT EXISTS idx_silver_fato_mun_ano
    ON silver.fato_indicadores_municipais (ano DESC);

-- Fato: Indicadores Macroeconomicos (Selic, Dolar e IPCA)
CREATE TABLE IF NOT EXISTS silver.fato_indicadores_macro (
    data           DATE            NOT NULL REFERENCES silver.dim_calendario (data),
    indicador      VARCHAR(40)     NOT NULL CHECK (indicador IN ('selic_meta', 'dolar_comercial', 'ipca_mensal')),
    valor          NUMERIC(14, 6),
    granularidade  VARCHAR(10)     NOT NULL CHECK (granularidade IN ('diaria', 'mensal')),
    fonte          VARCHAR(10)     NOT NULL CHECK (fonte IN ('BCB', 'IBGE')),
    bronze_id      BIGINT,
    atualizado_em  TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    PRIMARY KEY (data, indicador)
);

CREATE INDEX IF NOT EXISTS idx_silver_fato_macro_ind_data
    ON silver.fato_indicadores_macro (indicador, data DESC);
