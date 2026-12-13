# Progresso do projeto

Mapa para retomar o trabalho. Atualize este arquivo ao fim de cada sessão.

Última atualização: 13/12/2026.

## Onde estamos

O escopo mudou em 13/12/2026. O projeto passou a ser individual, e o Radar deixou de atender uma vertical só: ele atende as seis do desafio, a pessoa escolhe a vertical na tela e recebe 5 cidades com a justificativa de cada uma. A base parte das perguntas guia do desafio.

A fundação continua valendo: exploração das APIs, banco no Supabase com as camadas criadas, teste de capacidade e ping diário. O planejamento (prd.md, spec.md, agents.md) foi reescrito para o novo escopo. As três camadas estão carregadas no Supabase: a bronze com todo o histórico das duas APIs, a silver e a gold pelas funções SQL de transformação, e o ranking das seis verticais calculado. O ranking foi refeito em 13/12/2026 com sete critérios e os pesos validados (ver "O ranking com sete critérios"). O workflow semanal do n8n está publicado e o dashboard está no Streamlit Cloud. Falta fechar a entrega (ver "O que falta para a entrega").

## Por etapa do desafio

| Etapa | Estado | Observação |
| --- | --- | --- |
| 1. Planejamento com IA | Concluída | prd.md, spec.md e agents.md atualizados para seis verticais. Critérios, pesos, portes mínimos e sinal de momento validados em 13/12/2026. Falta revisar os registros de `prompts/` |
| 2. Exploração das APIs | Concluída | [docs/exploracao-apis.md](docs/exploracao-apis.md), com as seis verticais testadas no CEMPRE (seção 9.3) |
| 3. Bronze | Concluída | Carga inicial em `src/ingestao/`, rodada no Supabase em 13/12/2026, sem falhas pendentes. A bronze tem 228 lotes, contando os 2 da primeira atualização pelo n8n |
| 4. Silver | Concluída | `silver.atualizar()` em `sql/06`, rodada em 13/12/2026. Nenhum fato sem `bronze_id` válido |
| 5. Gold | Concluída | `gold.atualizar()` em `sql/07`, rodada em 13/12/2026, com o ranking das seis verticais em sete critérios |
| 6. n8n | Concluída | Ping registrado e atualização publicados. A de atualização rodou dez vezes em 13/12/2026, em modo manual: sete com sucesso e três com erro registrado, por falha da API do Banco Central. Prints da execução 95787 no README. Opcional: trocar pelo print de uma execução agendada |
| 7. Streamlit | Parcial | App em `src/app/main.py`, publicado no Streamlit Cloud: ramo e recorte, até 5 cidades com motivos e observações, cálculo da nota, consulta por cidade e cenário econômico. Layout responsivo. Link: <https://radar-expansao-xperiun.streamlit.app/> |
| 8. GitHub e README | Concluída | README revisado, com prints do app e do n8n, link do app e apresentação |
| Apresentação (6 slides) | Rascunho | Em `entrega/Radar de Expansão.pptx`. Falta a revisão de quem conduz o projeto |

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
- 13/12/2026: ranking refeito com sete critérios. Renda do Censo 2022 ingerida (27 lotes), estabilidade econômica e ritmo de abertura calculados, pesos novos carregados.
- 13/12/2026: renda do Censo 2010 carregada como referência, com a variação nominal e real até 2022. O IPCA passou a vir da série histórica (tabela 1737), desde 2000.
- 13/12/2026: workflow `radar-expansao-atualizacao-semanal` criado, testado e publicado no n8n (segunda-feira às 06:30). Exportado em `n8n/`.
- 13/12/2026: `silver.atualizar()` passou a regravar só as linhas que mudaram.
- 13/12/2026: dashboard em Streamlit escrito e conferido no navegador. Prints em `docs/img/`.
- 13/12/2026: teste de idempotência do workflow do n8n (três execuções no mesmo dia, sem registro duplicado) e agendamento passado para diário durante a avaliação.
- 13/12/2026: revisão externa da entrega, em [docs/avaliacao.md](docs/avaliacao.md). Corrigidos os pontos técnicos: a gold só troca de ano de referência com as 27 UFs completas, a bronze recusa resposta vazia ou fora do formato (no Python e no n8n), a renda não recua para o Censo anterior, a consulta por cidade ganhou busca, todas as cidades e o PIB total, e o ritmo de abertura passou a ser descrito como variação líquida.
- 13/12/2026: revisão de UX em [docs/revisao-ui-ux.md](docs/revisao-ui-ux.md). Aplicado: ramo e recorte acima das abas, comparação dos pesos dos seis ramos, leitura do momento por ramo com os gatilhos da regra, gráficos lado a lado em cartões com datas em português, abas com nomes curtos e prints do README refeitos. O `.mcp.json` passou a ser ignorado pelo git.
- 13/12/2026: segunda rodada de revisões ([docs/reavaliacao.md](docs/reavaliacao.md) e [docs/revisao-ui-ux.md](docs/revisao-ui-ux.md)). Corrigidos: o print de recomendação do README, que tinha sido salvo em branco; a validação da bronze, que agora confere os períodos pedidos; a cobertura por classe do CNAE na gold; e a aba de cidades, que passou a seguir o recorte do topo.
- 13/12/2026: terceira rodada de revisões ([docs/terceira-revisao.md](docs/terceira-revisao.md)). A validação da bronze passou a conferir série por série e classe por classe, e a tela lista pelo nome as cidades com porte mínimo que ficaram fora por falta de dado.

## Situação do banco em 13/12/2026

- 95 MB usados de 500 MB. Eram 68 MB: a transformação regravava todas as linhas da silver a cada execução. Corrigido em 13/12/2026: agora só regrava a linha que mudou.
- As 18 tabelas existem. A bronze tem 228 lotes: 220 do IBGE (5.571 municípios, população, Censo, renda de 2010 e de 2022, PIB, IPCA e unidades locais das seis verticais) e 8 do BCB (Selic e câmbio desde 2000, contando os 2 da primeira atualização pelo n8n).
- Silver: 5.571 municípios, 128.132 linhas de população, 122.540 de PIB, 11.135 de renda dos dois Censos, 100.260 de unidades locais e 16.934 de indicadores macro.
- Gold: 5.571 municípios em `indicadores_municipio`, 324 meses em `contexto_macro` e 3.424 linhas em `ranking_expansao` (687 cidades nas verticais com porte mínimo de 50 mil habitantes e 338 nas de 100 mil).
- Boa Esperança do Norte (MT) é o único município sem PIB, sem renda e sem crescimento, e fica fora dos rankings.
- `ops.log_execucoes` tem três registros de `carga_inicial`: dois com erro, pela instabilidade do BCB, e o último com sucesso.
- `ops.log_execucoes` tem 27 registros de sucesso, de 19/11 a 13/12, e 2 de erro, ambos de 19/11 (testes).
- O projeto não pausou por inatividade: o ping diário cumpre o papel.

## O ranking com sete critérios

Refeito em 13/12/2026, depois da decisão de considerar saturação do mercado e histórico da cidade e de variar o peso da renda por ramo.

- **O que mudou:** a renda passou a ser o rendimento domiciliar por pessoa do Censo 2022. Entraram a estabilidade econômica (oscilação do PIB em 10 anos) e o ritmo de abertura de concorrentes (2022 a 2024). O teto no percentil 95 saiu, porque só existia para conter o PIB per capita.
- **O topo mudou de perfil.** As cidades de mineração e royalties saíram: Parauapebas caiu do 1º lugar para posições entre 37ª e 132ª, exceto em farmácias, onde é a 7ª (renda pesa 5 e a cidade cresce muito). Maricá e Camaçari ficaram abaixo da 40ª em todos os ramos.
- **As listas ficaram diferentes entre si:** 15 cidades diferentes ocupam os 30 lugares do top 5, com quatro líderes: São José (SC) em farmácias, clínicas odontológicas e pet shops, Boa Vista (RR) em academias, Chapecó (SC) em alimentação e Parnamirim (RN) em idiomas.
- **Ponto a olhar:** em academias, Boa Vista e Manaus entram no top 5 com nota de renda baixa (34 e 27), puxadas por crescimento, estabilidade e pouca concorrência. Se parecer errado para o ramo, o ajuste é subir o peso da renda ou criar um piso de renda.
- **Evolução da renda (referência, fora da nota):** entre 2010 e 2022 a inflação foi de 106,1%. A renda real subiu 26% na mediana dos municípios e caiu em 501. Boa Vista (-9,8%) e Manaus (-15,6%), que aparecem no top 5 de academias, perderam poder de compra. Seis municípios criados depois de 2010 não têm o dado.
- **Conferência:** os valores batem com a exploração (Maricá: renda de R$ 1.707,99 e oscilação de 64,1. Mediana da oscilação acima de 50 mil habitantes: 7,6). Nenhum fato de renda sem `bronze_id` válido.

## O que o primeiro ranking mostrou

Registro do ranking anterior, com cinco critérios e renda pelo PIB per capita. Foi o que motivou a mudança acima.

O ranking roda e os números batem com a exploração de novembro (mediana do PIB per capita de R$ 29.454 e crescimento mediano de 0,13% e 0,72% ao ano). Mas o resultado tem um problema de negócio que precisa de decisão:

- **Parauapebas (PA) lidera cinco das seis verticais**, e o topo de todas tem cidades de mineração, refino, polo industrial ou royalties: Camaçari (BA), Maricá (RJ), Araucária (PR), Duque de Caxias (RJ), Barcarena (PA), Serra (ES).
- **A causa é o critério de renda.** O PIB per capita dessas cidades é alto porque a produção é registrada nelas, e não porque o morador ganha mais. O teto no percentil 95 corta o exagero, mas a cidade continua com nota de renda acima de 90.
- **As listas das seis verticais ficaram parecidas.** A diferença entre elas vem quase só da concorrência.
- **Saída adotada:** trocar o indicador de renda pelo rendimento domiciliar per capita do Censo 2022 (agregado 10295) e manter o PIB per capita só como informação na tela.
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
- 13/12/2026: o ranking tem sete critérios (população, renda, crescimento estrutural, crescimento recente, estabilidade econômica, concorrência e ritmo de abertura). A renda vem do Censo 2022, e o peso dela varia por ramo (5 em farmácias, 20 a 30 nos outros). Pesos validados.
- 13/12/2026: o ritmo de abertura entra na nota como "menos é melhor", com peso 5.
- 13/12/2026: a evolução da renda (2010 a 2022) e a inflação do período aparecem só como referência na tela. Não são critério da nota.
- 13/12/2026: cidades que fogem do padrão (como Boa Vista e Manaus em academias, com renda baixa) continuam na lista e ganham observações no cartão, em qualquer ramo. Não há renda mínima.
- 13/12/2026: portes mínimos (50 mil e 100 mil habitantes), concorrência aproximada em clínicas odontológicas e pet shops, regra do sinal de momento e horário da atualização semanal (segunda-feira às 06:30) confirmados. As marcas de proposta saíram do PRD e do spec.
- 13/12/2026: o IPCA usa a tabela 1737 do IBGE. O lote da tabela 7060, citada no desafio, continua na bronze, e os valores das duas coincidem.

## Decisões pendentes

- [ ] Ativar RLS nas tabelas das camadas (defesa extra, hoje a chave pública não tem acesso aos schemas).
- [ ] Desativar o workflow `radar-expansao-ping-diario`, já coberto pelo registrado.
- [ ] Limpar as 4 linhas de teste de `ops.log_execucoes` (ids 1 a 4).

## O que falta para a entrega

2. Opcional: acrescentar ao README o print de uma execução agendada do workflow (ele roda todo dia às 06:30). Os prints atuais são de uma execução manual.
6. Depois da avaliação, voltar o agendamento do workflow para semanal.
3. Revisar os registros de `prompts/`, que foram rascunhados pela IA.
4. Revisar os 6 slides da apresentação, que estão em `entrega/`. Em 13/12/2026 os textos foram ajustados (agendamento diário temporário, data do cenário econômico) e os seis slides foram conferidos em imagem, renderizados pelo PowerPoint.
7. Pontos da revisão externa ainda abertos: contar na silver as linhas rejeitadas por código de município desconhecido, validar a instalação do zero num banco isolado e registrar um teste de leitura da tela em 30 segundos com uma pessoa de fora.
5. Trocar a senha do banco e atualizá-la no `.env`, na credencial do n8n e no Secret do Streamlit.

## Pontos de atenção para a transformação

- A série da meta da Selic (432) traz todos os dias do calendário e inclui datas futuras, até a próxima reunião do Copom (em 13/12/2026 ia até 27/01/2027). A silver deve descartar datas depois do dia da carga.
- O câmbio (10813) só tem dias úteis.
- O IPCA vem da tabela 1737 do IBGE, e o workflow semanal busca os meses novos nela.
- O caminho do IBGE no workflow semanal ainda não gravou um lote de verdade, porque não havia período novo. A primeira prova será o IPCA de dezembro, que o IBGE publica em janeiro.
- A API do BCB oscila: em 13/12/2026 devolveu HTTP 502 e 503 por cerca de 15 minutos. O workflow do n8n precisa tentar de novo e registrar a falha sem parar o resto.

## Recursos

| Recurso | Onde |
| --- | --- |
| Banco | Supabase, projeto `radar-expansao`, schemas bronze, silver, gold e ops |
| Credencial no n8n | `radar de expansao` (tipo Postgres) |
| Workflows no n8n | `radar-expansao-atualizacao-semanal`, `radar-expansao-ping-registrado`, `radar-expansao-ping-diario` |
| Senha do banco | Só no `.env` local e na credencial do n8n. Nunca no repositório |
| Material do curso | Pastas `desafio/` e `datacast/`, fora do git |
| Exploração | [docs/exploracao-apis.md](docs/exploracao-apis.md) e [exploracao/](exploracao/) |

O contêiner `radar-pg-teste`, usado no teste de carga, ficou na máquina anterior. A máquina atual não tem Docker.

## Para retomar

1. Ler este arquivo, o [prd.md](prd.md) e o [spec.md](spec.md).
2. Conferir que o `.env` tem a `DATABASE_URL` (string do session pooler) e que `uv run python` funciona.
3. Seguir pelo primeiro item dos próximos passos que ainda estiver aberto.
