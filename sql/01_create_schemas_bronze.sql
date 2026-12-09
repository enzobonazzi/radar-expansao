-- =============================================================================
-- 01_create_schemas_bronze.sql
-- Cria os schemas do Lakehouse (bronze, silver, gold) e as tabelas da camada
-- BRONZE no Supabase (PostgreSQL).
-- Regra de ouro: a Bronze armazena o JSON original intacto (JSONB), append-only.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS bronze;
CREATE SCHEMA IF NOT EXISTS silver;
CREATE SCHEMA IF NOT EXISTS gold;

-- 1. Localidades do IBGE (regioes, estados, municipios)
CREATE TABLE IF NOT EXISTS bronze.ibge_localidades (
    id            BIGSERIAL PRIMARY KEY,
    fonte         TEXT        NOT NULL DEFAULT 'IBGE',
    entidade      TEXT        NOT NULL CHECK (entidade IN ('regioes', 'estados', 'municipios')),
    endpoint      TEXT        NOT NULL,
    parametros    JSONB       NOT NULL DEFAULT '{}'::jsonb,
    payload       JSONB       NOT NULL,
    payload_hash  TEXT        NOT NULL,
    ingerido_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bronze_ibge_loc_entidade_ts
    ON bronze.ibge_localidades (entidade, ingerido_em DESC);

CREATE UNIQUE INDEX IF NOT EXISTS uq_bronze_ibge_loc_hash
    ON bronze.ibge_localidades (entidade, payload_hash);

-- 2. Agregados do IBGE (Populacao 6579, PIB 5938, IPCA 7060)
CREATE TABLE IF NOT EXISTS bronze.ibge_agregados (
    id            BIGSERIAL PRIMARY KEY,
    fonte         TEXT        NOT NULL DEFAULT 'IBGE',
    agregado      TEXT        NOT NULL,
    variavel      TEXT        NOT NULL,
    periodo       TEXT        NOT NULL,
    uf_id         INTEGER,
    endpoint      TEXT        NOT NULL,
    parametros    JSONB       NOT NULL DEFAULT '{}'::jsonb,
    payload       JSONB       NOT NULL,
    payload_hash  TEXT        NOT NULL,
    ingerido_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bronze_ibge_agr_lookup
    ON bronze.ibge_agregados (agregado, variavel, periodo, uf_id, ingerido_em DESC);

CREATE UNIQUE INDEX IF NOT EXISTS uq_bronze_ibge_agr_hash
    ON bronze.ibge_agregados (agregado, variavel, periodo, COALESCE(uf_id, 0), payload_hash);

-- 3. Series Temporais do Banco Central (SGS: Selic 432, Dolar 10813)
CREATE TABLE IF NOT EXISTS bronze.bcb_series (
    id            BIGSERIAL PRIMARY KEY,
    fonte         TEXT        NOT NULL DEFAULT 'BCB',
    serie_codigo  INTEGER     NOT NULL,
    serie_nome    TEXT        NOT NULL,
    data_inicial  DATE        NOT NULL,
    data_final    DATE        NOT NULL,
    endpoint      TEXT        NOT NULL,
    parametros    JSONB       NOT NULL DEFAULT '{}'::jsonb,
    payload       JSONB       NOT NULL,
    payload_hash  TEXT        NOT NULL,
    ingerido_em   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_bronze_bcb_serie_lookup
    ON bronze.bcb_series (serie_codigo, data_final DESC, ingerido_em DESC);

CREATE UNIQUE INDEX IF NOT EXISTS uq_bronze_bcb_hash
    ON bronze.bcb_series (serie_codigo, data_inicial, data_final, payload_hash);
