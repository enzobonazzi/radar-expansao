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

-- Diz se uma resposta pode ser gravada como lote. Uma resposta vazia ou fora do formato
-- (um HTTP 200 com lista vazia ou com um objeto de erro) não pode ocupar a chave do lote:
-- se ocupasse, o lote seria dado como coberto e nunca mais seria buscado.
-- Quem grava (o Python e o n8n) chama esta função antes. Ela não olha os valores.
create or replace function bronze.resposta_valida(p_conjunto text, p_resposta jsonb)
returns boolean
language sql
immutable
as $$
    select case
        when p_resposta is null or jsonb_typeof(p_resposta) <> 'array' then false
        when jsonb_array_length(p_resposta) = 0 then false
        when p_conjunto in ('selic', 'cambio') then (p_resposta -> 0) ? 'data' and (p_resposta -> 0) ? 'valor'
        when p_conjunto like 'localidades\_%' then (p_resposta -> 0) ? 'id'
        when jsonb_typeof(p_resposta #> '{0,resultados,0,series}') <> 'array' then false
        else jsonb_array_length(p_resposta #> '{0,resultados,0,series}') > 0
    end
$$;

