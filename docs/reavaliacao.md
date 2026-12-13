# Radar de Expansão | Segunda revisão

> [Terceira revisão de 5d7fb31](terceira-revisao.md) com o reteste das correções. O texto abaixo registra a situação anterior.

13/12/2026 · De `4c2b24d` a `b0f407f` · [Parecer inicial](avaliacao.md) · [Revisão de UX](revisao-ui-ux.md)

**O dashboard passou nos testes funcionais locais. A entrega ainda precisa de duas evidências visuais.** O print de recomendação do README está branco e falta o print do n8n. O pitch agora está versionado e os 18 lugares do seu quadro de ranking conferem com o banco. A proteção contra cargas incompletas melhorou, mas ainda aceita séries sem dados.

## O que mudou nas oito etapas

| Etapa | Resultado | Conferência |
|---|---|---|
| 1. Planejamento e IA | Melhorou | O PRD prevê até cinco cidades, explica o saldo do CEMPRE e descreve o ano de referência. Revisar os rascunhos de prompts e separar as decisões do autor das sugestões da IA. |
| 2. Exploração | Aprovada | Executei `uv run python -m exploracao.comparar_ipca`. Nos 83 meses comuns de jan/2020 a nov/2026, nenhuma divergência entre 7060 e 1737. O teste requer os dois lotes no banco. |
| 3. Bronze | Parcial | Python e n8n compartilham a validação. Os 228 lotes existentes passam pela função. A lista vazia é recusada. O teste abaixo demonstra o limite da verificação. |
| 4. Silver | Aprovada com ressalvas | A dimensão de verticais ganhou leitura econômica por ramo e a especificação inclui um exemplo de rastreio. Corrigir a divergência entre as linhas 165 e 358 da spec sobre bronze_id nas dimensões. Ainda faltam contadores de códigos rejeitados nos joins. |
| 5. Gold | Melhorou | A referência comum evita misturar anos de PIB e usar renda antiga para um município isolado. Há 5.571 municípios, um único ano de PIB e um único ano de renda entre os valores disponíveis. Os seis rankings cobrem 27 UFs. |
| 6. Automação | Evidência parcial | Quatro sucessos em ops.log_execucoes. A execução 95726 pediu dois lotes, reconheceu ambos, registrou zero falhas e 3.424 posições. O log indica população de 2026, PIB de 2023 e unidades de 2024. Falta provar visualmente uma execução agendada e observar a chegada de um novo período do IBGE. |
| 7. Streamlit | Aprovado nos testes locais | Compilação e AppTest sem exceções nos seis ramos e nas seis opções de consulta. O endereço público respondeu HTTP 200. O teste de interação foi local. |
| 8. GitHub e README | Parcial | HEAD remoto igual ao local. O README inclui o pitch e os links do app. A imagem de recomendação regrediu, conforme detalhado abaixo. |

## Antes de entregar

1. **Refazer o print do [README, linha 75](../README.md#L75).** A imagem de 1.440 × 1.000 contém uma única cor, branco puro. Capturar após aparecerem filtros, sinal e cidades. Abrir o README renderizado para conferir os dois prints.
2. **Anexar o print do n8n.** Mostrar horário, identificador e resultado do nó final com transformação concluída. A execução 95726 permite localizar uma execução bem-sucedida. Confirmar o tipo de disparo na interface. Atualizar também a tabela de PROGRESSO.md, que ainda cita uma única execução.
3. **Revisar o [pitch](../entrega/Radar%20de%20Expans%C3%A3o.pptx).** Os seis slides cobrem os temas pedidos. No slide 2, usar “até cinco cidades”. No slide 3, explicar a agenda diária temporária e a semanal prevista. Datar o cenário econômico do slide 4 como novembro de 2026. Conferi o conteúdo textual e a classificação, sem inspeção visual da apresentação renderizada.

## Teste de integridade reproduzido

Consulta somente leitura no banco do projeto, sem inserir lotes.

```sql
select bronze.resposta_valida('pib', '[]') as vazio,
       bronze.resposta_valida('pib', '[{}]') as sem_resultados,
       bronze.resposta_valida('pib', '[{"resultados":[{"series":[{}]}]}]') as serie_sem_dados;
```

Retornos observados, na ordem, **false, null e true**. O terceiro caso pode ocupar a chave de um pedido sem trazer um único valor. Os 228 lotes passaram pela verificação estrutural atual, o que por si só não garante cobertura integral. Não identifiquei perda efetiva no ranking atual.

- **Alta prioridade.** Em [Bronze](../sql/01_schemas_bronze.sql#L56), garantir retorno booleano, percorrer as séries e verificar os períodos solicitados antes de considerar uma chave coberta. Testar duas competências pedidas com uma só devolvida. A segunda deve continuar disponível para nova tentativa.
- **Alta prioridade.** Na [Gold](../sql/07_gold_atualizar.sql#L26), contar UFs com dados ainda permite promover um ano sem uma classe inteira do CEMPRE. Testar 27 UFs e apenas cinco das seis classes. Manter o período anterior até completar a cobertura por UF e classe. Exigir dois anos distintos para calcular variação líquida. O ensaio com 26 UFs está documentado na spec e não foi repetido nesta rodada.
- **Média prioridade.** Isolar falhas da descoberta de períodos do IBGE para preservar a carga do BCB. Registrar resposta vazia de metadados como anomalia no n8n.

## Reteste da interface

O seletor de ramo acima das abas, a comparação de pesos, as leituras por ramo, os gatilhos econômicos e os rótulos curtos atendem aos principais pedidos de UX. A consulta inicial mostrou 5.571 linhas e 13 colunas, incluindo PIB total em R$ mil, PIB per capita e anos. O filtro Sul e SC retornou 295 municípios. A busca por Chapecó encontrou também Águas de Chapecó. Boa Esperança do Norte apareceu sem PIB, como esperado. Uma busca sem correspondência exibiu aviso.

Ainda há três ajustes de clareza em [main.py](../src/app/main.py#L329).

- Com academias no Acre, a mensagem foi “Só 1 cidade(s) desse recorte atingem o porte mínimo”. Preferir “Apenas uma cidade atende aos critérios neste recorte”. Informar separadamente quem ficou fora por falta de dados.
- Com Acre no topo, a aba Cidades permitiu consultar SC. O gráfico regional também continua nacional quando a tabela é filtrada. Identificar filtros independentes e rotular o gráfico como “Brasil” ou sincronizar o recorte conforme a spec.
- A nota de interpolação omite que a média é geométrica. Explicitar o método e o intervalo de três meses usado na tendência de inflação. Conferir separadores numéricos em navegador estrangeiro e o layout em celular.

**Escopo da revisão.** Três agentes revisaram os arquivos em paralelo. A conferência principal usou consultas somente leitura, histórico Git, AppTest e inspeção dos arquivos. Não houve reprocessamento, alteração do banco, disparo do n8n ou teste cronometrado com usuário. Os pareceres anteriores permanecem como registro histórico.
