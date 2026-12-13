# agents.md: regras da casa para a IA

Este arquivo vale para qualquer assistente de IA que trabalhe neste repositório (Claude Code, Cursor, ChatGPT, etc.).

## Antes de qualquer tarefa

1. Ler [prd.md](prd.md), [spec.md](spec.md) e [PROGRESSO.md](PROGRESSO.md).
2. Confirmar em qual etapa e camada a tarefa se encaixa.
3. Se a tarefa contradiz o PRD ou o spec, parar e perguntar.

## Estrutura de pastas

| Pasta | Conteúdo |
| --- | --- |
| `src/ingestao/` | Carga inicial: scripts Python que chamam IBGE e BCB e gravam na bronze |
| `src/transformacao/` | Script que chama as funções SQL de transformação. A regra fica em `sql/`, e não aqui |
| `src/app/` | Aplicação Streamlit |
| `n8n/` | Workflows exportados (`.json`) e print da execução. A atualização semanal é feita só pelo n8n, sem Python |
| `prompts/` | Registro dos prompts usados, uma nota por etapa |
| `docs/` | Prints e imagens usados no README, relatório de exploração das APIs e comparativo de verticais |
| `sql/` | DDL numerado (`01_schemas_bronze.sql`, `02_silver.sql`, `03_gold.sql`, `04_ops.sql`) e `05_verticais.sql`, com as verticais e os pesos do ranking. As funções de transformação ficam em `06_silver_atualizar.sql` e `07_gold_atualizar.sql`. Idempotente, rodar em ordem |
| `exploracao/` | Scripts descartáveis de análise e teste de carga. Não fazem parte do pipeline |
| `desafio/`, `datacast/` | Material do curso (descrição do desafio, podcast e transcrição). Ficam fora do git |

## Convenções de nomes

- Schemas: `bronze`, `silver`, `gold`.
- Tabelas e colunas: `snake_case`, em português, sem acento.
- Dimensões: `dim_<entidade>`. Fatos: `fato_<assunto>`. Bronze: `<fonte>_raw`.
- Chaves: `municipio_id` (7 dígitos IBGE), `uf_id` (2 dígitos), `regiao_id`, `vertical_id` (texto sem acento: `farmacia`, `academia`, `alimentacao`, `idiomas`, `odontologia`, `petshop`).
- Critérios do ranking: `populacao`, `renda`, `crescimento_estrutural`, `crescimento_recente`, `estabilidade_economica`, `concorrencia`, `ritmo_abertura`.
- Arquivos Python: `snake_case.py`. Funções: verbo no infinitivo (`buscar_populacao`, `achatar_json`).
- Constantes e variáveis de ambiente: `MAIUSCULAS_COM_UNDERLINE`.
- Arquivos de prompts: `NN-etapa-assunto.md` (ex.: `01-planejamento-prd.md`).

## A IA sempre deve

- Ler o `prd.md` e o `spec.md` antes de qualquer tarefa.
- Atualizar o `spec.md` no mesmo commit em que alterar o modelo de dados ou uma regra de transformação.
- Ler credenciais de variáveis de ambiente (`.env`), nunca do código.
- Gravar na bronze a resposta exata da API, com fonte, endpoint, parâmetros e data de ingestão.
- Dividir chamadas do IBGE em lotes de uma UF, com todos os anos juntos e uma variável por vez, e usar `try/except` com timeout.
- Tratar as seis verticais com o mesmo código. O que muda por vertical fica em dado (`silver.dim_vertical` e `gold.criterios_vertical`), nunca em `if` por vertical.
- Rodar Python com `uv run`.
- Tornar os scripts idempotentes: rodar duas vezes não pode duplicar dados.
- Gravar na bronze sempre com `chave_lote` e `on conflict (chave_lote) do nothing`, no formato do `spec.md` (seção 4.1).
- Escrever a transformação em SQL, nas funções `silver.atualizar()` e `gold.atualizar()`. O Python e o n8n só gravam na bronze e chamam essas funções.
- Alterar o Python e o workflow do n8n no mesmo commit quando mudar um endpoint, a divisão em lotes ou o formato da chave de lote.
- Explicar o que mudou e por quê ao final de cada tarefa.
- Registrar o prompt relevante em `prompts/` (prompt, o que a IA entregou, o que foi ajustado).

## A IA nunca deve

- Apagar ou sobrescrever dados da bronze.
- Transformar dado na ingestão. Transformação só na silver e na gold.
- Escrever regra de transformação em Python, em pandas ou em nós do n8n. Ela teria de existir em dois lugares.
- Colocar chaves, senhas ou URLs de conexão no código ou em commits.
- Alterar o modelo de dados sem atualizar o `spec.md`.
- Criar tabela na gold que não responda a uma pergunta do `prd.md`.
- Pedir ao IBGE todos os municípios, todos os anos e várias variáveis numa só chamada.
- Filtrar o IBGE por região (`N6[N2[...]]`): a chamada do Centro-Oeste devolve municípios do Norte e duplica linhas.
- Escrever pesos, portes mínimos ou classes do CNAE dentro do código Python ou do Streamlit.
- Calcular nota ou indicador no Streamlit. A tela só filtra e apresenta o que está na gold.
- Apresentar a concorrência de clínicas odontológicas e de pet shops sem o aviso de que a medida é aproximada.
- Fazer `commit --amend`, `push --force` ou reescrever histórico sem pedido explícito.
- Adicionar dependências sem registrá-las no `requirements.txt`.
- Inventar dados ou preencher valores ausentes sem regra documentada.

## Padrão de commits

Formato: `tipo(escopo): descrição curta no imperativo`

| Tipo | Uso |
| --- | --- |
| `docs` | prd, spec, agents, prompts, README |
| `feat` | nova funcionalidade |
| `fix` | correção de erro |
| `refactor` | mudança sem alterar comportamento |
| `chore` | configuração, dependências, .gitignore |
| `data` | mudança de modelo ou carga de dados |

Escopos: `bronze`, `silver`, `gold`, `n8n`, `app`, `docs`.

Exemplos:

```text
docs(prd): define cliente e critérios do ranking
feat(bronze): ingere população do IBGE em lotes por estado
fix(silver): converte "..." em nulo na fato_pib
```

Um commit por mudança lógica. Nada de commit único "projeto final".
