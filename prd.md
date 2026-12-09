# PRD — Radar de Expansão (Rede de Pet Shops — PetViva)

## 1. Contexto e Cliente

- **Consultoria:** Bússola Pública (Inteligência de Dados Públicos)
- **Cliente:** **PetViva** — Rede nacional de pet shops com formato integrado (varejo de rações premium/super premium, farmácia veterinária, acessórios, banho & tosa e consultório clínico).
- **Escopo Geográfico:** Brasil inteiro (todos os **5.570 municípios** das 27 Unidades da Federação e 5 Grandes Regiões).
- **Sponsor / Usuário Principal:** Diretor(a) de Expansão e Equipe de Inteligência de Mercado da PetViva.

## 2. Problema de Negócio

Hoje a expansão da PetViva para novas cidades é conduzida de forma reativa e subjetiva (*"ouvi falar que a cidade está crescendo"*, *"um concorrente abriu lá"*). Isso gera três riscos diretos:

1. **Alocação ineficiente de CAPEX:** abertura de lojas em municípios com baixo poder aquisitivo ou estagnação demográfica, alongando o *payback*.
2. **Perda de oportunidades em cidades médias dinâmicas:** municípios fora das capitais com forte crescimento populacional e renda per capita elevada passam despercebidos.
3. **Timing macroeconômico cego:** decisões de abertura sem monitorar o custo de financiamento (**Selic**), pressão inflacionária sobre o consumo das famílias (**IPCA**) e impacto cambial em medicamentos, vacinas e insumos importados (**Dólar**).

## 3. Objetivo do Produto

Construir o **Radar de Expansão PetViva**, um Lakehouse automatizado (camadas **Bronze → Silver → Gold** no Supabase) alimentado por APIs oficiais do **IBGE** e do **Banco Central (SGS)**, conectado a um **dashboard executivo no Streamlit** que permita ao Diretor de Expansão identificar, em menos de 30 segundos, **quais municípios priorizar** e **se o momento macroeconômico favorece expandir agora ou ser mais seletivo**.

## 4. Perguntas de Negócio que o Produto Responde

### Sobre o Potencial dos Municípios (IBGE)
1. **Top Candidatos Nacionais e Estaduais:** Se a PetViva fosse abrir 5 a 10 novas unidades no próximo ano, quais municípios do Brasil (ou de um estado/região filtrado) oferecem o melhor equilíbrio entre demanda, renda e crescimento?
2. **Cidades Médias de Alto Potencial:** Quais cidades médias (entre **100 mil e 500 mil habitantes**) apresentam **PIB per capita acima da média estadual** e crescimento populacional positivo?
3. **Dinamismo Demográfico:** Quais municípios mais cresceram em população entre os períodos recentes disponíveis no IBGE?
4. **Concentração Regional de Renda:** Qual região do Brasil concentra mais municípios no quartil superior de PIB per capita e pontuação de expansão?

### Sobre o Cenário Macroeconômico (Banco Central e IBGE)
5. **Custo de Financiamento (Selic):** A meta da Selic subiu ou caiu nos últimos 12 meses? O crédito para abertura de lojas está mais caro ou mais barato?
6. **Impacto Cambial (Dólar):** O dólar se valorizou nos últimos 12 meses, encarecendo equipamentos de estética pet, vacinas e linhas importadas?
7. **Pressão Inflacionária (IPCA):** A inflação acumulada em 12 meses está acelerando ou desacelerando, afetando o orçamento discricionário das famílias?

### Decisão Integrada
8. **Recomendação de Timing:** Com base na combinação de Selic, Dólar e IPCA, o momento macroeconômico atual é **Favorável**, **Seletivo** ou **Cauteloso** para novas aberturas?

## 5. Critérios e Metodologia do Ranking (`gold.ranking_expansao`)

O mercado pet combina **volume de lares/tutores** com **renda discricionária** (gasto recorrente com ração premium, estética e saúde animal). Para pontuar todos os 5.570 municípios de forma auditável e transparente (escala de **0 a 100**), definimos 4 critérios normalizados via **percentil (0 a 100)** — escolha que evita que metrópoles extremas como São Paulo ou municípios com PIB distorcido por royalties/hidrelétricas esmaguem a escala dos demais:

| Critério | Peso | Fonte | Justificativa de Negócio (Pet Shop) |
| :--- | :---: | :--- | :--- |
| **PIB per Capita** (`nota_pib_per_capita`) | **40%** | IBGE (PIB / População) | Principal proxy de renda discricionária. Serviços de banho & tosa, clínica veterinária e rações super premium dependem diretamente da capacidade de gasto médio local. |
| **População Estimada** (`nota_populacao`) | **30%** | IBGE (Agregado 6579) | Mede a massa crítica de potenciais tutores e animais de estimação necessária para sustentar o faturamento mínimo de uma unidade. |
| **Crescimento Populacional (%)** (`nota_crescimento_pop`) | **20%** | IBGE (Variação histórica) | Captura cidades em expansão demográfica que atraem novas famílias jovens e oferecem menor saturação competitiva. |
| **Escala Econômica — PIB Total** (`nota_pib_total`) | **10%** | IBGE (Agregado 5938) | Reflete a maturidade do ecossistema comercial, infraestrutura logística e atração de consumidores de cidades vizinhas (polo regional). |

**Fórmula da Nota Final:**
```text
nota_final = (0.40 * nota_pib_per_capita)
           + (0.30 * nota_populacao)
           + (0.20 * nota_crescimento_pop)
           + (0.10 * nota_pib_total)
```

**Classificação Complementar:**
- **Porte do Município:** `Pequeno (< 50 mil)`, `Médio-Pequeno (50 mil – 100 mil)`, `Médio (100 mil – 500 mil)`, `Grande (> 500 mil)`.
- **Faixa de Prioridade:** `Tier 1 — Prioridade Máxima (Top 5%)`, `Tier 2 — Alto Potencial (Top 5%–15%)`, `Tier 3 — Monitorar (Top 15%–40%)`, `Tier 4 — Baixa Prioridade (Demais)`.
- **Semáforo Macroeconômico (`gold.contexto_macro`):** combina a tendência de 12 meses da Selic, do Dólar e do IPCA acumulado em 12 meses para classificar o momento como `Favorável`, `Seletivo` ou `Cauteloso`.

## 6. Escopo

### Dentro do Escopo (MVP)
- Ingestão automatizada via Python das APIs oficiais do **IBGE** (Localidades, População Estimada, PIB Municipal, IPCA) e do **Banco Central** (Selic e Dólar).
- Lakehouse no **Supabase (PostgreSQL)** com schemas `bronze`, `silver` e `gold`.
- Modelo estrela na camada `silver` (dimensões geográficas + calendário; fatos municipais e macroeconômicos).
- Três tabelas analíticas na camada `gold`: `gold.indicadores_municipio`, `gold.ranking_expansao` e `gold.contexto_macro`.
- Workflow automatizado no **n8n** com agendamento semanal e verificação incremental de novos períodos.
- Dashboard interativo em **Streamlit** pronto para deploy no Streamlit Cloud, com filtros por região, estado, porte e faixa de população.
- Documentação completa com IA (`prd.md`, `spec.md`, `agents.md`, `prompts/` e `README.md`).

### Fora do Escopo (Futuras Fases)
- Mapeamento de concorrência local (scraping de Google Maps / CNPJ de pet shops ativos por CEP).
- Dados intraurbanos por bairro ou setor censitário (análise de ponto comercial específico).
- Modelagem de DRE / fluxo de caixa projetado por loja (aluguel, folha local e reforma).
- Integração com ERP ou CRM interno da PetViva.

## 7. Critérios de Sucesso

1. **Cobertura Completa:** Todos os 5.570 municípios brasileiros ingeridos na `bronze`, normalizados na `silver` e ranqueados na `gold`.
2. **Rastreabilidade Total:** Qualquer número exibido no Streamlit pode ser rastreado até o registro bruto `jsonb` correspondente na camada `bronze` com data/hora e endpoint de origem.
3. **Resiliência de Pipeline:** Execução ponta a ponta sem falhas de timeout ou limite de volume da API do IBGE (via divisão em lotes por UF/ano) e tratamento de valores ausentes (`"-"`, `"..."`).
4. **Automação Real:** Workflow `n8n` configurado para rodar semanalmente, checar o último período salvo no Supabase e atualizar apenas dados novos.
5. **Clareza Executiva:** Dashboard Streamlit responde às 8 perguntas de negócio em até 30 segundos, com explicação transparente dos pesos e critérios do ranking.
