# Radar de Expansão | Parecer de entrega

> **[Segunda revisão de b0f407f](reavaliacao.md)**. O parecer abaixo preserva o diagnóstico da primeira rodada.

13/12/2026 · Revisão de `4c2b24d` · [README](../README.md) · [PRD](../prd.md) · [Especificação](../spec.md)

**Recomendo fechar três pendências antes da entrega.** Exibir o PIB total e permitir consultar qualquer município, anexar o print de sucesso do n8n e disponibilizar o pitch. A arquitetura já sustenta uma demonstração com dados reais. O maior risco operacional é recalcular o ranking nacional com apenas parte das UFs atualizadas.

## Evidências verificadas

O HEAD remoto coincidiu com a revisão local. O código de `src/` compilou. No AppTest do Streamlit, os seis ramos, o filtro de MG e um recorte regional carregaram sem exceções ou mensagens de erro. O [endereço público](https://radar-expansao-xperiun.streamlit.app/) retornou HTTP 200 após redirecionamentos. O teste interativo foi local, sem confirmação visual da sessão pública.

Consultas somente leitura no banco configurado pelo projeto mostraram 220 lotes IBGE e 8 BCB, 5.571 municípios na Silver e na Gold, 324 meses e 3.424 entradas no ranking. Nenhum fato macro ficou sem referência à Bronze da fonte correspondente. Novembro de 2026 teve sinal de atenção e dezembro ainda estava sem sinal. Atualizar o retrato de 226 lotes em PROGRESSO.md ou datá-lo como anterior às duas novas gravações.

| Ramo | Elegíveis | Líder nacional |
|---|---:|---|
| Academias | 338 | Boa Vista (RR) |
| Alimentação | 687 | Chapecó (SC) |
| Farmácias | 687 | São José (SC) |
| Idiomas | 338 | Parnamirim (RN) |
| Odontologia | 687 | São José (SC) |
| Pet shops | 687 | São José (SC) |

Todos os ramos cobrem 27 UFs. Os 42 pesos conferem com o PRD e somam 100 por ramo. Em 333 linhas, refazer a média com as notas já arredondadas muda o resultado exibido em um décimo. A diferença máxima antes do arredondamento dessa média foi 0,085 ponto. O [SQL](../sql/07_gold_atualizar.sql#L209) usa percentis com precisão integral. Explicar isso na tela para quem conferir a conta.

## Revisão das oito etapas

| Etapa | Parecer | Evidência e crítica |
|---|---|---|
| 1. Planejamento | Atende com ressalvas | O planejamento em `880f792` antecede o DDL em `5b29171`. Cliente, perguntas, regras e escopo estão definidos. Os dois registros originais em [prompts](../prompts/README.md) ainda se declaram rascunhos. Vincular os sete critérios do PRD a evidências. |
| 2. APIs | Atende | [Exploração](../docs/exploracao-apis.md) cobre localidades, população, PIB, IPCA, Selic e câmbio. Os ensaios de 94.707 e 100.278 valores delimitam uma faixa. Para afirmar o teto exato, registrar as chamadas de fronteira e a data. |
| 3. Bronze | Atende com ressalvas | [Ingestão](../src/ingestao/comum.py#L48) usa requests, timeout, retentativas, JSONB e metadados. Lotes por UF e janelas BCB limitadas. Há um lote 7060 na Bronze, mas a instalação nova usa 1737/63. Incluir comparação reproduzível com 7060/63 no período comum para demonstrar aderência ao enunciado. |
| 4. Silver | Atende com ressalvas | [Função SQL](../sql/06_silver_atualizar.sql#L90) achata, tipa, trata ausências, deduplica e alimenta dimensões e fatos. Os joins podem descartar códigos desconhecidos. A especificação deve distinguir a linhagem dos fatos daquela das dimensões. |
| 5. Gold | Atende ao mínimo | As três tabelas requeridas estão populadas. A renda do Censo evita usar produção local como renda familiar. A comparação de períodos incompletos e a interpretação do CEMPRE exigem ajustes descritos abaixo. |
| 6. n8n | Parcial | [Exportação](../n8n/radar-expansao-atualizacao-semanal.json) com agendamento diário às 06h30 durante a avaliação. Há três sucessos registrados. Falta o print e ainda não há prova de ingestão automática de período novo do IBGE. |
| 7. Streamlit | Parcial | [Consulta](../src/app/main.py#L358) oferece listas limitadas, população e PIB per capita. Faltam PIB total e acesso universal por município. Ranking, filtros, pesos, avisos de aproximação e séries macro estão presentes. |
| 8. GitHub e README | Atende | 32 commits, dois prints do app, link, arquitetura, instalação e relato de IA. O Git acompanha .env.example e ignora .env. Decidir o destino do .mcp.json local. Registrar versões testadas e conferir se SQLAlchemy ainda é necessário. |

## Entregáveis e ordem das correções

O repositório e o banco têm evidências diretas. Para fechar os outros três entregáveis, seguir esta ordem.

1. **Dashboard.** Em [main.py](../src/app/main.py#L381), incluir “Todas as cidades”, busca por município e UF, filtro de região, PIB em R$ mil, ano efetivo e aviso da população interpolada. Testar uma cidade fora do top 20 e outra sem PIB. Tratar ranking vazio antes de formatar a data na linha 431. As demais abas devem continuar acessíveis.
2. **Workflow.** Em `ops.log_execucoes`, a execução 95657 gravou dois lotes. 95686 e 95687 reconheceram os mesmos dois, sem novas gravações. Todas terminaram com 3.424 posições e zero falhas. Anexar ao README um print do n8n com horário, identificador e resultado do nó final, preferencialmente de uma execução agendada. Evitar expor a conexão. O estado visual verde sozinho pode ocultar erro tratado pelo fluxo.
3. **Pitch.** [PROGRESSO.md](../PROGRESSO.md#L25) menciona um rascunho. Não encontrei arquivo ou link no repositório. Disponibilizar até seis slides com problema do cliente, solução, arquitetura, top 5 de um ramo com data e motivos, revisão da IA e próximos passos. Em academias, explicar por que Boa Vista lidera apesar do alerta de renda e qual validação de campo precederia o investimento.

## Riscos técnicos e testes de aceite

Os cenários abaixo vêm da leitura do código. Não foram provocadas falhas em produção.

| Prioridade | Cenário e impacto | Correção e teste |
|---|---|---|
| Alta | [Gold, linhas 69–80 e 181–207](../sql/07_gold_atualizar.sql#L69). O ano máximo global de PIB ou CEMPRE pode excluir UFs atrasadas e alterar percentis de todas as outras. A média estadual pode misturar anos. | Publicar somente depois de validar a cobertura do período. Simular 26 UFs atualizadas, preservar a versão nacional anterior e liberar a nova após completar a última UF. |
| Alta | [Python](../src/ingestao/carga_inicial.py#L42) e n8n, nós de montagem e gravação. Um HTTP 200 com JSON vazio ou incompleto pode ocupar a chave que sinaliza cobertura. | Preservar a resposta bruta e controlar validade separadamente. Simular lista vazia, objeto de erro e período ausente. A próxima execução deve recuperar o lote sem sobrescrever a Bronze. |
| Média | A preparação de metadados do IBGE pode interromper o BCB antes do tratamento por lote. A janela BCB inclui o último dia salvo. | Isolar fontes, registrar falha parcial e contar inserções pelo retorno real. Simular indisponibilidade de /periodos e repetir em dois dias sem cotação nova. |
| Média | [Silver](../sql/06_silver_atualizar.sql#L124) pode perder códigos sem dimensão e converter texto inesperado em nulo. | Contar rejeições por lote. Testar código desconhecido, marcadores previstos, número negativo e texto inválido. Verificar linhagem de localidades e área separadamente. |
| Média | [Renda](../sql/07_gold_atualizar.sql#L47) pode recuar para 2010 se faltar 2022. Nenhuma linha atual do ranking apresentou ano diferente de 2022. | Exigir o ano de referência e listar excluídos por motivo. Remover 2022 de uma amostra isolada e conferir a exclusão. |
| Média | [CEMPRE](../sql/07_gold_atualizar.sql#L198) mede saldo entre dois estoques. Dez aberturas e oito fechamentos produzem saldo dois. | Usar “variação líquida de unidades por 100 mil habitantes” no PRD, na tela e no pitch. Manter os avisos de aproximação em odontologia e pet shops. |

## Parecer pelas seis dimensões

- **Planejamento — forte.** Trocar a promessa de cinco cidades por “até cinco” em recortes restritos. Academias no Acre têm apenas uma elegível.
- **Arquitetura — forte.** A transformação SQL é compartilhada. Acrescentar um exemplo auditável de uma nota até os lotes de origem.
- **Funcionamento — evidência parcial.** Banco populado e testes locais positivos. Não executei nova carga, reconstrução ou chamadas às duas APIs. Validar a instalação limpa em banco isolado.
- **Automação — evidência parcial.** A repetição no mesmo dia foi comprovada. O agente simulou a seleção de PIB novo para MG. Falta demonstrar o ciclo agendado com publicação real do IBGE.
- **Entrega de valor — boa, com lacunas.** Separar visualmente classificação nacional e quantidade local. Pedir a um leitor que identifique em 30 segundos a cidade, dois motivos e um risco. Registrar o resultado.
- **Uso de IA — bem documentado, sujeito à revisão do autor.** A troca de PIB por renda mostra crítica concreta. Identificar nos registros o que veio da IA, o que foi decidido pelo autor e o que foi testado. Evitar apresentar reconstruções como transcrições literais.

## Como repetir a avaliação

Use o agente revisor (configuração local do Codex, fora do repositório) em uma sessão do Codex com agentes de projeto habilitados. Solicite um parecer por etapa e um para o pitch. Consolide os resultados com a revisão Git e a data do banco. O enunciado está em `desafio/desafio.md` e fica fora do Git.
