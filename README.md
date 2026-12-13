# Radar de Expansão

App publicado: <https://radar-expansao-xperiun.streamlit.app/>

Pipeline de dados (bronze, silver, gold) que cruza IBGE e Banco Central para indicar em quais municípios uma rede deve abrir as próximas unidades. A pessoa escolhe o tipo de negócio e recebe até 5 cidades recomendadas, com a justificativa de cada uma. Projeto Integrador 2 da Xperiun.

Status: as três camadas estão carregadas, a atualização semanal roda sozinha pelo n8n e o dashboard está pronto. O que falta para a entrega está em [PROGRESSO.md](PROGRESSO.md).

## O problema

Redes de varejo e serviços decidem onde abrir unidades por intuição: "aquela cidade parece estar crescendo", "o concorrente abriu". Errar a cidade custa caro, porque a loja ruim consome o lucro das boas e o contrato de aluguel costuma ser longo. Os dados para decidir existem, são públicos e têm API. O trabalho é capturá-los, organizá-los em camadas e entregar um ranking que um diretor entenda em 30 segundos.

## Cliente escolhido

O cliente é a Bússola Pública, a consultoria do cenário do desafio, que vende o Radar a redes de varejo e serviços. Em vez de escolher uma vertical, o Radar atende as seis sugeridas: farmácias, academias, alimentação, escolas de idiomas, clínicas odontológicas e pet shops.

A base de dados é a mesma para todas. O que muda por vertical são os pesos dos critérios, o porte mínimo de cidade e a atividade usada para medir a concorrência. Uma academia depende mais de renda, e uma farmácia depende mais de população e de haver poucas farmácias por habitante.

A nota de cada cidade junta sete critérios: população, renda de quem mora na cidade (Censo 2022), crescimento da população em duas janelas, estabilidade da economia local, concorrência e ritmo de abertura de concorrentes.

| Vertical | O que pesa mais | Concorrência medida por |
| --- | --- | --- |
| Farmácias | População e concorrência | Farmácias (dado exato) |
| Academias | Renda | Academias (dado exato) |
| Alimentação | População e renda | Restaurantes (dado exato) |
| Idiomas | Renda | Escolas de idiomas (dado exato) |
| Clínicas odontológicas | Renda e população | Consultórios médicos e odontológicos (aproximado) |
| Pet shops | Renda e crescimento recente | Clínicas veterinárias (aproximado) |

Os critérios, os pesos e as justificativas estão no [prd.md](prd.md). Os pesos foram validados em 13/12/2026.

## Arquitetura

```text
IBGE + BCB (APIs)
      │  carga inicial: Python (requests, lotes por UF, try/except)
      │  atualização semanal: n8n
      ▼
bronze  JSON bruto (jsonb) + fonte, endpoint, parâmetros e data
      ▼  transformação em SQL, dentro do banco
silver  modelo estrela: dim_regiao, dim_estado, dim_municipio, dim_calendario, dim_vertical,
        fato_populacao, fato_pib, fato_crescimento_censo, fato_renda_censo, fato_macro,
        fato_unidades_locais
      ▼
gold    indicadores_municipio, contexto_macro, criterios_vertical, ranking_expansao e verticais
      ▼
Streamlit (Streamlit Cloud): vertical + recorte → até 5 cidades com justificativa

ops     log_execucoes: registro das execuções
n8n     busca os períodos novos toda semana e faz o ping diário contra a pausa do banco
```

O banco é um Postgres no Supabase (plano gratuito), com os schemas `bronze`, `silver`, `gold` e `ops`. Todo fato da silver guarda o `bronze_id` de origem, então qualquer número da gold pode ser rastreado até a resposta original da API. Detalhes em [spec.md](spec.md).

## O que a exploração das APIs mostrou

O relatório completo está em [docs/exploracao-apis.md](docs/exploracao-apis.md). Os pontos que moldaram o projeto:

- O IBGE aceita até 100.000 valores por chamada (municípios vezes anos). A ingestão usa uma chamada por UF, com todos os anos juntos.
- Não existe estimativa de população para 2022 e 2023, e o PIB mais recente é de 2023. O PIB per capita usa a população de 2023 interpolada entre o Censo 2022 e a estimativa de 2024.
- As estimativas de população têm duas bases (até 2021 e de 2024 em diante). O crescimento é medido em duas janelas, Censo 2010 a 2022 e Censo 2022 a 2026, nunca atravessando a mudança de base.
- A renda por município só existe nos Censos de 2010 e 2022. A evolução entre os dois é mostrada ao lado da inflação do período, como referência.
- O PIB per capita é distorcido por cidades industriais e de royalties. Por isso a renda do ranking vem do rendimento domiciliar do Censo 2022, e o PIB per capita fica só na base de consulta.
- A concorrência pode ser medida pelo CEMPRE (IBGE), com unidades locais por município e por CNAE. Ele só chega à classe do CNAE: quatro verticais têm classe própria, e clínicas odontológicas e pet shops usam a classe mais próxima.
- O IPCA vem da série histórica do IBGE (tabela 1737), que traz os mesmos valores da tabela 7060 e começa antes. Com ela, juros, câmbio e inflação cobrem o mesmo período, de 2000 em diante.
- O banco completo ocupa 95 MB, de 500 MB do plano gratuito. A carga inicial leva cerca de 10 minutos, e a transformação das três camadas leva cerca de 12 segundos.

## Dashboard

- Link público: <https://radar-expansao-xperiun.streamlit.app/>
- Código em [src/app/main.py](src/app/main.py). A tela só lê a gold.

A pessoa escolhe o ramo e o recorte (Brasil, região ou estado) e recebe até cinco cidades, cada uma com a nota, os três motivos mais fortes e a nota em cada um dos sete critérios. Quando a cidade foge do padrão em algum ponto (renda baixa num ramo que depende de renda, economia instável, concorrentes abrindo rápido), o cartão traz uma observação. O sinal de momento econômico fica no topo, com os três gatilhos da regra e o que eles significam para o ramo escolhido. A tela se ajusta a celular e a monitores grandes.

![Recomendação](docs/img/app-recomendacao.png)

O ramo e o recorte ficam acima das abas e valem para a tela inteira. As outras abas mostram como a nota é calculada, com os pesos e a justificativa de cada um e a comparação dos pesos dos seis ramos, os indicadores de qualquer município (com busca pelo nome, PIB total e PIB per capita) e a evolução da Selic, da inflação e do dólar desde 2000.

![Cenário econômico](docs/img/app-cenario.png)

Para publicar no Streamlit Cloud: apontar o app para `src/app/main.py` e cadastrar `DATABASE_URL` nos Secrets, com a mesma string do `.env`.

## Apresentação

Os seis slides do pitch estão em [entrega/Radar de Expansão.pptx](entrega/Radar%20de%20Expans%C3%A3o.pptx).

## Como rodar

O Python deste projeto é gerenciado com [uv](https://docs.astral.sh/uv/).

```bash
uv venv
uv pip install -r requirements.txt
cp .env.example .env     # preencher DATABASE_URL (Supabase > Connect > Session pooler)
```

Para criar o banco, aplique os arquivos de [sql/](sql/) em ordem (`01` a `07`) no SQL Editor do Supabase ou com `psql`. Eles são idempotentes. O `05` carrega as seis verticais e os pesos do ranking, e o `06` e o `07` criam as funções de transformação.

No Windows, o Controle de Aplicativo Inteligente pode bloquear o Python da `.venv` e o driver do Postgres (os error 4551).

Carga inicial da bronze, com todo o histórico das duas APIs:

```bash
uv run python -m src.ingestao.carga_inicial
```

Ela é idempotente: o lote que já foi gravado é pulado sem chamar a API, e um lote que falhar é buscado na execução seguinte.

Transformação da bronze para a silver e a gold:

```bash
uv run python -m src.transformacao.atualizar
```

O script só chama duas funções SQL do banco, `silver.atualizar()` e `gold.atualizar()`, que são as mesmas que o n8n chama na atualização semanal.

Dashboard:

```bash
uv run streamlit run src/app/main.py
```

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
├── entrega/            apresentação (6 slides)
└── docs/               relatório de exploração, comparativo de verticais, revisões e prints

Fora do git: desafio/ e datacast/ (material do curso), .env e .venv/
```

## Automação (n8n)

O n8n roda numa VPS própria. Há três workflows publicados, exportados em [n8n/](n8n/):

- `radar-expansao-atualizacao-semanal`: compara os lotes da bronze com os períodos disponíveis no IBGE e as datas do Banco Central, busca só o que falta, grava o JSON bruto, chama `silver.atualizar()` e `gold.atualizar()` e registra o resultado em `ops.log_execucoes`. É feita só pelo n8n, sem Python. O desenho é semanal, mas ela está agendada para todo dia às 06:30 durante o período de avaliação, para gerar uma evidência por dia.
- `radar-expansao-ping-registrado`: todo dia às 06:05 consulta o Supabase, para evitar a pausa do plano gratuito por inatividade, e grava `sucesso` ou `erro` em `ops.log_execucoes`.
- `radar-expansao-ping-diario`: versão anterior do ping, sem registro, às 06:00.

Duas proteções evitam que uma atualização pela metade estrague o resultado. A bronze recusa resposta vazia, fora do formato ou sem um dos períodos pedidos, então o lote é buscado de novo na execução seguinte. E a gold só passa a usar um ano novo quando as 27 UFs já têm dado nele (no cadastro de empresas, as 27 UFs em todas as classes).

Buscar só o que é novo evita esgotar o limite de armazenamento. Execução bem-sucedida de 13/12/2026 (número 95787 no n8n, linha 48 de `ops.log_execucoes`). Todos os nós terminaram em verde:

![Execução do workflow de atualização no n8n](docs/img/n8n-01.png)

O último nó grava o resumo no banco: 2 lotes pedidos, nenhum gravado de novo porque os 2 já existiam, nenhuma falha, e a transformação concluída com 3.424 linhas no ranking.

![Saída do nó final, com status sucesso](docs/img/n8n-02.png)

Em 13/12/2026 a atualização rodou dez vezes, todas em modo manual: sete com sucesso e três com erro registrado no log, nas três porque a API do Banco Central estava fora do ar (respondeu 503 também em chamadas diretas). A primeira execução gravou 2 lotes, e as outras não gravaram nada de novo, porque o banco recusa um lote com a mesma chave. Nenhuma tabela das três camadas ficou com registro duplicado.

## Como eu usei IA neste projeto

O projeto foi construído com o Claude Code como parceiro de desenvolvimento. O [agents.md](agents.md) define as regras da casa, e o [prd.md](prd.md) e o [spec.md](spec.md) são lidos antes de cada tarefa. A IA explorou as APIs, escreveu a ingestão, as funções SQL de transformação, o workflow do n8n e o dashboard, e conferiu cada etapa contra os dados antes de seguir.

As decisões de rumo foram da pessoa que conduz o projeto, e várias mudaram o que a IA tinha proposto: a ingestão por UF no lugar de por estado e ano, a janela de crescimento mais longa, a fonte de concorrência, o desenho do registro de execuções, a troca de uma vertical única por seis, a atualização semanal feita só pelo n8n, a inclusão de saturação do mercado e histórico da cidade no ranking, e a decisão de avisar sobre cidades fora do padrão em vez de excluí-las.

A IA também errou e corrigiu no caminho. O primeiro ranking usava o PIB per capita como renda e colocou cidades de mineração e royalties no topo de todos os ramos. A própria IA apontou o problema, e a renda passou a vir do Censo. Os prompts e o que precisou ser corrigido estão em [prompts/](prompts/).

## Fontes de dados

- IBGE: <https://servicodados.ibge.gov.br/api/docs>
- Banco Central (SGS): <https://dadosabertos.bcb.gov.br>
