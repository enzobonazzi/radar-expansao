# Prompt 03 — Transformação Camada Silver (Modelo Estrela) e Camada Gold

## Etapa
Etapas 4 e 5 — Camadas Silver e Gold.

## Prompt Utilizado
> Com base no `prd.md` e `spec.md`, crie os scripts DDL `sql/02_create_silver.sql` e `sql/03_create_gold.sql` e os módulos Python `src/transformacao/run_silver.py` e `src/transformacao/run_gold.py`. Na Silver, achate o JSON aninhado do IBGE, trate valores ausentes (`"-"`, `"..."`), padronize tipos/códigos e popule o modelo estrela (`dim_regiao`, `dim_estado`, `dim_municipio`, `dim_calendario`, `fato_indicadores_municipais`, `fato_indicadores_macro`) com referência ao `id` da Bronze. Na Gold, construa `gold.indicadores_municipio`, `gold.ranking_expansao` e `gold.contexto_macro`.

## O Que a IA Entregou
- Scripts SQL DDL idempotentes para as camadas `silver` e `gold` no Supabase.
- Transformação `Bronze → Silver` em Pandas + SQLAlchemy com limpeza robusta de strings numéricas brasileiras/IBGE, preservação do `bronze_id` para auditoria e `UPSERT` idempotente.
- Transformação `Silver → Gold` calculando PIB per capita alinhado ao ano do PIB, crescimento populacional histórico, média estadual de PIB per capita, classificação por porte, subnotas por percentil (40/30/20/10), ranking nacional/estadual e semáforo macroeconômico mensal.

## Ajustes e Decisões Humanas
- Adicionados testes unitários em `tests/test_pipeline.py` cobrindo explicitamente os valores ausentes (`"-"`, `"..."`), cálculo do IPCA acumulado em 12 meses (juros compostos, não soma simples) e soma exata dos pesos do ranking.
