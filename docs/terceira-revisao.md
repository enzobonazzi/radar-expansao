# Radar de Expansão | Terceira revisão

13/12/2026 · [Segunda rodada](reavaliacao.md) · Revisão de `5d7fb31`, igual ao HEAD remoto na conferência.

**O print voltou a ter conteúdo, a consulta respeita o recorte e a Gold exige todas as combinações de UF e classe.** Para fechar a entrega, falta anexar o print do n8n. Antes da próxima carga, recomendo corrigir a validação de séries incompletas descrita abaixo.

## Retestes

| Item | Resultado observado |
|---|---|
| README e interface | O PNG de recomendação passou de uma para 9.393 cores. A tabela passou de 13 para 11 colunas, com anos nos títulos. O gráfico regional indica que cobre o Brasil. A tela explica a média geométrica e a janela de três meses do IPCA. |
| Streamlit | Compilação e AppTest passaram nos seis ramos e nas seis opções de consulta. Brasil exibiu 5.571 municípios, AC exibiu 22 e SC exibiu 295. Sul mostrou apenas PR, RS e SC. Buscar Chapecó em SC retornou também Águas de Chapecó. Academias no Acre mostrou uma recomendação no singular. |
| Bronze | Os 228 lotes passaram na função implantada com o endpoint. Ela rejeitou lista de séries vazia, série vazia e pedido de dois anos com apenas um retornado. Aceitou a amostra completa. |
| Gold | A função implantada contém a verificação de classes. Em cada ano de 2022 a 2024 encontrei 162 pares UF × CNAE com valores e 5.570 municípios por classe. O ranking tem 3.424 linhas, seis verticais e 27 UFs. |
| n8n | Os três JSONs são legíveis. O banco registra cinco sucessos e um erro. Após a falha 95761, a execução 95763 teve sucesso. O projeto identifica as seis execuções como manuais. Anexar ao README o print de uma execução agendada com horário e saída do nó final. |

## Falha reproduzida na Bronze

Esta consulta somente leitura retornou **true**. O segundo município não tem o campo obrigatório `serie`.

```sql
select bronze.resposta_valida(
  'pib',
  '[{"resultados":[{"series":[
    {"localidade":{"id":"1"},"serie":{"2022":"1","2023":"2"}},
    {"localidade":{"id":"2"}}
  ]}]}]'::jsonb,
  '/periodos/2022|2023/variaveis/37'
);
```

Em [sql/01_schemas_bronze.sql](../sql/01_schemas_bronze.sql#L87), a comparação com campo ausente produz NULL. Usar `jsonb_typeof(s -> 'serie') IS DISTINCT FROM 'object'` e exigir que o teste acima retorne false. Nenhuma das 72.408 séries inspecionadas na Bronze atual tinha esse problema.

O teste também passou quando o segundo município tinha apenas 2022. A função verifica os anos no conjunto da resposta. Para o CEMPRE, conferir a cobertura por classe e período antes de marcar o lote como completo. Se faltar uma classe inteira, a Gold conserva o ano anterior, mas a chave já gravada pode impedir a nova tentativa. Preservar ausências legítimas de municípios com histórico menor.

## Pendências menores

- A [recomendação](../src/app/main.py#L355) ainda pode confundir falta de dados com porte insuficiente. Testar um recorte em que todas as cidades acima do porte estejam sem renda. Listar os nomes e a causa da exclusão conforme o PRD.
- Com um único ano de CEMPRE, a regra documentada usa saldo zero. Sinalizar histórico insuficiente para evitar a interpretação de estabilidade observada. Hoje há três anos.
- O pitch não mudou desde a segunda revisão. Seguem as sugestões de usar “até cinco”, explicar a frequência temporária e datar os indicadores do slide 4.

Três agentes revisaram as mudanças. Os testes interativos foram locais e as consultas ao banco foram somente leitura. Não executei carga, transformação, agendamento ou inspeção visual do deploy público nesta rodada.
