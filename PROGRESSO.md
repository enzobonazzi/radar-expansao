# Progresso do projeto

Mapa para retomar o trabalho. Atualize este arquivo ao fim de cada sessão.

Última atualização: 13/12/2026.

## Onde estamos

O escopo mudou em 13/12/2026. O projeto passou a ser individual, e o Radar deixou de atender uma vertical só: ele atende as seis do desafio, a pessoa escolhe a vertical na tela e recebe 5 cidades com a justificativa de cada uma. A base parte das perguntas guia do desafio.

A fundação continua valendo: exploração das APIs, banco no Supabase com as camadas criadas, teste de capacidade e ping diário. O planejamento (prd.md, spec.md, agents.md) foi reescrito para o novo escopo. As três camadas estão carregadas no Supabase: a bronze com todo o histórico das duas APIs, a silver e a gold pelas funções SQL de transformação, e o ranking das seis verticais calculado. Falta revisar o critério de renda (ver "O que o primeiro ranking mostrou"), validar as propostas do PRD e construir o workflow semanal do n8n e o dashboard.

## Por etapa do desafio

| Etapa | Estado | Observação |
| --- | --- | --- |
| 1. Planejamento com IA | Parcial | prd.md, spec.md e agents.md atualizados para seis verticais. Falta validar os itens `[PROPOSTA]` do PRD (pesos, portes mínimos, teto do PIB per capita, sinal de momento) |
| 2. Exploração das APIs | Concluída | [docs/exploracao-apis.md](docs/exploracao-apis.md), com as seis verticais testadas no CEMPRE (seção 9.3) |
| 3. Bronze | Concluída | Carga inicial em `src/ingestao/`, rodada no Supabase em 13/12/2026: 171 lotes, sem falhas pendentes |
| 4. Silver | Concluída | `silver.atualizar()` em `sql/06`, rodada em 13/12/2026. Nenhum fato sem `bronze_id` válido |
| 5. Gold | Parcial | `gold.atualizar()` em `sql/07`, rodada em 13/12/2026, com o ranking das seis verticais. O critério de renda precisa de revisão antes de publicar |
| 6. n8n | Parcial | Ping registrado publicado e rodando todo dia. Falta o workflow semanal, que fará a atualização sozinho, sem Python, e o print de uma execução |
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

- 13/12/2026: carga inicial da bronze escrita em `src/ingestao/` e rodada no Supabase.
- 13/12/2026: transformação escrita em SQL (`silver.atualizar()` e `gold.atualizar()`) e rodada no Supabase em 9 segundos.

## Situação do banco em 13/12/2026

- 68 MB usados de 500 MB.
- As 17 tabelas existem. A bronze tem 171 lotes: 165 do IBGE (5.571 municípios, população, Censo, PIB, IPCA e unidades locais das seis verticais) e 6 do BCB (Selic e câmbio desde 2000).
- Silver: 5.571 municípios, 128.132 linhas de população, 122.540 de PIB, 100.260 de unidades locais e 16.694 de indicadores macro.
- Gold: 5.571 municípios em `indicadores_municipio`, 324 meses em `contexto_macro` e 3.424 linhas em `ranking_expansao` (687 cidades nas verticais com porte mínimo de 50 mil habitantes e 338 nas de 100 mil).
- Boa Esperança do Norte (MT) é o único município sem PIB e sem crescimento, e fica fora dos rankings.
- `ops.log_execucoes` tem três registros de `carga_inicial`: dois com erro, pela instabilidade do BCB, e o último com sucesso.
- `ops.log_execucoes` tem 27 registros de sucesso, de 19/11 a 13/12, e 2 de erro, ambos de 19/11 (testes).
- O projeto não pausou por inatividade: o ping diário cumpre o papel.

## O que o primeiro ranking mostrou

O ranking roda e os números batem com a exploração de novembro (mediana do PIB per capita de R$ 29.454 e crescimento mediano de 0,13% e 0,72% ao ano). Mas o resultado tem um problema de negócio que precisa de decisão:

- **Parauapebas (PA) lidera cinco das seis verticais**, e o topo de todas tem cidades de mineração, refino, polo industrial ou royalties: Camaçari (BA), Maricá (RJ), Araucária (PR), Duque de Caxias (RJ), Barcarena (PA), Serra (ES).
- **A causa é o critério de renda.** O PIB per capita dessas cidades é alto porque a produção é registrada nelas, e não porque o morador ganha mais. O teto no percentil 95 corta o exagero, mas a cidade continua com nota de renda acima de 90.
- **As listas das seis verticais ficaram parecidas.** A diferença entre elas vem quase só da concorrência.
- **Saída a avaliar:** trocar o indicador de renda pelo rendimento domiciliar per capita do Censo 2022, que o IBGE publica por município, e manter o PIB per capita só como informação na tela. Falta confirmar o agregado na API. Alternativas mais simples: baixar o teto (percentil 75 ou 80) ou reduzir o peso da renda.
- **Momento econômico:** o último mês completo é novembro de 2026, com sinal de atenção: a Selic caiu 1,25 ponto em 12 meses, o dólar subiu 6,1% e o IPCA de 12 meses está em 4,82%, acima do limite de 4,5%. Dezembro ainda não tem IPCA, então fica sem sinal, e a tela deve usar o último mês que tem.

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
- 13/12/2026: a carga inicial é em Python e a atualização semanal é feita só pelo n8n. Para isso a transformação é SQL dentro do banco (`silver.atualizar()` e `gold.atualizar()`), chamada pelos dois.
- 13/12/2026: cada lote da bronze tem uma chave única (`chave_lote`), que impede gravar o mesmo pedido duas vezes, venha do Python ou do n8n.

## Decisões pendentes

Propostas da IA no PRD, a validar:

- [ ] Indicador de renda: manter o PIB per capita com teto, ou trocar pelo rendimento do Censo 2022 (ver "O que o primeiro ranking mostrou").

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

1. Decidir o indicador de renda e, se for o do Censo, testar o agregado na API, ingerir e ajustar `gold.atualizar()`.
2. Validar os pesos e os portes mínimos olhando o topo de cada vertical.
3. Fazer o push dos commits locais.
4. Montar o workflow semanal no n8n (busca os períodos novos, grava na bronze e chama as funções) e tirar o print de uma execução.
5. Construir o dashboard em `src/app/` e publicá-lo no Streamlit Cloud.
6. Completar o README (prints, link, seção de IA), revisar os registros de `prompts/` e montar os 6 slides.

## Pontos de atenção para a transformação

- A série da meta da Selic (432) traz todos os dias do calendário e inclui datas futuras, até a próxima reunião do Copom (em 13/12/2026 ia até 27/01/2027). A silver deve descartar datas depois do dia da carga.
- O câmbio (10813) só tem dias úteis.
- A API do BCB oscila: em 13/12/2026 devolveu HTTP 502 e 503 por cerca de 15 minutos. O workflow do n8n precisa tentar de novo e registrar a falha sem parar o resto.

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
