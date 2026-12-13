# Radar de Expansão | Revisão Visual e de UI/UX (3ª Rodada — Parecer Final)

**Data:** 13/12/2026 · Revisão sobre `5d7fb31`  
**Escopo avaliado:** [src/app/main.py](../src/app/main.py), [.streamlit/config.toml](../.streamlit/config.toml), [docs/img/app-recomendacao.png](img/app-recomendacao.png), [docs/img/app-cenario.png](img/app-cenario.png), [README.md](../README.md) e [prd.md](../prd.md).  
**Objetivo de negócio:** permitir que um diretor ou diretora de expansão entenda em **até 30 segundos** quais cidades priorizar, por que cada uma entrou no ranking, quais os pontos de atenção e se o momento econômico favorece investir agora.

---

## 1. Parecer Geral: Aprovado em UI/UX e Apresentação Visual

Todas as pendências visuais, de arquitetura de navegação e de microcopy levantadas nas duas rodadas anteriores foram **resolvidas e validadas**. A interface atingiu um nível de coesão estética, clareza metodológica e fluidez de navegação raro em aplicações Streamlit, cumprindo integralmente o objetivo executivo dos **30 segundos**.

### Checklist de verificação das correções implementadas

| Ponto verificado | Status | Evidência em `5d7fb31` |
| :--- | :---: | :--- |
| **P0 — Screenshot `app-recomendacao.png` no README** | ✅ Resolvido | Imagem recapturada após renderização completa: mostra cabeçalho azul-marinho, filtros no topo + pílula `338 cidades avaliadas`, card de Momento Econômico com `acima de 4,5% · ▲ subindo em 3 meses` em linha única (`white-space: nowrap`, `.kpi { flex: 0 1 215px }`) e o cartão completo de Parnamirim (RN). |
| **P1 — Unificação do recorte global com a aba `Cidades`** | ✅ Resolvido | Removidos os seletores duplicados de Região/Estado na Aba 3. Agora o título anuncia dinamicamente `Consulta por cidade: <local>`, respeita o recorte escolhido no topo da tela e explica na legenda que inclui municípios abaixo do porte mínimo do ramo. |
| **P1 — Padronização de containers brancos arredondados** | ✅ Resolvido | Tanto a tabela da aba `Cidades` (`bloco_cidades`) quanto o gráfico de barras horizontais (`bloco_regioes`, com `paper_bgcolor="rgba(0,0,0,0)"`) agora usam o mesmo padrão de cartão branco com `border-radius: 14px` e borda `#e3e7ee` das demais abas. |
| **P1 — Responsividade mobile e gráficos lado a lado** | ✅ Resolvido | Adicionado `.escopo { margin-top: 4px; }` em `@media (max-width: 640px)` e `nticks=4` nos 3 gráficos lado a lado da aba `Cenário`. |
| **P2 — Redução de sobrecarga horizontal na tabela `Cidades`** | ✅ Resolvido | Função `com_ano()` incorporou os anos diretamente nos títulos (`População 2026`, `PIB 2023 (R$ mil)`, `Renda por pessoa 2022 (R$/mês)`), enxugando a tabela de 13 para **11 colunas** sem perda de informação. |
| **P2 — Rotulagem do gráfico regional como panorama nacional** | ✅ Resolvido | Título atualizado para *"Panorama do Brasil: onde estão as cidades com PIB per capita acima da média do próprio estado"* + legenda explícita de que o gráfico não muda com o recorte nem com a busca. |
| **P3 — Concordância verbal, transparência e README** | ✅ Resolvido | Singular/plural tratado em `"1 cidade"` / `"Apenas uma cidade..."`, contagem de cidades acima do porte excluídas por falta de dado (`sem_dado`), badge do IPCA explicitando `"em 3 meses"`, nota do PIB citando `"média geométrica"` e `README.md` alinhado para `"até 5 cidades"`. |

---

## 2. Observações Residuais (Não bloqueantes / Polimento opcional)

Restaram apenas três detalhes sutis de borda, nenhum deles bloqueante para a entrega:

1. **Ordem das verificações quando `do_ramo.empty` por falta de dados (`src/app/main.py`, linhas 364–372):**
   - Hoje, se `do_ramo.empty` for verdadeiro (`L364`), a função exibe `"Nenhuma cidade desse recorte atinge o porte mínimo do ramo"` e dá `return` **antes** de verificar `if sem_dado > 0:` (`L370`).
   - *Impacto:* Nos dados atuais das 27 UFs isso nunca ocorre (toda UF com cidade acima do porte mínimo tem dados completos, pois o único município sem dados — Boa Esperança do Norte/MT — está abaixo de 50 mil hab.). Porém, em um cenário futuro em que a única cidade grande de um estado ficasse sem dado em algum critério, a mensagem diria que nenhuma atingiu o porte mínimo em vez de avisar que ficou fora por falta de dado. Além disso, o PRD (seção 5.4, linha 129) menciona listar cidades elegíveis excluídas como `"sem dado suficiente"` (nomeando-as se existirem).
   - *Ajuste simples (se quiser blindar):* Mover a exibição de `if sem_dado > 0` para antes do `return` de `do_ramo.empty` (ou diferenciar a mensagem de `do_ramo.empty` quando `sem_dado > 0`).

2. **Badge longo do IPCA no celular muito estreito (`<= 420px`) (`src/app/main.py`, linhas 62 e 111–114):**
   - Para acomodar `"acima de 4,5% · ▲ subindo em 3 meses"` em desktop sem quebrar linha, foi adicionado `.kpi .delta { white-space: nowrap; }` (`L62`).
   - *Impacto:* Em desktop ficou excelente (visível em `app-recomendacao.png`). Em celulares estreitos (`360px–390px`), os três `.kpi` dividem a mesma linha (`flex: 1 1 30%`, ~`105px` cada), e o badge com 36 caracteres + `white-space: nowrap` (~`195px` em `11px`) força o KPI central a alargar além de `30%`, fazendo o 3º KPI (`Dólar`) quebrar sozinho para uma segunda linha.
   - *Ajuste simples (opcional):* Dentro de `@media (max-width: 640px)`, adicionar `.kpi .delta { white-space: normal; }` (ou empilhar `.kpi { flex: 1 1 100%; }` / `1 1 45%` no mobile).

3. **Singular/plural na legenda interna da tabela de `Cidades` (`src/app/main.py`, linha 460):**
   - Enquanto as linhas `358`, `368`, `371` e `481` ganharam tratamento natural de singular/plural, a linha `460` ainda manteve `f"{numero(len(dados))} cidade(s). Clique no título de uma coluna para ordenar."` quando a busca retorna 1 único município. Detalhe puramente cosmético.

---

## 3. Conclusão

Do ponto de vista de **UI/UX, hierarquia visual, navegação e aderência ao objetivo de negócio**, o dashboard está **pronto para entrega e apresentação executiva**:
- Responde em menos de 30 segundos **onde expandir**, **por quê**, **quais os riscos/outliers** e **se o momento macro favorece**.
- Mantém unidade visual (tipografia, paleta marinho/azul/âmbar, cartões brancos sobre `#f4f6f9`, datas e números em padrão brasileiro) em todas as 4 abas.
- As duas capturas do `README.md` (`app-recomendacao.png` e `app-cenario.png`) agora refletem fielmente a versão atualizada do produto.
