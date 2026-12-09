# Especificação Técnica (`spec.md`) — Radar de Expansão

## 1. Visão Geral da Arquitetura

O projeto segue uma arquitetura **Medallion Lakehouse (Bronze → Silver → Gold)** hospedada no **Supabase (PostgreSQL)**, com ingestão e transformação em **Python**, orquestração agendada via **n8n** e camada de consumo em **Streamlit**.

```text
┌─────────────────────────┐      ┌─────────────────────────┐
│    API IBGE (v1 / v3)   │      │  API Banco Central SGS  │
│  Localidades, Pop, PIB, │      │   Selic (432) e Dólar   │
│          IPCA           │      │         (10813)         │
└────────────┬────────────┘      └────────────┬────────────┘
             │ requests (lotes UF/ano)        │ requests (janelas <= 10 anos)
             └───────────────┬────────────────┘
                             ▼
┌──────────────────────────────────────────────────────────┐
│                 SUPABASE (PostgreSQL)                    │
│                                                          │
│  ┌────────────────────────────────────────────────────┐  │
│  │ SCHEMA: bronze (Dado Bruto Imutável em JSONB)      │  │
│  │  • bronze.ibge_localidades                         │  │
│  │  • bronze.ibge_agregados                           │  │
│  │  • bronze.bcb_series                               │  │
│  └─────────────────────────┬──────────────────────────┘  │
│                            │ Pandas + SQLAlchemy         │
│                            ▼                             │
│  ┌────────────────────────────────────────────────────┐  │
│  │ SCHEMA: silver (Modelo Estrela Tratado e Limpo)    │  │
│  │  Dims: dim_regiao, dim_estado, dim_municipio,      │  │
│  │        dim_calendario                              │  │
│  │  Fatos: fato_indicadores_municipais,               │  │
│  │         fato_indicadores_macro                     │  │
│  └─────────────────────────┬──────────────────────────┘  │
│                            │ Agregação & Scoring         │
│                            ▼                             │
│  ┌────────────────────────────────────────────────────┐  │
│  │ SCHEMA: gold (Tabelas Analíticas para Negócio)     │  │
│  │  • gold.indicadores_municipio                      │  │
│  │  • gold.ranking_expansao                           │  │
│  │  • gold.contexto_macro                             │  │
│  └─────────────────────────┬──────────────────────────┘  │
└────────────────────────────┼─────────────────────────────┘
                             │
         ┌───────────────────┴───────────────────┐
         ▼                                       ▼
┌────────────────────────┐            ┌────────────────────────┐
│   Automação n8n        │            │  Dashboard Streamlit   │
│  Schedule semanal +    │            │  Ranking, Filtros UF/  │
│  Checagem incremental  │            │  Região, Macro & Info  │
└────────────────────────┘            └────────────────────────┘
```

---

## 2. Fontes de Dados, Endpoints e Parâmetros

### 2.1 API do IBGE (`https://servicodados.ibge.gov.br`)

| Conjunto de Dados | Endpoint | Parâmetros / Estratégia | Periodicidade |
| :--- | :--- | :--- | :--- |
| **Regiões** | `/api/v1/localidades/regioes` | Chamada única | Estático |
| **Estados (UFs)** | `/api/v1/localidades/estados` | Chamada única (27 UFs) | Estático |
| **Municípios** | `/api/v1/localidades/municipios` | Chamada única (5.570 municípios) | Estático |
| **Períodos disponíveis** | `/api/v3/agregados/{agregado}/periodos` | Descoberta dinâmica dos anos/meses antes da ingestão | Dinâmico |
| **População Estimada** | `/api/v3/agregados/6579/periodos/{ano}/variaveis/9324` | `localidades=N6[N3[{uf_id}]]` — lote por **UF x Ano** (últimos 5 períodos disponíveis) | Anual |
| **PIB Municipal (mil R$)** | `/api/v3/agregados/5938/periodos/{ano}/variaveis/37` | `localidades=N6[N3[{uf_id}]]` — lote por **UF x Ano** (últimos 3 anos disponíveis) | Anual (defasagem ~2 anos) |
| **IPCA Mensal (%)** | `/api/v3/agregados/7060/periodos/{periodos}/variaveis/63` | `localidades=N1[all]` — últimos 36 meses em lotes de até 12 meses | Mensal |

### 2.2 API do Banco Central — SGS (`https://api.bcb.gov.br`)

Padrão de URL:
```text
https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa
```

| Série | Código SGS | Janela Padrão | Estratégia de Lote | Periodicidade |
| :--- | :---: | :--- | :--- | :--- |
| **Meta da Taxa Selic (% a.a.)** | `432` | Últimos 3 anos (ou incremental a partir da última data na Silver) | Janelas de no máximo 365 dias (bem abaixo do teto de 10 anos da API) | Diária |
| **Taxa de Câmbio — Dólar (R$)** | `10813` | Últimos 3 anos (ou incremental) | Janelas de no máximo 365 dias | Diária (dias úteis) |

---

## 3. Estratégia de Resiliência e Limites de API

1. **Divisão em lotes no IBGE:** Em vez de requisitar todos os 5.570 municípios e vários anos de uma única vez (o que derruba a API), o coletor busca primeiro a lista de 27 UFs e os períodos disponíveis, executando chamadas menores filtradas por estado (`N6[N3[{uf_id}]]`) e por ano individual.
2. **Retry com backoff exponencial:** Cada requisição usa `requests.Session` com timeout de 30s, até 3 tentativas e pausa progressiva (1s, 2s, 4s) para erros 429/5xx ou timeouts.
3. **Polite rate limiting:** Pausa curta configurável (`0.15s`) entre lotes para evitar bloqueio por excesso de requisições.
4. **Regra dos 10 anos no BCB:** `dataInicial` e `dataFinal` são sempre obrigatórias e fatiadas em janelas anuais.
5. **Carga Incremental:** O script aceita `--incremental` (usado pelo n8n), consultando o último período/data presente na `silver` ou `bronze` e requisitando apenas períodos posteriores.

---

## 4. Modelo de Dados por Camada

### 4.1 Schema `bronze` (Dado Bruto — Append-Only)

Todas as tabelas da Bronze preservam o payload intacto em `JSONB` junto aos metadados de rastreabilidade:

- **`bronze.raw_ingestao`** (ou tabelas separadas por origem/domínio; adotamos 3 tabelas especializadas com mesma assinatura de metadados para clareza e performance):
  - `bronze.ibge_localidades`:
    - `id BIGSERIAL PRIMARY KEY`
    - `fonte TEXT NOT NULL DEFAULT 'IBGE'`
    - `entidade TEXT NOT NULL` (`'regioes'`, `'estados'`, `'municipios'`)
    - `endpoint TEXT NOT NULL`
    - `parametros JSONB NOT NULL DEFAULT '{}'::jsonb`
    - `payload JSONB NOT NULL`
    - `payload_hash TEXT NOT NULL`
    - `ingerido_em TIMESTAMPTZ NOT NULL DEFAULT NOW()`
  - `bronze.ibge_agregados`:
    - `id BIGSERIAL PRIMARY KEY`
    - `fonte TEXT NOT NULL DEFAULT 'IBGE'`
    - `agregado TEXT NOT NULL` (`'6579'`, `'5938'`, `'7060'`)
    - `variavel TEXT NOT NULL` (`'9324'`, `'37'`, `'63'`)
    - `periodo TEXT NOT NULL`
    - `uf_id INTEGER` (nulo para séries nacionais como IPCA)
    - `endpoint TEXT NOT NULL`
    - `parametros JSONB NOT NULL DEFAULT '{}'::jsonb`
    - `payload JSONB NOT NULL`
    - `payload_hash TEXT NOT NULL`
    - `ingerido_em TIMESTAMPTZ NOT NULL DEFAULT NOW()`
  - `bronze.bcb_series`:
    - `id BIGSERIAL PRIMARY KEY`
    - `fonte TEXT NOT NULL DEFAULT 'BCB'`
    - `serie_codigo INTEGER NOT NULL` (`432`, `10813`)
    - `serie_nome TEXT NOT NULL` (`'selic_meta'`, `'dolar_comercial'`)
    - `data_inicial DATE NOT NULL`
    - `data_final DATE NOT NULL`
    - `endpoint TEXT NOT NULL`
    - `parametros JSONB NOT NULL DEFAULT '{}'::jsonb`
    - `payload JSONB NOT NULL`
    - `payload_hash TEXT NOT NULL`
    - `ingerido_em TIMESTAMPTZ NOT NULL DEFAULT NOW()`

> **Regra de Ouro da Bronze:** Nenhuma transformação de valores é feita na ingestão. Nunca apagamos registros históricos da Bronze (`append-only`). A deduplicação por `payload_hash` evita gravar payloads idênticos em reexecuções.

### 4.2 Schema `silver` (Modelo Estrela)

**Dimensões:**
- **`silver.dim_regiao`**: `regiao_id INT PK`, `sigla VARCHAR(5)`, `nome VARCHAR(50)`, `atualizado_em TIMESTAMPTZ`.
- **`silver.dim_estado`**: `estado_id INT PK`, `sigla CHAR(2) UNIQUE`, `nome VARCHAR(60)`, `regiao_id INT FK → dim_regiao`, `atualizado_em TIMESTAMPTZ`.
- **`silver.dim_municipio`**: `municipio_id INT PK` (código IBGE 7 dígitos), `nome VARCHAR(120)`, `estado_id INT FK → dim_estado`, `regiao_id INT FK → dim_regiao`, `atualizado_em TIMESTAMPTZ`.
- **`silver.dim_calendario`**: `data DATE PK`, `ano INT`, `mes INT`, `trimestre INT`, `ano_mes CHAR(7)` (`YYYY-MM`), `nome_mes VARCHAR(20)`.

**Fatos:**
- **`silver.fato_indicadores_municipais`**:
  - `municipio_id INT NOT NULL FK → dim_municipio`
  - `ano INT NOT NULL`
  - `populacao BIGINT` (nulo se ausente)
  - `pib_mil_reais NUMERIC(18, 2)` (valor original do IBGE em mil reais)
  - `pib_reais NUMERIC(20, 2)` (`pib_mil_reais * 1000`)
  - `bronze_pop_id BIGINT` (rastreabilidade para `bronze.ibge_agregados.id`)
  - `bronze_pib_id BIGINT` (rastreabilidade para `bronze.ibge_agregados.id`)
  - `atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()`
  - `PRIMARY KEY (municipio_id, ano)`
- **`silver.fato_indicadores_macro`**:
  - `data DATE NOT NULL FK → dim_calendario`
  - `indicador VARCHAR(40) NOT NULL` (`'selic_meta'`, `'dolar_comercial'`, `'ipca_mensal'`)
  - `valor NUMERIC(14, 6)`
  - `granularidade VARCHAR(10) NOT NULL` (`'diaria'`, `'mensal'`)
  - `fonte VARCHAR(10) NOT NULL` (`'BCB'`, `'IBGE'`)
  - `bronze_id BIGINT` (rastreabilidade)
  - `atualizado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()`
  - `PRIMARY KEY (data, indicador)`

### 4.3 Schema `gold` (Camada de Consumo e Decisão)

- **`gold.indicadores_municipio`** (1 linha por município — 5.570 linhas):
  - `municipio_id INT PK`, `municipio_nome TEXT`, `estado_sigla CHAR(2)`, `estado_nome TEXT`, `regiao_nome TEXT`
  - `ano_populacao_ref INT`, `populacao_atual BIGINT`, `ano_populacao_anterior INT`, `populacao_anterior BIGINT`, `crescimento_pop_pct NUMERIC(8, 2)`
  - `ano_pib_ref INT`, `pib_mil_reais NUMERIC(18, 2)`, `pib_reais NUMERIC(20, 2)`, `populacao_ano_pib BIGINT`, `pib_per_capita NUMERIC(14, 2)`
  - `pib_per_capita_media_uf NUMERIC(14, 2)`, `acima_media_pib_uf BOOLEAN`
  - `porte_municipio TEXT` (`'Pequeno (< 50k)'`, `'Médio-Pequeno (50k-100k)'`, `'Médio (100k-500k)'`, `'Grande (> 500k)'`)
  - `atualizado_em TIMESTAMPTZ`
- **`gold.ranking_expansao`** (1 linha por município):
  - `ranking_nacional INT`, `ranking_estadual INT`
  - `municipio_id INT PK`, `municipio_nome TEXT`, `estado_sigla CHAR(2)`, `estado_nome TEXT`, `regiao_nome TEXT`, `porte_municipio TEXT`
  - `populacao_atual BIGINT`, `crescimento_pop_pct NUMERIC(8, 2)`, `pib_reais NUMERIC(20, 2)`, `pib_per_capita NUMERIC(14, 2)`
  - `nota_pib_per_capita NUMERIC(6, 2)`, `nota_populacao NUMERIC(6, 2)`, `nota_crescimento_pop NUMERIC(6, 2)`, `nota_pib_total NUMERIC(6, 2)`
  - `nota_final NUMERIC(6, 2)`
  - `tier_prioridade TEXT`
  - `atualizado_em TIMESTAMPTZ`
- **`gold.contexto_macro`** (1 linha por mês `YYYY-MM`):
  - `ano_mes CHAR(7) PK`, `data_ref DATE`
  - `selic_media_pct NUMERIC(8, 4)`, `selic_fim_mes_pct NUMERIC(8, 4)`, `selic_var_12m_pp NUMERIC(8, 4)`
  - `dolar_medio_brl NUMERIC(8, 4)`, `dolar_fim_mes_brl NUMERIC(8, 4)`, `dolar_var_12m_pct NUMERIC(8, 2)`
  - `ipca_mensal_pct NUMERIC(8, 4)`, `ipca_acumulado_12m_pct NUMERIC(8, 2)`
  - `semaforo_expansao TEXT` (`'Favorável'`, `'Seletivo'`, `'Cauteloso'`)
  - `resumo_momento TEXT`
  - `atualizado_em TIMESTAMPTZ`

---

## 5. Regras de Transformação

### Bronze → Silver
1. **Achatamento do JSON do IBGE:** percorrer `payload[0]["resultados"][0]["series"]`, extraindo `localidade.id`, `localidade.nome` e o dicionário `serie` (`{periodo: valor}`).
2. **Tratamento de valores ausentes:** converter `"-"`, `"..."`, `".."`, `"X"`, `""` e `None` em `NULL`.
3. **Conversão de tipos:**
   - IBGE códigos de município para `INTEGER` (7 dígitos).
   - População para `BIGINT`; PIB para `NUMERIC(18, 2)` (e multiplicado por `1000` para `pib_reais`).
   - Datas do BCB (`"dd/MM/yyyy"`) para `DATE`; valores decimais com ponto ou vírgula para `NUMERIC`.
   - Período IPCA (`"YYYYMM"`) convertido para o primeiro dia do mês (`YYYY-MM-01`).
4. **Deduplicação:** usar a ingestão mais recente (`ORDER BY ingerido_em DESC`) para cada chave natural `(municipio_id, ano)` ou `(data, indicador)` via `UPSERT` (`ON CONFLICT DO UPDATE`).

### Silver → Gold
1. **Descasamento de anos entre População e PIB:** Como o PIB Municipal do IBGE tem defasagem de ~2 anos em relação à população estimada:
   - `populacao_atual` usa o **ano mais recente disponível** de população por município.
   - `pib_per_capita` divide o PIB do **ano mais recente disponível de PIB** pela população **daquele mesmo ano** (quando disponível; caso contrário, pela população do ano mais próximo disponível), garantindo coerência temporal no denominador.
2. **Crescimento populacional (%):** variação percentual entre o ano mais recente de população e o período mais antigo disponível na janela ingerida (ex.: 4 a 5 anos atrás).
3. **Normalização por percentil (`rank(pct=True) * 100`):** calcula cada subnota de 0 a 100 sobre a distribuição nacional dos 5.570 municípios (municípios com valor nulo em algum critério recebem 0 naquele critério e são sinalizados).
4. **Semáforo Macroeconômico:**
   - **Favorável:** Selic em queda ou <= 10.5% **e** IPCA 12m <= 4.5% **e** variação do dólar 12m <= 5%.
   - **Cauteloso:** Selic > 12.5% **ou** IPCA 12m > 6.0% **ou** alta do dólar 12m > 15%.
   - **Seletivo:** demais cenários intermediários.

---

## 6. Stack Tecnológica e Execução

- **Linguagem:** Python 3.10+
- **Bibliotecas principais:** `requests`, `pandas`, `numpy`, `sqlalchemy`, `psycopg2-binary`, `python-dotenv`, `streamlit`, `plotly`
- **Banco de Dados:** Supabase (PostgreSQL 15+)
- **Automação:** n8n (workflow em `n8n/radar_expansao_workflow.json`)
- **Hospedagem do App:** Streamlit Community Cloud

### Como rodar localmente
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Preencha DATABASE_URL com sua string de conexão do Supabase
# 1. Execute os scripts em sql/ no SQL Editor do Supabase (ou via pipeline)
python -m src.run_pipeline --init-db
# 2. Suba o dashboard Streamlit
streamlit run src/app/app.py
```
