# Prompt 02 — Ingestão Camada Bronze (APIs IBGE e Banco Central)

## Etapa
Etapas 2 e 3 — Exploração das APIs e construção da camada Bronze.

## Prompt Utilizado
> Seguindo o `spec.md` e o `agents.md`, crie os scripts SQL DDL para o schema `bronze` no Supabase e implemente os coletores Python (`src/ingestao/ibge_client.py`, `src/ingestao/bcb_client.py` e `src/ingestao/run_bronze.py`) usando `requests`. Divida as chamadas do IBGE por UF e por ano para não estourar o limite da API, respeite o limite de datas do BCB, adicione retry com backoff e salve o JSON intacto em colunas `jsonb` com rastreabilidade completa (fonte, endpoint, parâmetros, hash e timestamp).

## O Que a IA Entregou
- Script `sql/01_create_schemas_bronze.sql` criando os schemas `bronze`, `silver` e `gold` e as tabelas `bronze.ibge_localidades`, `bronze.ibge_agregados` e `bronze.bcb_series` com índices e `payload_hash`.
- Coletor IBGE com descoberta dinâmica de períodos (`/periodos`), paginação por UF × ano para população (`6579/9324`) e PIB (`5938/37`), e coleta em blocos anuais para IPCA (`7060/63`).
- Coletor BCB com fatiamento automático em janelas anuais (abaixo do limite de 10 anos da API SGS) para Selic (`432`) e Dólar (`10813`).
- Modo `--incremental` para reutilização direta pelo workflow do n8n.

## Ajustes e Decisões Humanas
- Incluída deduplicação por `payload_hash` (SHA-256) na inserção da Bronze para garantir que reexecuções no mesmo dia não dupliquem registros idênticos, mantendo o histórico imutável quando houver atualização real nas APIs.
- Adicionado controle de pausa entre lotes (`IBGE_REQUEST_DELAY`) configurável via `.env` para evitar instabilidades em horários de pico na API do IBGE.
