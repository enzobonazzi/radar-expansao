# Regras da Casa para IA (`agents.md`) — Radar de Expansão

Este arquivo define como qualquer assistente de IA (Gemini, Claude, Cursor, Copilot etc.) deve operar neste repositório.

## 1. Leitura Obrigatória Antes de Agir

Antes de escrever código, alterar SQL ou criar novas features, a IA **sempre deve**:
1. Ler o `prd.md` para confirmar se a mudança atende às perguntas de negócio e critérios do cliente **PetViva (Rede de Pet Shops)**.
2. Ler o `spec.md` para respeitar contratos de API, schemas (`bronze`, `silver`, `gold`) e regras de transformação.
3. Registrar prompts relevantes na pasta `prompts/` quando concluir uma etapa importante.

## 2. Estrutura de Pastas e Responsabilidades

```text
radar-expansao/
├── README.md              # Visão geral, arquitetura, prints, link do app e uso de IA
├── prd.md                 # Requisitos de negócio, cliente e fórmula do ranking
├── spec.md                # Arquitetura técnica, endpoints, DDL e regras de transformação
├── agents.md              # Este manual de regras para IA
├── prompts/               # Registro auditável dos prompts usados em cada etapa
├── sql/                   # Scripts DDL idempotentes para criação dos schemas no Supabase
├── src/
│   ├── config.py          # Carregamento seguro de variáveis de ambiente e constantes
│   ├── db.py              # Engine SQLAlchemy e helpers de leitura/escrita no PostgreSQL
│   ├── ingestao/          # Coleta das APIs IBGE e BCB -> escrita bruta na BRONZE
│   ├── transformacao/     # Limpeza (Bronze -> Silver) e métricas/ranking (Silver -> Gold)
│   ├── run_pipeline.py    # CLI principal para executar o pipeline completo ou parcial
│   └── app/
│       └── app.py         # Dashboard executivo em Streamlit (lê exclusivamente da GOLD)
├── n8n/                   # Workflow exportado (.json) para automação semanal
├── tests/                 # Testes unitários das regras de limpeza e scoring
├── requirements.txt       # Dependências Python com versões compatíveis
├── .env.example           # Modelo de variáveis de ambiente (sem segredos reais)
└── .gitignore             # Proteção contra versionamento de .env, cache e arquivos locais
```

## 3. Convenções de Nomes

- **Schemas:** sempre em `snake_case` minúsculo (`bronze`, `silver`, `gold`).
- **Tabelas:**
  - Bronze: `<fonte>_<recurso>` (ex.: `bronze.ibge_agregados`, `bronze.bcb_series`).
  - Silver: prefixo `dim_` para dimensões e `fato_` para fatos (ex.: `silver.dim_municipio`, `silver.fato_indicadores_municipais`).
  - Gold: nomes orientados ao negócio sem prefixo técnico (ex.: `gold.indicadores_municipio`, `gold.ranking_expansao`, `gold.contexto_macro`).
- **Colunas:** `snake_case` em português claro, com sufixo de unidade quando aplicável (`_pct`, `_reais`, `_mil_reais`, `_brl`, `_pp`, `_id`, `_em`).
- **Arquivos e Funções Python:** `snake_case` (ex.: `ibge_client.py`, `parse_ibge_valor()`), com *type hints* e docstrings objetivas.

## 4. O Que a IA SEMPRE Deve Fazer

- Manter a separação estrita das 3 camadas:
  - **Bronze** recebe o JSON bruto sem alterações.
  - **Silver** limpa, tipa, padroniza e deduplica.
  - **Gold** agrega e calcula o ranking/contexto macro.
- Dividir chamadas grandes do IBGE em lotes (UF × ano) e respeitar o limite de 10 anos do BCB.
- Tratar valores ausentes do IBGE (`"-"`, `"..."`, `".."`, `"X"`) convertendo para `None`/`NULL`.
- Garantir idempotência nas cargas (`ON CONFLICT DO UPDATE` na Silver/Gold e deduplicação por hash na Bronze).
- Ler exclusivamente da camada `gold` no dashboard Streamlit.
- Atualizar `spec.md` e `prd.md` sempre que uma regra de negócio, peso do ranking ou coluna de tabela for alterada.
- Escrever testes unitários para toda lógica de parsing, normalização e cálculo de score.

## 5. O Que a IA NUNCA Deve Fazer

- **NUNCA** colocar senhas, chaves de API, `DATABASE_URL` real ou tokens em código, SQL, JSON do n8n ou arquivos Markdown.
- **NUNCA** apagar ou truncar dados históricos da camada `bronze` (`DROP`/`TRUNCATE`/`DELETE` sem solicitação explícita).
- **NUNCA** transformar dados antes de gravá-los na `bronze`.
- **NUNCA** fazer uma única requisição pedindo todos os 5.570 municípios e múltiplos anos ao IBGE.
- **NUNCA** criar tabelas na `gold` que não respondam a uma pergunta documentada no `prd.md`.
- **NUNCA** subir o arquivo `.env` no Git.

## 6. Padrão de Mensagens de Commit (Conventional Commits)

Use commits pequenos, frequentes e descritivos em português ou inglês consistente:

- `docs:` criação ou atualização de documentação (`prd.md`, `spec.md`, `agents.md`, `README.md`, `prompts/`).
- `feat:` nova funcionalidade (ingestão, transformação, tabela gold, dashboard, workflow n8n).
- `fix:` correção de bug ou tratamento de erro de API/dados.
- `test:` adição ou ajuste de testes automatizados.
- `chore:` configuração de ambiente, dependências, `.gitignore`, `.env.example`.

Exemplos:
- `docs: adiciona prd, spec e agents para o Radar de Expansao PetViva`
- `feat(ingestao): implementa coleta em lotes das APIs IBGE e BCB na camada bronze`
- `feat(transformacao): cria modelo estrela na silver e ranking ponderado na gold`
- `feat(app): implementa dashboard executivo Streamlit com filtros e semaforo macro`
