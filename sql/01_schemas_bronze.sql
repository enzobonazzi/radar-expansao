-- Camadas do Lakehouse e tabelas da bronze (dado exatamente como veio da API).
-- Idempotente: pode rodar mais de uma vez.
--
-- chave_lote identifica o pedido feito à API: conjunto, localidades e períodos, separados por '|'.
-- Quem grava (Python na carga inicial, n8n na atualização) usa "on conflict (chave_lote) do nothing".

create schema if not exists bronze;
create schema if not exists silver;
create schema if not exists gold;

create table if not exists bronze.ibge_raw (
    id           bigserial primary key,
    fonte        text        not null default 'IBGE' check (fonte = 'IBGE'),
    conjunto     text        not null,              -- o que o lote contém (ex.: 'pib', 'selic')
    chave_lote   text        not null,              -- identidade do lote: impede gravar o mesmo duas vezes
    endpoint     text        not null,
    parametros   jsonb       not null default '{}'::jsonb,
    resposta     jsonb       not null,
    ingerido_em  timestamptz not null default now()
);

create table if not exists bronze.bcb_raw (
    id           bigserial primary key,
    fonte        text        not null default 'BCB' check (fonte = 'BCB'),
    conjunto     text        not null,              -- o que o lote contém (ex.: 'pib', 'selic')
    chave_lote   text        not null,              -- identidade do lote: impede gravar o mesmo duas vezes
    endpoint     text        not null,
    parametros   jsonb       not null default '{}'::jsonb,
    resposta     jsonb       not null,
    ingerido_em  timestamptz not null default now()
);

create index if not exists ix_ibge_raw_endpoint on bronze.ibge_raw (endpoint, ingerido_em desc);
create index if not exists ix_bcb_raw_endpoint  on bronze.bcb_raw  (endpoint, ingerido_em desc);

-- Ajuste de bancos criados com o modelo anterior (as tabelas estavam vazias).
alter table bronze.ibge_raw add column if not exists conjunto text not null;
alter table bronze.ibge_raw add column if not exists chave_lote text not null;
alter table bronze.bcb_raw  add column if not exists conjunto text not null;
alter table bronze.bcb_raw  add column if not exists chave_lote text not null;

create unique index if not exists ux_ibge_raw_chave_lote on bronze.ibge_raw (chave_lote);
create unique index if not exists ux_bcb_raw_chave_lote  on bronze.bcb_raw  (chave_lote);
create index if not exists ix_ibge_raw_conjunto on bronze.ibge_raw (conjunto, ingerido_em desc);
create index if not exists ix_bcb_raw_conjunto  on bronze.bcb_raw  (conjunto, ingerido_em desc);

-- Diz se uma resposta pode ser gravada como lote. Uma resposta vazia, fora do formato ou
-- incompleta (um HTTP 200 com lista vazia, com um objeto de erro, sem um dos períodos ou
-- sem uma das classes pedidas) não pode ocupar a chave do lote: se ocupasse, o lote seria
-- dado como coberto e nunca mais seria buscado. Quem grava (o Python e o n8n) chama esta
-- função antes. Ela confere a estrutura e a cobertura do pedido. Não olha os valores.
--   - BCB: lista não vazia, em que todo item tem data e valor.
--   - Localidades: lista não vazia, com id.
--   - Agregados do IBGE: pelo menos uma série. Toda série tem localidade e traz todos os
--     períodos pedidos no endpoint (.../periodos/2022|2023/variaveis/...). Uma série boa não
--     encobre outra incompleta. Toda categoria pedida em parametros.classificacao
--     (ex.: 12762[117471,117551]) aparece em algum resultado.
-- Sempre devolve verdadeiro ou falso, nunca nulo.
drop function if exists bronze.resposta_valida(text, jsonb);
drop function if exists bronze.resposta_valida(text, jsonb, text);

create or replace function bronze.resposta_valida(
    p_conjunto text, p_resposta jsonb, p_endpoint text default null, p_parametros jsonb default null)
returns boolean
language plpgsql
immutable
as $$
declare
    v_series jsonb;
    v_pedidos text[];
    v_categorias text[];
    v_recebidas text[];
begin
    if p_resposta is null or jsonb_typeof(p_resposta) is distinct from 'array' or jsonb_array_length(p_resposta) = 0 then
        return false;
    end if;

    if p_conjunto in ('selic', 'cambio') then
        return not exists (select 1 from jsonb_array_elements(p_resposta) e
                            where jsonb_typeof(e) is distinct from 'object' or not (e ? 'data') or not (e ? 'valor'));
    end if;

    if p_conjunto like 'localidades\_%' then
        return not exists (select 1 from jsonb_array_elements(p_resposta) e
                            where jsonb_typeof(e) is distinct from 'object' or not (e ? 'id'));
    end if;

    -- Agregados: junta as séries de todos os resultados da resposta.
    select jsonb_agg(s) into v_series
      from jsonb_array_elements(p_resposta) v
     cross join lateral jsonb_array_elements(case when jsonb_typeof(v -> 'resultados') = 'array' then v -> 'resultados' else '[]'::jsonb end) r
     cross join lateral jsonb_array_elements(case when jsonb_typeof(r -> 'series') = 'array' then r -> 'series' else '[]'::jsonb end) s;

    if v_series is null then
        return false;
    end if;

    v_pedidos := coalesce(string_to_array(substring(p_endpoint from '/periodos/([^/]+)/variaveis'), '|'), '{}');

    -- Cada série, sozinha, precisa ter localidade, dado e todos os períodos pedidos.
    if exists (select 1 from jsonb_array_elements(v_series) s
                where jsonb_typeof(s) is distinct from 'object'
                   or (s #>> '{localidade,id}') is null
                   or jsonb_typeof(s -> 'serie') is distinct from 'object'
                   or s -> 'serie' = '{}'::jsonb
                   or exists (select 1 from unnest(v_pedidos) pedido where not ((s -> 'serie') ? pedido))) then
        return false;
    end if;

    -- Cada categoria pedida na classificação precisa aparecer em algum resultado.
    select array_agg(m[1]) into v_categorias
      from regexp_matches(coalesce(p_parametros ->> 'classificacao', ''), '([0-9]+)(?=[,\]])', 'g') m;
    if v_categorias is not null then
        select array_agg(distinct k) into v_recebidas
          from jsonb_array_elements(p_resposta) v
         cross join lateral jsonb_array_elements(case when jsonb_typeof(v -> 'resultados') = 'array' then v -> 'resultados' else '[]'::jsonb end) r
         cross join lateral jsonb_array_elements(case when jsonb_typeof(r -> 'classificacoes') = 'array' then r -> 'classificacoes' else '[]'::jsonb end) c
         cross join lateral jsonb_object_keys(case when jsonb_typeof(c -> 'categoria') = 'object' then c -> 'categoria' else '{}'::jsonb end) k;
        if v_recebidas is null or not (v_categorias <@ v_recebidas) then
            return false;
        end if;
    end if;

    return true;
end;
$$;
