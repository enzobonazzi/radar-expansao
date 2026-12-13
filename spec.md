# Spec: Radar de Expansão

> Status: atualizado em 13/12/2026 para o escopo de seis verticais do [prd.md](prd.md). Os itens `[PROPOSTA]` seguem as propostas do PRD e mudam junto com elas.
> O modelo descrito aqui está à frente dos arquivos de `sql/`: as mudanças da seção 4.5 ainda não foram escritas em SQL nem aplicadas no Supabase.
> Qualquer mudança no modelo de dados ou nas regras deste documento deve ser feita aqui antes do código.
> O progresso geral está em [PROGRESSO.md](PROGRESSO.md).

## 1. Arquitetura

```text
 IBGE (localidades, agregados)        BCB (SGS 432, 10813)
            │                                  │
            └──────────────┬───────────────────┘
                           ▼
                 src/ingestao  (requests, lotes, try/except)
                           ▼
        ┌──────────────────────────────────────────┐
        │ Postgres (Supabase)                      │
        │  bronze  → JSON bruto (jsonb) + metadados │
        │  silver  → modelo estrela (dim_ / fato_)  │
        │  gold    → tabelas por pergunta do PRD    │
        │  ops     → registro das execuções         │
        └──────────────────────────────────────────┘
                           ▲                 │
          n8n (agendamento semanal)          ▼
          dispara ingestão + transformação   src/app (Streamlit Cloud):
                                             vertical + recorte → 5 cidades
```

## 2. Fontes de dados

### 2.1 IBGE

Base: `https://servicodados.ibge.gov.br`

| Dado | Endpoint | Observações |
| --- | --- | --- |
| Regiões, estados, municípios | `/api/v1/localidades/municipios` | Base das dimensões. 5.571 municípios. Um deles vem com `microrregiao` nula: usar `regiao-imediata.regiao-intermediaria.UF` como alternativa |
| População estimada | `/api/v3/agregados/6579/periodos/{anos}/variaveis/9324?localidades=N6[N3[{uf}]]` | `{anos}` separados por `\|`. Faltam 2007, 2010, 2022 e 2023. Base antiga até 2021, base Censo 2022 de 2024 em diante |
| População, Censo 2022 | `/api/v3/agregados/4714/periodos/2022/variaveis/93?localidades=N6[N3[{uf}]]` | Ponto de partida do crescimento recente. A variável 6318 traz a área, para densidade |
| Crescimento Censo 2010 → 2022 | `/api/v3/agregados/4709/periodos/2022/variaveis/10605?localidades=N6[N3[{uf}]]` | Taxa de crescimento geométrico anual (%), limites de 2010 compatibilizados. Cobre 5.570 municípios, sem ausentes. A variável 5936 traz a variação absoluta |
| PIB dos municípios (mil reais) | `/api/v3/agregados/5938/periodos/{anos}/variaveis/37?localidades=N6[N3[{uf}]]` | Último ano: 2023 (defasagem de 3 anos). Boa Esperança do Norte (MT) não tem PIB |
| IPCA mensal (Brasil) | `/api/v3/agregados/7060/periodos/{periodos}/variaveis/63?localidades=N1[all]&classificacao=315[7169]` | Série desde jan/2020. Para histórico maior, a tabela 1737 (não testada) |
| Concorrência: unidades locais por CNAE (CEMPRE) | `/api/v3/agregados/9528/periodos/{anos}/variaveis/706?localidades=N6[N3[{uf}]]&classificacao=12762[{ids}]` | Anos 2022 a 2024. `{ids}` são as classes das seis verticais, separadas por vírgula, numa chamada só por UF (seção 2.3). A tabela 6450 cobre 2006 a 2021, mas **não se emenda** com a 9528, e não é carregada. `-` é zero pela convenção do IBGE |

Detalhes e números da exploração em [docs/exploracao-apis.md](docs/exploracao-apis.md).

### 2.2 Banco Central (SGS)

Padrão: `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa`

| Série | Código | Periodicidade | Limite |
| --- | --- | --- | --- |
| Meta da Selic | 432 | Diária | Datas obrigatórias, máximo 10 anos por chamada |
| Dólar (câmbio) | 10813 | Diária | Datas obrigatórias, máximo 10 anos por chamada |

Indicadores extras: nenhum. O IPCA vem do IBGE (seção 2.1).

### 2.3 Verticais e classes do CNAE

O CEMPRE só detalha a atividade até a classe do CNAE (nível 4 da classificação 12762, 674 classes). Subclasses, como clínica odontológica e pet shop, não existem na API.

| Vertical | `vertical_id` | Classe | Id na 12762 | Unidades no Brasil em 2024 | Precisão |
| --- | --- | --- | --- | --- | --- |
| Farmácias | `farmacia` | 47.71-7 Comércio varejista de produtos farmacêuticos | 117471 | 138.489 | Exata |
| Academias | `academia` | 93.13-1 Atividades de condicionamento físico | 117856 | 69.138 | Exata |
| Alimentação | `alimentacao` | 56.11-2 Restaurantes e outros estabelecimentos de alimentação e bebidas | 117551 | 383.216 | Exata |
| Idiomas | `idiomas` | 85.93-7 Ensino de idiomas | 117808 | 13.865 | Exata |
| Clínicas odontológicas | `odontologia` | 86.30-5 Atenção ambulatorial executada por médicos e odontólogos | 117818 | 394.980 | Aproximada: inclui consultórios médicos |
| Pet shops | `petshop` | 75.00-1 Atividades veterinárias | 117713 | 34.351 | Aproximada: mede clínicas veterinárias, e não lojas |

Para pet shop, a alternativa seria a classe 47.89-0 (comércio varejista de outros produtos, 194.187 unidades), mas ela mistura dezenas de tipos de loja e foi descartada.

Teste de 13/12/2026 ([exploracao/explorar_verticais.py](exploracao/explorar_verticais.py)): uma chamada com sete classes (as seis da tabela e a descartada), três anos e os 853 municípios de MG respondeu em 8,8 s com 0,9 MB. Nenhum valor veio como `X` ou `...`: só número ou `-`.

## 3. Estratégia de lotes (limite do IBGE)

- **Limite medido:** o IBGE aceita até 100.000 valores por chamada (municípios × anos). Com 17 anos para o Brasil inteiro (94.707 valores) responde, com 18 (100.278) devolve HTTP 500.
- Uma chamada por **UF** (`N6[N3[{uf}]]`), com **todos os anos juntos**, uma variável por vez. São 27 chamadas por indicador, e a maior (MG, 853 municípios × 22 anos) tem cerca de 19.000 valores.
- No CEMPRE, as seis classes vão juntas na mesma chamada por UF (a maior, MG, tem cerca de 15.000 valores). São 27 chamadas para todas as verticais.
- Não usar `N6[N2[{regiao}]]`: a chamada do Centro-Oeste devolve 63 municípios do Norte (62 de TO e 1 de RO), o que duplica linhas.
- Nunca pedir todos os municípios com todos os anos numa só chamada.
- Timeout explícito, `try/except`, até 3 tentativas com espera crescente.
- Falha em um lote não derruba os demais: o lote é registrado como falho e reprocessado na próxima execução.
- Séries do BCB: janelas de no máximo 10 anos por chamada.

## 4. Modelo de dados

### 4.1 Bronze

Uma tabela por fonte, dado exatamente como veio.

`bronze.ibge_raw` e `bronze.bcb_raw`

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| id | bigserial PK | Identificador |
| fonte | text | `IBGE` ou `BCB` |
| endpoint | text | URL base chamada |
| parametros | jsonb | Parâmetros usados (agregado, variável, período, localidades) |
| resposta | jsonb | JSON original, sem transformação |
| ingerido_em | timestamptz | Data e hora da ingestão (default `now()`) |

### 4.2 Silver (modelo estrela)

Dimensões

| Tabela | Chave | Colunas principais |
| --- | --- | --- |
| silver.dim_regiao | regiao_id | nome, sigla |
| silver.dim_estado | uf_id | sigla, nome, regiao_id |
| silver.dim_municipio | municipio_id (7 dígitos IBGE) | nome, uf_id, area_km2 (Censo 2022) |
| silver.dim_calendario | data | ano, mes, trimestre |
| silver.dim_vertical | vertical_id (texto, ex.: `farmacia`) | nome, cnae_id, cnae_codigo, cnae_descricao, concorrencia_precisao (`exata` ou `aproximada`), populacao_minima, observacao |

Fatos

| Tabela | Grão | Colunas principais |
| --- | --- | --- |
| silver.fato_populacao | município + ano + origem | populacao (integer, nulo se ausente), origem (`estimativa` ou `censo`). A origem é necessária porque 2022 é Censo e as estimativas mudam de base entre 2021 e 2024 |
| silver.fato_pib | município + ano | pib_mil_reais (numeric, nulo se ausente) |
| silver.fato_crescimento_censo | município + ano_final (2022) | taxa_aa_pct (taxa geométrica anual Censo 2010 a 2022, agregado 4709 / 10605) |
| silver.fato_unidades_locais | município + ano + cnae | unidades (integer: `-` vira 0, `X` e `...` viram nulo), cnae_id, serie (só `9528`). A descrição da classe fica em `dim_vertical` |
| silver.fato_macro | indicador + data | indicador (`selic`, `cambio`, `ipca`), valor (numeric) |

Cada tabela silver guarda `bronze_id` de origem para rastreabilidade.

### 4.3 Gold

| Tabela | Perguntas do PRD que responde | Grão |
| --- | --- | --- |
| gold.indicadores_municipio | 1 a 5 | município |
| gold.contexto_macro | 6, 7, 8 e 10 | mês |
| gold.ranking_expansao | 9 | vertical + município |
| gold.criterios_vertical | 9 (a explicação de como o ranking foi calculado) | vertical + critério |

`gold.indicadores_municipio`: municipio_id, municipio, uf, regiao, populacao, ano_populacao, pib_mil_reais, ano_pib, populacao_pib, populacao_pib_interpolada, pib_per_capita, pib_per_capita_media_uf, crescimento_estrutural_aa, crescimento_recente_aa, atualizado_em.

`gold.contexto_macro`: mes, selic_meta, selic_var_12m (pontos percentuais), cambio_medio, cambio_var_12m_pct, ipca_mensal, ipca_12m, sinal_momento (`favoravel`, `atencao` ou `cautela`), atualizado_em.

`gold.criterios_vertical`: vertical_id, criterio (`populacao`, `renda`, `crescimento_estrutural`, `crescimento_recente`, `concorrencia`), peso_pct, sentido (`maior_melhor` ou `menor_melhor`), justificativa. Os pesos de cada vertical somam 100. É a única fonte dos pesos: a transformação lê daqui, e a tela também.

`gold.ranking_expansao`: vertical_id, municipio_id, e para cada um dos cinco critérios o valor bruto (`valor_<criterio>`) e a nota de 0 a 100 (`nota_<criterio>`), mais nota_final, posicao_brasil, posicao_uf, atualizado_em. Só entram as cidades elegíveis da vertical. Com o porte mínimo de 50 mil habitantes são cerca de 700 cidades por vertical, e a tabela fica abaixo de 5.000 linhas.

A concorrência por vertical fica só no ranking (`valor_concorrencia`, em unidades por 100 mil habitantes). Ela não entra em `indicadores_municipio`, que é igual para todas as verticais.

### 4.4 Operação (fora das camadas de dados)

Schema `ops`, separado de bronze, silver e gold e não exposto na API pública do Supabase.

| Tabela | Grão | Colunas |
|---|---|---|
| ops.log_execucoes | uma linha por execução de workflow | id, executado_em, workflow (ex.: `ping_diario`), status (`sucesso` ou `erro`), mensagem, n8n_execution_id |

Limite: se o banco estiver fora do ar, o próprio registro de falha não consegue ser gravado nele. Nesse caso a execução fica com erro no histórico do n8n.

### 4.5 Mudanças de modelo ainda não escritas em SQL

Os arquivos de `sql/` e o banco no Supabase ainda refletem o modelo anterior. Falta:

- Criar `silver.dim_vertical`, `gold.criterios_vertical` e `gold.ranking_expansao`.
- Em `silver.fato_unidades_locais`: remover `cnae_descricao`.
- Em `gold.indicadores_municipio`: adicionar `pib_per_capita_media_uf`.
- Em `gold.contexto_macro`: adicionar `selic_var_12m`, `cambio_var_12m_pct` e `sinal_momento`.

As tabelas estão vazias, então a mudança não envolve migração de dados.

## 5. Regras de transformação

### 5.1 Bronze para silver

1. Achatar o JSON aninhado do IBGE: uma linha por localidade + período + valor.
2. Converter tipos: períodos para data/ano, valores para número.
3. Trocar `"-"`, `"..."`, `"X"` e vazio por nulo.
4. Padronizar códigos: município com 7 dígitos, UF com 2, região com 1.
5. Remover duplicados mantendo a ingestão mais recente. Município novo sem dado (Boa Esperança do Norte-MT) permanece na dimensão, com fatos nulos.
6. Datas do BCB (`dd/MM/aaaa`) convertidas para `date`; valor para `numeric`.

### 5.2 Silver para gold

1. PIB per capita = `pib_mil_reais * 1000 / populacao`, no ano de PIB mais recente (2023). Como não existe estimativa de população para 2023, a população desse ano é a média geométrica entre o Censo 2022 e a estimativa de 2024. A coluna `populacao_pib_interpolada` marca o caso, para o valor não ser confundido com estimativa oficial do IBGE.
2. `pib_per_capita_media_uf`: PIB somado da UF dividido pela população somada da UF, no mesmo ano. Serve à pergunta 4 do PRD.
3. Crescimento em duas janelas, guardadas em colunas separadas:
   - `crescimento_estrutural_aa`: Censo 2010 → Censo 2022 (12 anos, contagem real, limites compatibilizados), direto da tabela 4709 / variável 10605.
   - `crescimento_recente_aa`: taxa anual composta entre o Censo 2022 e a estimativa mais recente (baseada em estimativa do IBGE).
   - Nunca calcular crescimento atravessando a mudança de base das estimativas (de 2021 ou antes para 2024 ou depois): isso gera crescimento negativo e extremos irreais (mediana de -0,28% ao ano contra +0,72% a partir do Censo).
   - As duas janelas entram no ranking como critérios separados, cada uma com o próprio peso.
4. Contexto macro: último valor do mês para a Selic, média mensal para o câmbio, IPCA já mensal e acumulado de 12 meses. Variações de 12 meses comparam o mês com o mesmo mês do ano anterior.
5. Sinal de momento `[PROPOSTA]`: conta quantas condições valem no mês: `selic_var_12m > 0`, `ipca_12m > 4,5` e `cambio_var_12m_pct > 10`. Zero: `favoravel`. Uma: `atencao`. Duas ou três: `cautela`.
6. Ranking por vertical `[PROPOSTA]`, calculado sobre o Brasil inteiro:
   1. Elegíveis: municípios com `populacao >= populacao_minima` da vertical e com valor em todos os critérios.
   2. Concorrência: `unidades * 100000 / populacao`, com as unidades do ano mais recente do CEMPRE e a classe da vertical.
   3. Renda: PIB per capita limitado ao percentil 95 dos elegíveis (a cauda chega a R$ 700 mil contra mediana de R$ 29 mil).
   4. Nota de cada critério: posição percentual entre os elegíveis, de 0 a 100 (`percent_rank`). Na concorrência, a escala é invertida.
   5. Nota final: soma de nota × peso, com os pesos lidos de `gold.criterios_vertical`.
   6. `posicao_brasil` e `posicao_uf` pela nota final, com desempate pela população.
7. Como as notas são relativas aos elegíveis da própria vertical, o crescimento já é comparado entre cidades de porte parecido, e não com o Brasil inteiro (a faixa de 100 a 500 mil habitantes cresce quase o dobro da mediana nacional).

### 5.3 O que a tela calcula

A tela não transforma dado. Ela filtra `gold.ranking_expansao` pela vertical e pelo recorte (Brasil, região ou estado), mostra as 5 primeiras cidades e monta a frase de justificativa a partir das notas e dos valores já gravados.

## 6. Carga de dados novos (incremental)

Regra central: nunca rebaixar todo o histórico a cada semana. A carga completa ocupa cerca de 3,6 MB na bronze, e repetida toda semana esgotaria o limite de 500 MB do plano gratuito em cerca de 2 anos. A atualização busca só os períodos novos.

Workflows no n8n (VPS própria, fuso America/Sao_Paulo):

| Workflow | Frequência | Estado |
| --- | --- | --- |
| radar-expansao-ping-registrado | Diário, 06:05 | Publicado. Consulta o banco para evitar a pausa e grava `sucesso` ou `erro` em `ops.log_execucoes` |
| radar-expansao-ping-diario | Diário, 06:00 | Publicado, mas redundante: é a versão anterior, sem registro. Deve ser desativado |
| radar-expansao-atualizacao-semanal | Semanal, segunda-feira às 06:30 `[PROPOSTA]` | A construir |

Passos da atualização semanal:

1. Consulta o último período salvo em cada fato (`max(ano)`, `max(data)`).
2. Consulta as APIs por períodos posteriores a esse.
3. Se houver novidade: ingere na bronze, reprocessa silver e gold.
4. Sem novidade: encerra.
5. Em qualquer caso, registra o resultado em `ops.log_execucoes`.

## 7. Stack

| Camada | Tecnologia |
| --- | --- |
| Linguagem | Python 3.11+, gerenciado com uv |
| Ingestão | requests |
| Transformação | pandas, SQL |
| Cliente Postgres | psycopg 3 |
| Banco | PostgreSQL 17 no Supabase, plano gratuito (schemas bronze, silver, gold e ops). Conexão pelo session pooler, com SSL e o certificado do Supabase |
| Automação | n8n em VPS própria, com o nó Postgres (o nó Supabase não acessa schemas fora da API pública) |
| Dashboard | Streamlit (Streamlit Cloud), exigência do desafio |
| Versionamento | Git e GitHub (repositório privado) |

## 8. Como rodar

```bash
# 1. Ambiente (o python não está no PATH, usa-se uv)
uv venv
uv pip install -r requirements.txt

# 2. Configuração
cp .env.example .env            # preencher DATABASE_URL (session pooler do Supabase)

# 3. Banco (uma vez, idempotente): aplicar em ordem no SQL Editor do Supabase ou com psql
#    sql/01_schemas_bronze.sql, sql/02_silver.sql, sql/03_gold.sql, sql/04_ops.sql

# 4. Pipeline  (comandos a confirmar quando o código existir)
uv run python -m src.ingestao.<modulo>
uv run python -m src.transformacao.<modulo>

# 5. Dashboard
uv run streamlit run src/app/main.py
```

Observação de ambiente: em máquinas Windows com o Controle de Aplicativo Inteligente ativo, o Python da `.venv` e as DLLs do `psycopg` são bloqueados (os error 4551).

## 9. Hospedagem e capacidade

Situação do Supabase em 13/12/2026: 11 MB usados de 500 MB, as 14 tabelas criadas e vazias (exceto `ops.log_execucoes`), e nenhuma pausa por inatividade desde 19/11/2026.

Estimativa para o escopo de seis verticais: o CEMPRE passa a ter cerca de 100 mil linhas (6 classes × 3 anos × 5.571 municípios), contra 211.660 do teste abaixo, que carregou duas classes desde 2006. O banco completo deve ficar perto de 57 MB.

Medido em carga completa de teste em Postgres local (script `exploracao/teste_carga.py`): população 2001 a 2026, Censo, PIB 2002 a 2023, CEMPRE das classes de farmácia e academia de 2006 a 2024, Selic e câmbio desde 1999 e IPCA.

| Item | Medida |
| --- | --- |
| Tamanho do banco | 77,9 MB de 500 MB (16%) |
| Bronze | 245 chamadas do IBGE (15,4 MB de JSON, 3,2 MB em `jsonb`) e 6 do BCB |
| Maior tabela | `silver.fato_unidades_locais`, 211.660 linhas, 38,7 MB |
| Tempo da carga completa | 303 s (o CEMPRE leva 198 s) |
| Rastreabilidade | Nenhum `bronze_id` órfão nas fatos |

Pontos de atenção:

- `fato_unidades_locais` repetia a descrição do CNAE em cada linha. No modelo novo a descrição fica em `dim_vertical`.
- O plano gratuito pausa projetos após cerca de 1 semana sem atividade. O ping diário do n8n existe para evitar isso, mas a eficácia só se confirma com o tempo.
- A conexão direta do plano gratuito usa IPv6. O n8n e o Streamlit Cloud devem usar o session pooler.
- O pipeline definitivo precisa ser idempotente. O script de teste não é: rodar duas vezes duplicaria a bronze e quebraria a chave da silver.
- RLS está desativado nas tabelas das camadas. Os schemas `bronze`, `silver`, `gold` e `ops` não estão expostos na API pública, e `anon` e `authenticated` não têm acesso a eles (verificado). Ativar RLS é defesa extra, pendente de decisão.
