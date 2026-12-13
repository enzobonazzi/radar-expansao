# Progresso do projeto

Mapa para retomar o trabalho. Atualize este arquivo ao fim de cada sessão.

Última atualização: 13/12/2026.

## Onde estamos

O escopo mudou em 13/12/2026. O projeto passou a ser individual, e o Radar deixou de atender uma vertical só: ele atende as seis do desafio, a pessoa escolhe a vertical na tela e recebe 5 cidades com a justificativa de cada uma. A base parte das perguntas guia do desafio.

A fundação continua valendo: exploração das APIs, banco no Supabase com as camadas criadas, teste de capacidade e ping diário. O planejamento (prd.md, spec.md, agents.md) foi reescrito para o novo escopo. O modelo novo já está em `sql/` e aplicado no Supabase. Falta validar as propostas do PRD e escrever todo o código: ingestão, transformação, workflow semanal e dashboard.

## Por etapa do desafio

| Etapa | Estado | Observação |
| --- | --- | --- |
| 1. Planejamento com IA | Parcial | prd.md, spec.md e agents.md atualizados para seis verticais. Falta validar os itens `[PROPOSTA]` do PRD (pesos, portes mínimos, teto do PIB per capita, sinal de momento) |
| 2. Exploração das APIs | Concluída | [docs/exploracao-apis.md](docs/exploracao-apis.md), com as seis verticais testadas no CEMPRE (seção 9.3) |
| 3. Bronze | Parcial | DDL aplicado no Supabase. Falta o script de ingestão em `src/ingestao/` |
| 4. Silver | Parcial | DDL do modelo novo aplicado, com `dim_vertical` carregada. Falta o código em `src/transformacao/` |
| 5. Gold | Parcial | As quatro tabelas criadas, com `criterios_vertical` carregada (pesos propostos). Falta o código que preenche as outras três |
| 6. n8n | Parcial | Ping registrado publicado e rodando todo dia. Falta o workflow semanal de atualização e o print de uma execução |
| 7. Streamlit | Não iniciada | Seleção de vertical e recorte, 5 cidades com justificativa, base de consulta e contexto macro |
| 8. GitHub e README | Em andamento | README atualizado para o novo escopo. Faltam prints e o link do app |
| Apresentação (6 slides) | Não iniciada | |

## O que já foi feito

- Descrição do desafio reformatada e estrutura do repositório criada.
- Podcast do Datacast transcrito e resumido (a transcrição fica fora do git).
- Exploração das APIs do IBGE e do Banco Central, com limites medidos e armadilhas documentadas.
- Comparativo entre farmácia e academia: [docs/comparativo-verticais.md](docs/comparativo-verticais.md) (registro histórico).
- DDL das camadas e do schema `ops` em [sql/](sql/), aplicado no Supabase.
- Teste de carga completo em Postgres local: 78 MB de 500 MB, 5 minutos, rastreabilidade sem órfãos. Script em [exploracao/teste_carga.py](exploracao/teste_carga.py).
- Projeto `radar-expansao` criado no Supabase (organização `xperiun`, região `sa-east-1`, plano gratuito).
- Credencial Postgres criada no n8n com o nome `radar de expansao`, conectada pelo session pooler com certificado.
- Workflows no n8n: `radar-expansao-ping-registrado` (publicado) e `radar-expansao-ping-diario` (publicado, redundante).
- 13/12/2026: repositório clonado em outra máquina, ambiente recriado com uv e conexão com o Supabase confirmada pelo `.env`.
- 13/12/2026: teste do CEMPRE para as seis verticais. Script em [exploracao/explorar_verticais.py](exploracao/explorar_verticais.py).
- 13/12/2026: prd.md reescrito e spec.md, agents.md e README.md atualizados para o novo escopo.
- 13/12/2026: SQL do modelo novo escrito e aplicado no Supabase, com as seis verticais e os 30 pesos carregados por [sql/05_verticais.sql](sql/05_verticais.sql).

## Situação do banco em 13/12/2026

- 11 MB usados de 500 MB.
- As 17 tabelas existem. Têm linhas só `silver.dim_vertical` (6), `gold.criterios_vertical` (30) e `ops.log_execucoes`. Nenhuma carga das APIs foi feita no Supabase.
- `ops.log_execucoes` tem 27 registros de sucesso, de 19/11 a 13/12, e 2 de erro, ambos de 19/11 (testes).
- O projeto não pausou por inatividade: o ping diário cumpre o papel.

## Decisões tomadas

- Hospedagem no Supabase, conexão pelo session pooler com SSL e o certificado do Supabase. O nó "Supabase" do n8n não serve, usa-se o nó Postgres.
- Ingestão por UF, com todos os anos juntos. O filtro por região do IBGE duplica 63 municípios no Centro-Oeste, então não é usado.
- Crescimento populacional em duas janelas (estrutural, Censo 2010 a 2022, e recente, Censo 2022 a estimativa mais recente), guardadas em colunas separadas.
- População de 2023 interpolada pela média geométrica entre o Censo 2022 e a estimativa de 2024, com a marcação de que é interpolada.
- Registro das execuções do n8n em `ops.log_execucoes`, schema fora da API pública.
- O dashboard será em Streamlit, que é a exigência do desafio. Um frontend próprio, se houver, é extra.
- O GitHub não será conectado ao Supabase: um banco só e SQL já versionados em `sql/` não justificam a integração, e as branches de preview são um recurso pago.
- 13/12/2026: o projeto é individual. A outra pessoa do grupo sugeriu que cada um fizesse a própria versão.
- 13/12/2026: o Radar atende as seis verticais do desafio. A pessoa escolhe a vertical e o recorte na tela e recebe 5 cidades com justificativa.
- 13/12/2026: as perguntas guia do desafio são a base das perguntas de negócio do PRD.
- 13/12/2026: a concorrência usa só a série 9528 do CEMPRE (2022 a 2024). A série antiga (6450) não é carregada.

## Decisões pendentes

Propostas da IA no PRD, a validar:

- [ ] Pesos das seis verticais (os de farmácia e academia vêm do comparativo, os outros quatro são novos).
- [ ] Porte mínimo de cidade por vertical (50 mil ou 100 mil habitantes).
- [ ] Concorrência aproximada: clínicas odontológicas pela classe de médicos e odontólogos, e pet shops pela classe de veterinárias. A alternativa é deixar essas duas verticais sem o critério de concorrência.
- [ ] As duas janelas de crescimento como critérios separados, cada uma com seu peso.
- [ ] PIB per capita com teto no percentil 95 e nota por posição percentual.
- [ ] Concorrência como critério do ranking, e não como filtro.
- [ ] Regra do sinal de momento (Selic subindo, IPCA de 12 meses acima de 4,5%, dólar subindo mais de 10%).
- [ ] Dia e horário da atualização semanal (proposta: segunda-feira às 06:30).

Outras:

- [ ] Versionar ou ignorar o `.mcp.json` (configuração do servidor MCP do Supabase, sem senha).
- [ ] Ativar RLS nas tabelas das camadas (defesa extra, hoje a chave pública não tem acesso aos schemas).
- [ ] Desativar o workflow `radar-expansao-ping-diario`, já coberto pelo registrado.
- [ ] Limpar as 4 linhas de teste de `ops.log_execucoes` (ids 1 a 4).

## Próximos passos, em ordem

1. Validar as propostas do PRD e fechar os pesos (pode ser feito depois de ver o ranking rodando: os pesos ficam em tabela).
2. Escrever a ingestão em `src/ingestao/` (idempotente, por UF, com retentativas) e carregar a bronze.
3. Escrever a transformação em `src/transformacao/` (bronze para silver e gold), incluindo o ranking das seis verticais, e conferir o topo de cada uma.
4. Montar o workflow semanal de atualização no n8n (só períodos novos) e tirar o print de uma execução.
5. Construir o dashboard em `src/app/` e publicá-lo no Streamlit Cloud.
6. Completar o README (prints, link, seção de IA), revisar os registros de `prompts/` e montar os 6 slides.

## Recursos

| Recurso | Onde |
| --- | --- |
| Banco | Supabase, projeto `radar-expansao`, schemas bronze, silver, gold e ops |
| Credencial no n8n | `radar de expansao` (tipo Postgres) |
| Workflows no n8n | `radar-expansao-ping-registrado`, `radar-expansao-ping-diario` |
| Senha do banco | Só no `.env` local e na credencial do n8n. Nunca no repositório |
| Material do curso | Pastas `desafio/` e `datacast/`, fora do git |
| Exploração | [docs/exploracao-apis.md](docs/exploracao-apis.md) e [exploracao/](exploracao/) |

O contêiner `radar-pg-teste`, usado no teste de carga, ficou na máquina anterior. A máquina atual não tem Docker.

## Para retomar

1. Ler este arquivo, o [prd.md](prd.md) e o [spec.md](spec.md).
2. Conferir que o `.env` tem a `DATABASE_URL` (string do session pooler) e que `uv run python` funciona.
3. Seguir pelo primeiro item dos próximos passos que ainda estiver aberto.
