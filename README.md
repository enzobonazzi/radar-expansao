# Radar de Expansão

Pipeline de dados (bronze, silver, gold) que cruza IBGE e Banco Central para indicar em quais municípios uma rede deve abrir as próximas unidades. A pessoa escolhe o tipo de negócio e recebe 5 cidades recomendadas, com a justificativa de cada uma. Projeto Integrador 2 da Xperiun.

Status: em construção. O estado atual e os próximos passos estão em [PROGRESSO.md](PROGRESSO.md).

## O problema

Redes de varejo e serviços decidem onde abrir unidades por intuição: "aquela cidade parece estar crescendo", "o concorrente abriu". Errar a cidade custa caro, porque a loja ruim consome o lucro das boas e o contrato de aluguel costuma ser longo. Os dados para decidir existem, são públicos e têm API. O trabalho é capturá-los, organizá-los em camadas e entregar um ranking que um diretor entenda em 30 segundos.

## Cliente escolhido

O cliente é a Bússola Pública, a consultoria do cenário do desafio, que vende o Radar a redes de varejo e serviços. Em vez de escolher uma vertical, o Radar atende as seis sugeridas: farmácias, academias, alimentação, escolas de idiomas, clínicas odontológicas e pet shops.

A base de dados é a mesma para todas. O que muda por vertical são os pesos dos critérios, o porte mínimo de cidade e a atividade usada para medir a concorrência. Uma academia depende mais de renda, e uma farmácia depende mais de população e crescimento.

| Vertical | O que pesa mais | Concorrência medida por |
| --- | --- | --- |
| Farmácias | População e crescimento | Farmácias (dado exato) |
| Academias | Renda | Academias (dado exato) |
| Alimentação | População e renda | Restaurantes (dado exato) |
| Idiomas | Renda | Escolas de idiomas (dado exato) |
| Clínicas odontológicas | Renda e população | Consultórios médicos e odontológicos (aproximado) |
| Pet shops | Renda e crescimento recente | Clínicas veterinárias (aproximado) |

Os critérios, os pesos e as justificativas estão no [prd.md](prd.md). Os pesos ainda são propostas em revisão.

## Arquitetura

```text
IBGE + BCB (APIs)
      │  Python (requests, lotes por UF, try/except)
      ▼
bronze  JSON bruto (jsonb) + fonte, endpoint, parâmetros e data
      ▼
silver  modelo estrela: dim_regiao, dim_estado, dim_municipio, dim_calendario, dim_vertical,
        fato_populacao, fato_pib, fato_crescimento_censo, fato_macro, fato_unidades_locais
      ▼
gold    indicadores_municipio, contexto_macro, criterios_vertical e ranking_expansao
      ▼
Streamlit (Streamlit Cloud): vertical + recorte → 5 cidades com justificativa

ops     log_execucoes: registro das execuções automáticas
n8n     agenda a atualização e o ping diário contra a pausa do banco
```

O banco é um Postgres no Supabase (plano gratuito), com os schemas `bronze`, `silver`, `gold` e `ops`. Todo fato da silver guarda o `bronze_id` de origem, então qualquer número da gold pode ser rastreado até a resposta original da API. Detalhes em [spec.md](spec.md).

## O que a exploração das APIs mostrou

O relatório completo está em [docs/exploracao-apis.md](docs/exploracao-apis.md). Os pontos que moldaram o projeto:

- O IBGE aceita até 100.000 valores por chamada (municípios vezes anos). A ingestão usa uma chamada por UF, com todos os anos juntos.
- Não existe estimativa de população para 2022 e 2023, e o PIB mais recente é de 2023. O PIB per capita usa a população de 2023 interpolada entre o Censo 2022 e a estimativa de 2024.
- As estimativas de população têm duas bases (até 2021 e de 2024 em diante). O crescimento é medido em duas janelas, Censo 2010 a 2022 e Censo 2022 a 2026, nunca atravessando a mudança de base.
- O PIB per capita é distorcido por cidades industriais e de royalties, e precisa de tratamento antes de entrar no ranking.
- A concorrência pode ser medida pelo CEMPRE (IBGE), com unidades locais por município e por CNAE. Ele só chega à classe do CNAE: quatro verticais têm classe própria, e clínicas odontológicas e pet shops usam a classe mais próxima.
- Uma carga completa de teste ocupou 78 MB, contra 500 MB do plano gratuito, e levou cerca de 5 minutos. Com as seis verticais e a concorrência só de 2022 a 2024, a estimativa é de cerca de 57 MB.

## Dashboard

- Link público: a publicar no Streamlit Cloud.
- Prints: a incluir em `docs/`.

## Como rodar

O Python deste projeto é gerenciado com [uv](https://docs.astral.sh/uv/).

```bash
uv venv
uv pip install -r requirements.txt
cp .env.example .env     # preencher DATABASE_URL (Supabase > Connect > Session pooler)
```

Para criar o banco, aplique os arquivos de [sql/](sql/) em ordem (`01` a `04`) no SQL Editor do Supabase ou com `psql`. Eles são idempotentes. As tabelas do escopo de seis verticais (`dim_vertical`, `criterios_vertical` e `ranking_expansao`) ainda não estão nesses arquivos.

No Windows, o Controle de Aplicativo Inteligente pode bloquear o Python da `.venv` e o driver do Postgres (os error 4551).

Os scripts de ingestão e o dashboard ainda não existem. Quando existirem, os comandos entram aqui e no [spec.md](spec.md).

## Estrutura do repositório

```text
├── PROGRESSO.md        o que foi feito e o que falta
├── prd.md              o que o cliente quer
├── spec.md             como construir
├── agents.md           regras para a IA
├── prompts/            registro dos prompts
├── sql/                DDL das camadas e do schema ops (idempotente, em ordem)
├── src/
│   ├── ingestao/       APIs para bronze
│   ├── transformacao/  bronze para silver e gold
│   └── app/            Streamlit
├── n8n/                workflows exportados (.json)
├── exploracao/         scripts descartáveis de análise e teste de carga
└── docs/               relatório de exploração, comparativo de verticais, prints

Fora do git: desafio/ e datacast/ (material do curso), .env e .venv/
```

## Automação (n8n)

O n8n roda numa VPS própria. Hoje há dois workflows publicados, exportados em [n8n/](n8n/):

- `radar-expansao-ping-registrado`: todo dia às 06:05 consulta o Supabase, para evitar a pausa do plano gratuito por inatividade, e grava `sucesso` ou `erro` em `ops.log_execucoes`.
- `radar-expansao-ping-diario`: versão anterior, sem registro, às 06:00. Redundante, deve ser desativada.

A atualização semanal das três camadas ainda será construída. Ela buscará só os períodos novos, para não esgotar o limite de armazenamento. Falta o print de uma execução bem-sucedida.

## Como eu usei IA neste projeto

O projeto foi construído com o Claude Code como parceiro de desenvolvimento. O [agents.md](agents.md) define as regras da casa, e o [prd.md](prd.md) e o [spec.md](spec.md) são lidos antes de cada tarefa. A IA explorou as APIs, escreveu os scripts de análise e de teste de carga, criou o banco e os workflows e mediu a capacidade em um Postgres local antes de usar o Supabase.

As decisões de rumo foram da pessoa que conduz o projeto, e várias mudaram o que a IA tinha proposto: a ingestão por UF no lugar de por estado e ano, a janela de crescimento mais longa, a fonte de concorrência, o desenho do registro de execuções e a troca de uma vertical única por seis, com a escolha feita na tela. Os prompts e o que precisou ser corrigido estão em [prompts/](prompts/).

## Fontes de dados

- IBGE: <https://servicodados.ibge.gov.br/api/docs>
- Banco Central (SGS): <https://dadosabertos.bcb.gov.br>
