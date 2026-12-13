# Spec: Radar de Expansão

> Status: atualizado em 13/12/2026 para o escopo de seis verticais do [prd.md](prd.md).
> O modelo descrito aqui está escrito em `sql/` e aplicado no Supabase desde 13/12/2026.
> Qualquer mudança no modelo de dados ou nas regras deste documento deve ser feita aqui antes do código.
> O progresso geral está em [PROGRESSO.md](PROGRESSO.md).

## 1. Arquitetura

```text
 IBGE (localidades, agregados)        BCB (SGS 432, 10813)
            │                                  │
            └──────────────┬───────────────────┘
                           │  quem busca e grava o JSON bruto:
                           │   - carga inicial: Python (src/ingestao)
                           │   - atualização semanal: n8n (HTTP Request + Postgres)
                           ▼
        ┌──────────────────────────────────────────┐
        │ Postgres (Supabase)                      │
        │  bronze  → JSON bruto (jsonb) + metadados │
        │     │  silver.atualizar()   (SQL)         │
        │  silver  → modelo estrela (dim_ / fato_)  │
        │     │  gold.atualizar()     (SQL)         │
        │  gold    → tabelas por pergunta do PRD    │
        │  ops     → registro das execuções         │
        └──────────────────────────────────────────┘
                                             │
                                             ▼
                                   src/app (Streamlit Cloud):
                                   vertical + recorte → até 5 cidades
```

Divisão de responsabilidades:

- **Buscar e gravar na bronze** é feito por dois caminhos: o Python, na carga inicial de todo o histórico, e o n8n, na atualização semanal dos períodos novos. Os dois gravam no mesmo formato e com a mesma chave de lote.
- **Transformar** é feito só no banco, por funções SQL. O Python e o n8n chamam as mesmas funções, então a regra de negócio existe num lugar só.
- **Apresentar** é feito pelo Streamlit, que só lê a gold.

Por que assim: o n8n roda numa VPS sem Python. Com a transformação em SQL, ele atualiza as três camadas usando só o acesso ao banco que já tem, sem servidor extra e sem duplicar a regra de transformação.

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
| Renda, Censo 2022 | `/api/v3/agregados/10295/periodos/2022/variaveis/13431?localidades=N6[N3[{uf}]]&classificacao=2[6794]\|86[95251]\|58[95253]` | Rendimento nominal médio mensal domiciliar per capita, em R$. A classificação pede os totais de sexo, cor ou raça e idade, e é obrigatória. Cobre 5.570 municípios, sem ausentes. A variável 13534 traz a mediana (não carregada) |
| Renda, Censo 2010 | `/api/v3/agregados/3578/periodos/2010/variaveis/2012?localidades=N6[N3[{uf}]]&classificacao=1[6795]\|386[9680]` | A mesma medida no Censo anterior, em valores de 2010. A classificação pede os totais de situação do domicílio e de classe de rendimento. Cobre 5.565 municípios: os criados depois de 2010 não têm o dado. Só referência, fora da nota |
| IPCA mensal (Brasil) | `/api/v3/agregados/1737/periodos/{periodos}/variaveis/63?localidades=N1[all]` | Série histórica, desde dez/1979. Carregada de jan/2000 em diante, para acompanhar a Selic e o câmbio. A tabela 7060, usada antes, só começa em jan/2020, e os valores das duas coincidem |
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
- Timeout explícito, `try/except`, até 3 tentativas com espera crescente (`REQUEST_TIMEOUT_SECONDS` e `MAX_RETRIES` no `.env`).
- Falha em um lote não derruba os demais: a carga segue, lista as falhas no fim e registra o resultado em `ops.log_execucoes`. Rodar de novo busca só os lotes que faltaram.
- Cada lote tem uma chave (`chave_lote`, seção 4.1). O lote que já está na bronze é pulado sem chamar a API.
- Séries do BCB: janelas de no máximo 10 anos por chamada, a partir de 2000 (2000 a 2009, 2010 a 2019 e 2020 até o dia da carga).
- A API do BCB tem períodos de instabilidade: em 13/12/2026 as consultas por intervalo de datas devolveram HTTP 502 e 503 por vários minutos, enquanto a consulta dos últimos valores respondia.

## 4. Modelo de dados

### 4.1 Bronze

Uma tabela por fonte, dado exatamente como veio. Uma linha por lote, isto é, por chamada à API.

`bronze.ibge_raw` e `bronze.bcb_raw`

| Coluna | Tipo | Descrição |
| --- | --- | --- |
| id | bigserial PK | Identificador |
| fonte | text | `IBGE` ou `BCB` |
| conjunto | text | O que o lote contém (lista abaixo). É por ele que a transformação escolhe as linhas |
| chave_lote | text, única | Identidade do lote. Impede gravar o mesmo pedido duas vezes |
| endpoint | text | URL chamada, sem a query string |
| parametros | jsonb | Query string enviada (localidades, classificação, datas) |
| resposta | jsonb | JSON original, sem transformação |
| ingerido_em | timestamptz | Data e hora da ingestão (default `now()`) |

Conjuntos e formato da chave:

| Conjunto | Origem | `chave_lote` |
| --- | --- | --- |
| `localidades_estados`, `localidades_municipios` | IBGE localidades | `<conjunto>\|<AAAA-MM>` (permite uma consulta nova por mês) |
| `populacao_estimada` | 6579 / 9324 | `<conjunto>\|<localidades>\|<períodos separados por \|>` |
| `populacao_censo`, `area_censo` | 4714 / 93 e 6318 | idem |
| `crescimento_censo` | 4709 / 10605 | idem |
| `pib` | 5938 / 37 | idem |
| `renda_censo` | 10295 / 13431 | idem, com `\|<classificação>` no fim |
| `renda_censo_2010` | 3578 / 2012 | idem, com `\|<classificação>` no fim |
| `ipca` | 1737 / 63 | idem. O lote antigo da 7060 continua na bronze, com a classificação no fim da chave |
| `unidades_locais` | 9528 / 706 | idem, com `\|<classificação>` no fim |
| `selic`, `cambio` | SGS 432 e 10813 | `<conjunto>\|<data inicial>\|<data final>`, datas em `AAAA-MM-DD` |

Exemplo: `pib|N6[N3[31]]|2002|2003|...|2023` na carga inicial e `pib|N6[N3[31]]|2024` quando o n8n buscar só o ano novo.

Antes de gravar, quem grava chama `bronze.resposta_valida(conjunto, resposta, endpoint, parametros)`, definida em `sql/01_schemas_bronze.sql`. Ela sempre devolve verdadeiro ou falso. Recusa resposta que não seja uma lista, lista vazia e série do BCB com algum item sem `data` ou `valor`. Nos agregados do IBGE, a cobertura é conferida série por série: toda série precisa ter localidade e todos os períodos pedidos no endpoint (`.../periodos/2022|2023/variaveis/...`), então uma série completa não encobre outra incompleta. E toda categoria pedida em `parametros.classificacao` (as classes do CNAE, no CEMPRE) precisa aparecer em algum resultado. Um valor ausente legítimo (`-`, `...`) continua aceito, porque a chave do período vem na resposta. Sem isso, um HTTP 200 com lista vazia ocuparia a chave do lote e o período nunca mais seria buscado. A função não olha os valores, e o que é aceito é gravado sem mudança. O lote recusado conta como falha e é buscado de novo na execução seguinte.

Quem grava usa `insert ... on conflict (chave_lote) do nothing`. Um período pode aparecer em mais de um lote (por exemplo, numa nova carga completa): a silver fica com o valor do lote ingerido por último.

### 4.2 Silver (modelo estrela)

Dimensões

| Tabela | Chave | Colunas principais |
| --- | --- | --- |
| silver.dim_regiao | regiao_id | nome, sigla |
| silver.dim_estado | uf_id | sigla, nome, regiao_id |
| silver.dim_municipio | municipio_id (7 dígitos IBGE) | nome, uf_id, area_km2 (Censo 2022) |
| silver.dim_calendario | data | ano, mes, trimestre |
| silver.dim_vertical | vertical_id (texto, ex.: `farmacia`) | nome, cnae_id, cnae_codigo, cnae_descricao, concorrencia_precisao (`exata` ou `aproximada`), populacao_minima, observacao, leitura_momento (texto: o que juros, inflação e dólar significam para o ramo) |

Fatos

| Tabela | Grão | Colunas principais |
| --- | --- | --- |
| silver.fato_populacao | município + ano + origem | populacao (integer, nulo se ausente), origem (`estimativa` ou `censo`). A origem é necessária porque 2022 é Censo e as estimativas mudam de base entre 2021 e 2024 |
| silver.fato_pib | município + ano | pib_mil_reais (numeric, nulo se ausente) |
| silver.fato_crescimento_censo | município + ano_final (2022) | taxa_aa_pct (taxa geométrica anual Censo 2010 a 2022, agregado 4709 / 10605) |
| silver.fato_renda_censo | município + ano (2010 ou 2022) | renda_domiciliar_per_capita (R$ por mês, em valores da época. Agregados 10295 / 13431 e 3578 / 2012) |
| silver.fato_unidades_locais | município + ano + cnae | unidades (integer: `-` vira 0, `X` e `...` viram nulo), cnae_id, serie (só `9528`). A descrição da classe fica em `dim_vertical` |
| silver.fato_macro | indicador + data | indicador (`selic`, `cambio`, `ipca`), valor (numeric) |

Cada fato da silver guarda o `bronze_id` de origem, para rastreabilidade. As dimensões não guardam: vêm do lote de localidades mais recente.

### 4.3 Gold

| Tabela | Perguntas do PRD que responde | Grão |
| --- | --- | --- |
| gold.indicadores_municipio | 1 a 5 | município |
| gold.contexto_macro | 6, 7, 8 e 10 | mês |
| gold.ranking_expansao | 9 | vertical + município |
| gold.criterios_vertical | 9 (a explicação de como o ranking foi calculado) | vertical + critério |
| gold.verticais (visão) | 9 (os ramos que a tela oferece) | vertical |

`gold.indicadores_municipio`: municipio_id, municipio, uf, regiao, populacao, ano_populacao, pib_mil_reais, ano_pib, populacao_pib, populacao_pib_interpolada, pib_per_capita, pib_per_capita_media_uf, crescimento_estrutural_aa, crescimento_recente_aa, renda_domiciliar_per_capita, ano_renda, oscilacao_pib, renda_anterior, ano_renda_anterior, renda_variacao_nominal_pct, inflacao_entre_censos_pct, renda_variacao_real_pct, atualizado_em.

`gold.contexto_macro`: mes, selic_meta, selic_var_12m (pontos percentuais), cambio_medio, cambio_var_12m_pct, ipca_mensal, ipca_12m, sinal_momento (`favoravel`, `atencao` ou `cautela`), atualizado_em.

`gold.criterios_vertical`: vertical_id, criterio (`populacao`, `renda`, `crescimento_estrutural`, `crescimento_recente`, `estabilidade_economica`, `concorrencia`, `ritmo_abertura`), peso_pct, sentido (`maior_melhor` ou `menor_melhor`), justificativa. Os pesos de cada vertical somam 100. É a única fonte dos pesos: a transformação lê daqui, e a tela também.

`gold.ranking_expansao`: vertical_id, municipio_id, e para cada um dos sete critérios o valor bruto (`valor_<criterio>`) e a nota de 0 a 100 (`nota_<criterio>`), mais unidades_atual, unidades_inicio, ano_unidades_atual e ano_unidades_inicio (para a tela dizer quantas unidades a cidade tinha e tem), nota_final, posicao_brasil, posicao_uf, atualizado_em. Só entram as cidades elegíveis da vertical. Com o porte mínimo de 50 mil habitantes são cerca de 700 cidades por vertical, e a tabela fica abaixo de 5.000 linhas.

`gold.verticais` é uma visão de `silver.dim_vertical` (nome, classe do CNAE, precisão da concorrência, porte mínimo, observação e leitura do momento). Existe para a tela ler só a gold.

A concorrência e o ritmo de abertura por vertical ficam só no ranking (`valor_concorrencia` e `valor_ritmo_abertura`, em unidades por 100 mil habitantes). Eles não entram em `indicadores_municipio`, que é igual para todas as verticais.

### 4.4 Operação (fora das camadas de dados)

Schema `ops`, separado de bronze, silver e gold e não exposto na API pública do Supabase.

| Tabela | Grão | Colunas |
|---|---|---|
| ops.log_execucoes | uma linha por execução de workflow | id, executado_em, workflow (ex.: `ping_diario`), status (`sucesso` ou `erro`), mensagem, n8n_execution_id |

Limite: se o banco estiver fora do ar, o próprio registro de falha não consegue ser gravado nele. Nesse caso a execução fica com erro no histórico do n8n.

### 4.5 Dados de configuração

`silver.dim_vertical` e `gold.criterios_vertical` não vêm de API. São carregadas por [sql/05_verticais.sql](sql/05_verticais.sql), com os valores do PRD. O arquivo é idempotente (atualiza as linhas existentes) e termina com uma trava: falha se os pesos de alguma vertical não somarem 100 ou se faltar algum dos sete critérios.

Para mudar um peso, altera-se o PRD e esse arquivo no mesmo commit, e roda-se o arquivo de novo.

## 5. Regras de transformação

A transformação é SQL dentro do banco, versionada em `sql/`. São duas funções:

- `silver.atualizar()` ([sql/06_silver_atualizar.sql](sql/06_silver_atualizar.sql)): lê a bronze inteira e refaz as dimensões e os fatos, com `insert ... on conflict do update`, regravando só as linhas cujo valor ou `bronze_id` mudou.
- `gold.atualizar()` ([sql/07_gold_atualizar.sql](sql/07_gold_atualizar.sql)): lê a silver, apaga e refaz `indicadores_municipio`, `contexto_macro` e `ranking_expansao`. Não toca em `criterios_vertical`, que é a entrada dos pesos.

As duas são idempotentes e devolvem um JSON com a contagem de linhas de cada tabela. Reprocessar tudo a cada execução é viável porque a bronze é pequena: em 13/12/2026 as duas juntas levaram de 9 a 14 segundos. O Python (`src/transformacao/atualizar.py`) e o n8n apenas chamam as funções.

Duas funções de apoio ficam no mesmo arquivo da silver: `silver.para_numero(texto)`, que converte o texto da API e devolve nulo para `-`, `...`, `X` e vazio, e `silver.achatar_ibge(conjunto)`, que devolve uma linha por localidade, período e valor. A segunda é `plpgsql` de propósito: como função SQL simples, o Postgres a fundia com a consulta de quem chamava, cada linha carregava o JSON inteiro da resposta até a ordenação, e a carga do CEMPRE estourou o espaço temporário do banco.

### 5.1 Bronze para silver

1. Achatar o JSON aninhado do IBGE: uma linha por localidade + período + valor.
2. Converter tipos: períodos para data/ano, valores para número.
3. Trocar `"-"`, `"..."`, `"X"` e vazio por nulo.
4. Padronizar códigos: município com 7 dígitos, UF com 2, região com 1.
5. Remover duplicados mantendo a ingestão mais recente. Município novo sem dado (Boa Esperança do Norte-MT) permanece na dimensão, com fatos nulos.
6. Datas do BCB (`dd/MM/aaaa`) convertidas para `date`; valor para `numeric`.

### 5.2 Silver para gold

0. Ano de referência: população estimada, PIB, renda do Censo e unidades locais usam o ano mais recente em que **todas as UFs** têm dado. Nas unidades locais a exigência é maior: todas as UFs em todas as classes das verticais, para um ano novo não entrar com uma vertical inteira faltando. Se só houver um ano de unidades, o ritmo de abertura é zero para todas as cidades e não muda a ordem do ranking. Se a atualização trouxer um ano novo para parte das UFs (uma falhou, ou o IBGE publicou aos poucos), a gold continua no ano anterior, que está completo. Sem isso, o ano máximo global tiraria do ranking as UFs atrasadas e mudaria a nota de todas as outras. Município sem dado no ano de referência fica sem o indicador, e não recebe o de um ano anterior (a renda de 2022 não é trocada pela de 2010). `gold.atualizar()` devolve os anos usados em `anos_referencia`.
1. PIB per capita = `pib_mil_reais * 1000 / populacao`, no ano de PIB mais recente (2023). Como não existe estimativa de população para 2023, a população desse ano é a média geométrica entre o Censo 2022 e a estimativa de 2024. A coluna `populacao_pib_interpolada` marca o caso, para o valor não ser confundido com estimativa oficial do IBGE.
2. `pib_per_capita_media_uf`: PIB somado da UF dividido pela população somada da UF, no mesmo ano. Serve à pergunta 4 do PRD.
3. Crescimento em duas janelas, guardadas em colunas separadas:
   - `crescimento_estrutural_aa`: Censo 2010 → Censo 2022 (12 anos, contagem real, limites compatibilizados), direto da tabela 4709 / variável 10605.
   - `crescimento_recente_aa`: taxa anual composta entre o Censo 2022 e a estimativa mais recente (baseada em estimativa do IBGE).
   - Nunca calcular crescimento atravessando a mudança de base das estimativas (de 2021 ou antes para 2024 ou depois): isso gera crescimento negativo e extremos irreais (mediana de -0,28% ao ano contra +0,72% a partir do Censo).
   - As duas janelas entram no ranking como critérios separados, cada uma com o próprio peso.
4. Renda: `renda_domiciliar_per_capita` é o valor do Censo mais recente, sem cálculo. `ano_renda` guarda o ano.
   - Evolução da renda, só como referência para a tela (não entra na nota): `renda_anterior` é o valor do Censo anterior, `renda_variacao_nominal_pct` compara os dois, `inflacao_entre_censos_pct` é o IPCA acumulado de agosto do ano anterior a julho do ano mais recente (julho é o mês de referência da renda nos dois Censos, e deu 106,1% entre 2010 e 2022) e `renda_variacao_real_pct` é `(1 + nominal) / (1 + inflação) - 1`. Sem todos os meses de IPCA no intervalo, a inflação e a variação real ficam nulas.
5. Oscilação do PIB (`oscilacao_pib`): variação percentual do PIB nominal de cada ano sobre o anterior, e depois o desvio padrão amostral das 10 últimas variações (2014 a 2023). Município sem as 10 variações fica nulo.
6. Contexto macro: último valor do mês para a Selic, média mensal para o câmbio, IPCA já mensal e acumulado de 12 meses. Variações de 12 meses comparam o mês com o mesmo mês do ano anterior.
7. Sinal de momento: conta quantas condições valem no mês: `selic_var_12m > 0`, `ipca_12m > 4,5` e `cambio_var_12m_pct > 10`. Zero: `favoravel`. Uma: `atencao`. Duas ou três: `cautela`.
8. Ranking por vertical, calculado sobre o Brasil inteiro:
   1. Elegíveis: municípios com `populacao >= populacao_minima` da vertical e com valor em todos os critérios.
   2. Concorrência: `unidades * 100000 / populacao`, com as unidades do ano mais recente do CEMPRE e a classe da vertical.
   3. Ritmo de abertura: `(unidades do último ano - unidades do primeiro ano) * 100000 / populacao`, com os anos extremos do CEMPRE que cobrem todas as UFs (hoje 2022 e 2024). É a variação líquida entre dois estoques: não separa aberturas de fechamentos. É medido pela população, e não em porcentagem, porque muitas cidades não tinham unidade no primeiro ano.
   4. Renda: `renda_domiciliar_per_capita`, sem teto. O teto no percentil 95 existia para conter o PIB per capita e deixou de ser necessário.
   5. Estabilidade econômica: `oscilacao_pib`.
   6. Nota de cada critério: posição percentual entre os elegíveis, de 0 a 100 (`percent_rank`). Na estabilidade, na concorrência e no ritmo de abertura a escala é invertida: o valor menor recebe a nota maior.
   7. Nota final: soma de nota × peso, com os sete pesos lidos de `gold.criterios_vertical`.
   8. `posicao_brasil` e `posicao_uf` pela nota final, com desempate pela população.
9. Como as notas são relativas aos elegíveis da própria vertical, o crescimento já é comparado entre cidades de porte parecido, e não com o Brasil inteiro (a faixa de 100 a 500 mil habitantes cresce quase o dobro da mediana nacional).

### 5.3 O que a tela calcula

A tela não transforma dado. Ela filtra `gold.ranking_expansao` pela vertical e pelo recorte (Brasil, região ou estado), mostra as 5 primeiras cidades e monta a frase de justificativa a partir das notas e dos valores já gravados.

O que a tela decide, só para apresentar:

- **Motivos de cada cidade:** os três critérios com maior nota × peso.
- **Sem dado suficiente:** as cidades do recorte que têm o porte mínimo e ficaram fora do ranking são listadas pelo nome, com o dado que faltou (renda, crescimento, histórico do PIB ou contagem de estabelecimentos). A mensagem distingue "nenhuma cidade tem o porte mínimo" de "as que têm estão sem dado".
- **Observações:** avisos de que a cidade foge do padrão, iguais para todos os ramos. Não mudam a nota nem tiram a cidade da lista. Aparecem quando: um critério de peso 20 ou mais tem nota abaixo de 40; a estabilidade econômica ou o ritmo de abertura têm nota abaixo de 10 (as 10% piores); ou a renda real caiu entre os dois Censos. Os três limites são constantes no topo de `src/app/main.py`.
- **Sinal de momento:** o último mês que tem sinal. O mês corrente fica sem sinal até sair o IPCA. O cartão mostra os três gatilhos da regra, a leitura do ramo escolhido (`leitura_momento`, da gold) e se a inflação de 12 meses está acima ou abaixo da de três meses antes.
- **Ramo e recorte:** ficam acima das abas e valem para a tela inteira. A aba de cálculo mostra os pesos do ramo escolhido e os dos seis ramos lado a lado.
- **Consulta por cidade:** usa o recorte escolhido no topo e mostra todos os municípios dele, inclusive os abaixo do porte mínimo. São ordenações e filtros sobre `gold.indicadores_municipio` (perguntas 1 a 4) e a contagem, por região, dos municípios com PIB per capita acima da média do próprio estado (pergunta 5).
- **Rótulos:** os nomes dos critérios e os textos do sinal ficam no código da tela. Pesos, justificativas, portes e avisos vêm da gold.

## 6. Carga de dados novos (incremental)

Regra central: nunca baixar de novo todo o histórico a cada semana. A carga completa ocupa cerca de 3,5 MB na bronze, e repetida toda semana esgotaria o limite de 500 MB do plano gratuito em cerca de 2 anos. A atualização busca só os períodos novos.

A atualização é feita só pelo n8n, sem Python: ele busca nas APIs com o nó HTTP Request, grava na bronze com o nó Postgres e chama as funções de transformação.

Workflows no n8n (VPS própria, fuso America/Sao_Paulo):

| Workflow | Frequência | Estado |
| --- | --- | --- |
| radar-expansao-ping-registrado | Diário, 06:05 | Publicado. Consulta o banco para evitar a pausa e grava `sucesso` ou `erro` em `ops.log_execucoes` |
| radar-expansao-ping-diario | Diário, 06:00 | Publicado, mas redundante: é a versão anterior, sem registro. Deve ser desativado |
| radar-expansao-atualizacao-semanal | Diário às 06:30 durante o período de avaliação, para gerar uma evidência por dia. O desenho é semanal (segunda-feira às 06:30), e o nome foi mantido | Publicado em 13/12/2026, depois de uma execução manual com sucesso. Exportado em [n8n/radar-expansao-atualizacao-semanal.json](n8n/radar-expansao-atualizacao-semanal.json) |

Passos da atualização semanal:

1. Lê do banco as chaves de lote da bronze (população estimada, PIB, unidades locais e IPCA), a lista de UFs, as classes do CNAE das verticais e a última data salva da Selic e do câmbio.
2. IBGE: consulta `/api/v3/agregados/{agregado}/periodos` dos quatro agregados (6579, 5938, 9528 e 1737). Um período está coberto quando aparece na chave de algum lote daquele conjunto e daquela localidade. Para cada UF, os períodos não cobertos vão numa chamada só. Como a comparação é com a bronze, e não com a silver, um lote que falhou numa semana é buscado de novo na seguinte.
3. BCB: pede cada série da última data salva (incluída) até hoje. A data é incluída para a chamada nunca voltar vazia: na segunda-feira cedo ainda não há cotação do dia, e a API devolve erro quando o intervalo não tem valor.
4. Busca cada lote com até 3 tentativas e espera de 5 segundos, e grava o texto da resposta na bronze com `on conflict (chave_lote) do nothing`. Um lote que falha não interrompe os outros.
5. Executa `select silver.atualizar()` e `select gold.atualizar()`.
6. Registra o resultado em `ops.log_execucoes` (workflow `atualizacao_semanal`): quantos lotes pediu, quantos gravou, quantos já existiam e quais falharam. O status é `erro` se algum lote ou a transformação falhou.

Os conjuntos do Censo (população, área, crescimento e renda) e as localidades não entram na atualização semanal: só mudam com um novo Censo ou com a criação de municípios, e nesse caso roda-se a carga em Python.

Teste de idempotência em 13/12/2026: o workflow rodou três vezes no mesmo dia (execuções 95657, 95686 e 95687). A primeira gravou 2 lotes. As outras duas pediram os mesmos 2 lotes, o banco recusou pela chave de lote e nada foi gravado de novo. Depois das três, a contagem de linhas da bronze, da silver e da gold era a mesma, e nenhuma tabela tinha chave repetida.

Primeira execução (95657, manual): 2 lotes do BCB gravados, transformação concluída e registro no log, em 7 segundos. O caminho do IBGE não teve lote novo nesse dia. As URLs no formato que o workflow monta foram testadas à parte e responderam.

Cuidados:

- As URLs e a divisão por UF ficam em dois lugares, no Python e no workflow. Mudança de endpoint ou de formato da chave de lote precisa ser feita nos dois.
- A proteção contra duplicar a bronze é a chave única de `chave_lote`, no banco. Ela vale para os dois caminhos.
- Na carga inicial, a última janela do BCB termina no dia da execução. Rodar a carga em outro dia grava uma janela nova, com os mesmos dias e mais alguns. A silver não duplica, mas a bronze ganha uma linha.

## 7. Stack

| Camada | Tecnologia |
| --- | --- |
| Linguagem | Python 3.11+, gerenciado com uv |
| Carga inicial | Python com requests |
| Atualização semanal | n8n (HTTP Request e Postgres), sem Python |
| Transformação | SQL, em funções no Postgres |
| pandas | Só na exploração e, se preciso, no Streamlit |
| Cliente Postgres | psycopg 3 |
| Versões testadas | Python 3.15 local e 3.12 no Streamlit Cloud, Streamlit 1.68, PostgreSQL 17 |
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
#    todos os arquivos de sql/, de 01 a 07

# 4. Carga inicial da bronze (idempotente: pula o que já foi gravado)
uv run python -m src.ingestao.carga_inicial

# 5. Transformação: chama silver.atualizar() e gold.atualizar()
uv run python -m src.transformacao.atualizar

# 6. Dashboard
uv run streamlit run src/app/main.py
```

Observação de ambiente: em máquinas Windows com o Controle de Aplicativo Inteligente ativo, o Python da `.venv` e as DLLs do `psycopg` são bloqueados (os error 4551).

## 9. Hospedagem e capacidade

Situação do Supabase em 13/12/2026, com as três camadas carregadas: 95 MB usados de 500 MB (19%). Eram 68 MB depois da primeira transformação. A diferença veio de `silver.atualizar()`, que regravava todas as linhas a cada execução e deixava as versões antigas ocupando espaço. Desde 13/12/2026 ela só regrava a linha que mudou (`where ... is distinct from` no `on conflict`): uma execução sem dado novo altera menos de 10 linhas. O espaço já reservado é reaproveitado pelo Postgres nas próximas gravações. Nenhuma pausa por inatividade desde 19/11/2026.

| Tabela | Linhas | Tamanho |
| --- | --- | --- |
| bronze (as duas tabelas) | 228 lotes | cerca de 4 MB |
| silver.fato_populacao | 128.132 | 28 MB |
| silver.fato_pib | 122.540 | 20 MB |
| silver.fato_unidades_locais | 100.260 | 19 MB |
| silver.fato_macro | 16.934 | 3 MB |
| silver.fato_renda_censo | 11.135 | 1 MB |
| gold.indicadores_municipio | 5.571 | 1,8 MB |
| gold.ranking_expansao | 3.424 | 1,6 MB |
| gold.contexto_macro | 324 | menos de 1 MB |

Parte do tamanho de `fato_populacao` e `fato_pib` é espaço deixado por uma primeira tentativa de transformação que falhou e foi desfeita. O Postgres reaproveita esse espaço nas próximas gravações.

Rastreabilidade conferida: nenhum fato da silver aponta para um `bronze_id` que não exista. A linhagem por `bronze_id` vale para os fatos. As dimensões (região, estado, município) vêm do lote de localidades mais recente e não guardam `bronze_id`.

Exemplo de rastreio, da nota até a resposta da API. A nota de renda de São José (SC), líder em farmácias:

```sql
select i.municipio, r.valor_renda, r.nota_renda, f.bronze_id, b.chave_lote, b.endpoint, b.ingerido_em
  from gold.ranking_expansao r
  join gold.indicadores_municipio i using (municipio_id)
  join silver.fato_renda_censo f on f.municipio_id = r.municipio_id and f.ano = i.ano_renda
  join bronze.ibge_raw b on b.id = f.bronze_id
 where r.vertical_id = 'farmacia' and r.posicao_brasil = 1;
```

Em 13/12/2026 devolveu renda de R$ 2.396,69, nota 95,2, `bronze_id` 187 e o lote `renda_censo|N6[N3[42]]|2022|...`, do agregado 10295, ingerido em 13/12/2026 às 16:30.

Testes de aceite de 13/12/2026, depois da revisão em [docs/avaliacao.md](docs/avaliacao.md):

- **Atualização parcial:** numa transação desfeita no fim, foram inseridos PIB de 2024 e unidades de 2025 para 26 UFs. Os anos de referência ficaram em 2023 e 2024 e o ranking saiu idêntico ao anterior, linha por linha. Com a 27ª UF no PIB, o ano de referência passou para 2024.
- **Resposta inválida:** `bronze.resposta_valida` recusou lista vazia, objeto de erro, agregado sem séries e resposta de erro do BCB, e aceitou os dois formatos corretos. Os 228 lotes que já estavam na bronze são válidos.
- **Segunda rodada, depois de [docs/reavaliacao.md](docs/reavaliacao.md):** a validação passou a recusar os dois casos que a revisão reproduziu (item vazio, que devolvia nulo, e série sem dados, que era aceita) e o caso de dois períodos pedidos com um só devolvido. Na gold, com unidades de 2025 para as 27 UFs em só 5 das 6 classes, o ano de referência ficou em 2024 e o ranking saiu idêntico. Com a sexta classe, passou para 2025. Os 228 lotes já gravados passam na regra nova.
- **Terceira rodada, depois de [docs/terceira-revisao.md](docs/terceira-revisao.md):** a validação recusou os dois casos novos (série completa ao lado de série sem o campo `serie`, e ao lado de série com um só dos dois períodos) e um pedido de duas classes com uma só devolvida. Aceitou valores ausentes legítimos. Antes de apertar a regra, foi conferido que as 72.408 séries já gravadas têm todos os períodos pedidos, e os 228 lotes continuam válidos. Na tela, um cenário forçado (todas as cidades do Acre sem renda) listou Rio Branco pelo nome, com o dado que faltou.
- **Falha real da API:** na execução 95761 do n8n a API do Banco Central não respondeu nas três tentativas. O workflow registrou `erro` com os dois lotes na lista de falhas, e a execução seguinte (95763) passou.
- **IPCA:** `uv run python -m exploracao.comparar_ipca` compara os lotes das tabelas 7060 e 1737 na bronze. Nos 83 meses em comum (jan/2020 a nov/2026), nenhum valor difere.

A carga inicial levou cerca de 11 minutos, 8 deles no IBGE. O restante foi espera por uma instabilidade da API do BCB, que exigiu rodar a carga três vezes. Sem a instabilidade, o BCB leva segundos.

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
