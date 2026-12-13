# Radar de Expansão | Revisão Visual e de UI/UX (2ª Rodada)

**Data:** 13/12/2026 · Revisão sobre `b0f407f` (após os ajustes de `1423806` e `a686c3b`)  
**Escopo avaliado:** [src/app/main.py](../src/app/main.py), [.streamlit/config.toml](../.streamlit/config.toml), [docs/img/app-recomendacao.png](img/app-recomendacao.png), [docs/img/app-cenario.png](img/app-cenario.png), [README.md](../README.md) e [prd.md](../prd.md).  
**Objetivo de negócio:** permitir que um diretor ou diretora de expansão entenda em **até 30 segundos** quais cidades priorizar, por que cada uma entrou no ranking, quais os pontos de atenção e se o momento econômico favorece investir agora.

---

## 1. Evolução desde a 1ª Revisão (O que foi corrigido e validado)

Praticamente todas as prioridades estruturais da primeira revisão foram implementadas com alta qualidade visual e arquitetural (mantendo os textos de negócio no banco via `silver.dim_vertical.leitura_momento`, sem `if` por vertical no código):

| Item da 1ª Revisão | Estado atual | Como ficou na interface |
| :--- | :---: | :--- |
| **Seletor de ramo preso dentro da Aba 1** | ✅ Resolvido | `escolher_recorte()` subiu para **acima das abas** (`L509`), logo abaixo do cabeçalho `.topo`. A troca de ramo atualiza simultaneamente o Momento Econômico, a Recomendação e o Cálculo da nota. |
| **Espaço vazio quando "Onde procurar = Brasil"** | ✅ Resolvido | A 3ª coluna agora exibe a pílula `.escopo` (`"338 cidades avaliadas no Brasil, com 100.000 habitantes ou mais"`), alinhada em altura (`margin-top: 28px`) aos dois `selectbox`. |
| **Momento Econômico sem leitura por ramo e gatilhos ambíguos** | ✅ Resolvido | Adicionada a linha contextual **Para `<ramo>`:** vinda da Gold, a explicação clara dos 3 gatilhos (`.gatilhos`), a tendência recente na inflação (`· ▲ subindo` / `▼ caindo`) e o badge verde consistente no Dólar (`+6,1%` abaixo do teto de `10%`). |
| **Comparação de pesos na aba "Cálculo da nota"** | ✅ Resolvido | Além da tabela do ramo atual, entrou a matriz comparativa **"Os pesos dos seis ramos, lado a lado"**, ambas envolvidas em cartões brancos arredondados (`bloco_pesos` e `bloco_comparativo`), mais a nota explicando a diferença de `0,1` por arredondamento. |
| **Consulta por cidade limitada ao Top 10/20 e sem PIB total** | ✅ Resolvido | Entraram busca livre por nome (`st.text_input`), filtro encadeado de **Região → Estado**, opção `"Todas as cidades"`, colunas `PIB (R$ mil)`, `Ano do PIB`, `Ano da população` e avisos dinâmicos de população interpolada e cidades sem PIB. |
| **Gráficos do Cenário Econômico soltos e com datas em inglês** | ✅ Resolvido | Em `docs/img/app-cenario.png` comprova-se o salto visual: os 3 gráficos agora ficam lado a lado em `st.columns(3)` dentro de cartões brancos arredondados (`border-radius: 14px`), com fundo transparente e datas `01/2022` (`%m/%Y`). |
| **Rótulos das abas para mobile e microcopy** | ✅ Resolvido | Abas enxutas (`Recomendação`, `Cálculo da nota`, `Cidades`, `Cenário`), título ajustado para *"até cinco cidades"*, aviso `st.info` para recortes com `< 5` cidades, observação do CNAE visível em todos os ramos e texto de *saldo de estabelecimentos* no ritmo de abertura. |

---

## 2. Novos Achados e Pontos Pendentes de UI/UX (2ª Rodada)

Abaixo estão os pontos identificados na versão atual (`b0f407f`), ordenados por impacto visual e experiência de navegação:

### 2.1. Regressão crítica na imagem `docs/img/app-recomendacao.png` do README (Severidade: Crítica)
- **Onde:** [docs/img/app-recomendacao.png](img/app-recomendacao.png) referenciada em [README.md](../README.md#L75).
- **Evidência visual:** O arquivo atual tem apenas **6.489 bytes** (contra ~252 KB anteriormente) e é um **retângulo 100% branco puro**, capturado antes da hidratação do Streamlit. Quem abre o README no GitHub vê um espaço branco vazio no lugar da tela principal do produto, enquanto `app-cenario.png` logo abaixo renderiza perfeitamente.
- **Correção:** Refazer a captura de `app-recomendacao.png` após o carregamento completo dos filtros, do card de Momento Econômico e dos primeiros cartões de cidades.

### 2.2. Conflito de modelo mental entre o filtro global do topo e os filtros da aba "Cidades" (Severidade: Média)
- **Onde:** [src/app/main.py](../src/app/main.py#L330-L347) (`escolher_recorte`) vs. [L403-L418](../src/app/main.py#L403-L418) (`aba_cidades`).
- **Problema de UX:** O comentário e o README afirmam que *"Ramo e recorte ficam acima das abas e valem para a tela inteira"*. Porém:
  1. Se o diretor seleciona `Onde procurar: Estado -> MG` no topo e depois clica na aba **`Cidades`**, a aba abre mostrando **"Todas" as regiões e "Todos" os estados (5.571 cidades)**, ignorando o recorte `MG` ativo logo acima na mesma tela e apresentando **outros dois seletores repetidos** de `Região` e `Estado` alguns pixels abaixo.
  2. Na aba **`Cenário`**, os seletores `Ramo de negócio` e `Onde procurar` continuam visíveis no topo, mas mudar `Onde procurar` para um estado não altera nada nos gráficos macroeconômicos (que são nacionais), embora recarregue a página.
  3. No final da aba **`Cidades`**, o gráfico de barras horizontais (*"Onde estão as cidades com PIB per capita acima da média do próprio estado"*, `L466-L475`) usa sempre `municipios` (Brasil inteiro) mesmo quando o usuário filtrou uma Região ou UF logo acima, sem indicar no título que o gráfico é nacional.
- **Sugestão:**
  - Na aba **`Cidades`**, ou inicializar/sincronizar o recorte com o filtro do topo, ou deixar explícito no subtítulo da aba que se trata da **base nacional completa (5.571 municípios, sem filtro de porte mínimo do ramo)** — diferenciando-a das cidades elegíveis do topo.
  - Rotular o gráfico final como Panorama Nacional (*"...por região do Brasil"*).

### 2.3. Gráfico de barras da aba "Cidades" ficou sem o cartão branco arredondado e quebra os 3 gráficos do "Cenário" em telas intermediárias (Severidade: Média)
- **Onde:**
  - Gráfico de barras em [src/app/main.py](../src/app/main.py#L469-L475).
  - Colunas do Cenário em [src/app/main.py](../src/app/main.py#L483-L490).
- **Problema 1 (Inconsistência visual na Aba 3):** Enquanto as tabelas da Aba 2 e os 3 gráficos da Aba 4 ganharam `st.container(border=True, key="bloco_...")` com `border-radius: 14px` e `paper_bgcolor="rgba(0,0,0,0)"`, o gráfico de barras no rodapé da Aba 3 (`aba_cidades`) continuou com `paper_bgcolor="#ffffff"` direto sobre `#f4f6f9`, sem container arredondado e sem borda `#e3e7ee`.
- **Problema 2 (Responsividade em notebooks/tablets de `768px` a `1100px`):** Na Aba 4 (`aba_cenario`), `st.columns(3)` mantém 3 colunas lado a lado até o breakpoint nativo do Streamlit (~`640px`). Entre `650px` e `1050px` (tablets e janelas divididas), cada coluna fica com ~`200px–280px` de largura: os títulos (`"Inflação em 12 meses (IPCA, %)"`) e os 6 ticks `01/2022` do eixo X ficam apertados ou inclinados.
- **Sugestão:**
  - Envolver o gráfico de barras da Aba 3 em `with st.container(border=True, key="bloco_regioes"):` com `paper_bgcolor="rgba(0,0,0,0)"` e `plot_bgcolor="rgba(0,0,0,0)"`, igualando o padrão visual das outras abas.
  - Adicionar no CSS uma media query para `@media (max-width: 1024px)` empilhando as colunas de gráficos ou reduzir `nticks=4` nos gráficos de 3 colunas para nunca encavalar datas em telas médias.

### 2.4. Alinhamento da pílula `.escopo` no celular (`<= 640px`) (Severidade: Baixa)
- **Onde:** [src/app/main.py](../src/app/main.py#L94) (`.escopo { margin-top: 28px; }`).
- **Problema:** Em desktop, `margin-top: 28px` é perfeito porque compensa a altura do rótulo (`label`) dos dois `st.selectbox` vizinhos. Porém, em mobile (`<= 640px`), o Streamlit empilha as 3 colunas verticalmente: a pílula `.escopo` fica com um buraco vazio de `28px` acima dela entre o seletor `"Onde procurar"` e o card `"Momento de atenção"`.
- **Sugestão:** Dentro de `@media (max-width: 640px)`, adicionar `.escopo { margin-top: 4px; }`.

### 2.5. Sobrecarga horizontal na tabela de 13 colunas da aba "Cidades" e locale de decimais (Severidade: Baixa)
- **Onde:** [src/app/main.py](../src/app/main.py#L441-L457).
- **Problema:**
  - A tabela passou de 10 para **13 colunas**, incluindo duas colunas inteiras repetitivas (`Ano da população` = `2026` em todas as linhas; `Ano do PIB` = `2023` em todas as linhas). Em telas de notebook (`1280px–1366px`), essas duas colunas extras empurram `Renda por pessoa` e `Renda real 2010-2022` para fora da área visível, exigindo rolagem horizontal. Como a verificação da Gold já garante um único ano de referência nacional para população e PIB, informar o ano diretamente no cabeçalho da coluna (ex.: `População (2026)` e `PIB 2023 (R$ mil)`) economiza duas colunas inteiras e elimina scroll horizontal desnecessário, mantendo o dado explícito!
  - Nas taxas percentuais (`crescimento_estrutural_aa`, `crescimento_recente_aa`, `renda_variacao_real_pct`), o uso de `format="localized"` faz com que `1.20` vire `1,2` (sem casas fixas quando termina em zero) e depende do idioma do navegador do avaliador (em navegador configurado em inglês, exibe `273,952` e `1.25`).

### 2.6. Pequenos refinamentos de Microcopy (Severidade: Baixa)
1. **Pluralização e clareza em recortes pequenos (`L353` e `L363`):**
   - Evitar `"1 cidade(s) ... atingem"` (ex.: *Academias* no *AC*). Trocar por singular/plural natural: `"Apenas 1 cidade desse recorte atinge..."` vs `"Só X cidades desse recorte atingem..."`.
2. **Transparência nos detalhes metodológicos (`L257` e `L461`):**
   - No badge do IPCA (`"acima de 4,5% · ▲ subindo"`), não fica explícito ao leitor que `"▲ subindo"` compara o IPCA 12m atual contra **3 meses atrás** (`iloc[-4]`). Vale mencionar na linha `.gatilhos` ou como `title`/tooltip HTML na tag `.delta`.
   - Na nota de rodapé da aba `Cidades` (`L461`), trocar *"usa a média entre o ano anterior e o seguinte"* por *"usa a média geométrica entre o Censo 2022 e a estimativa de 2024"*, alinhando 100% com o `spec.md` e o `README.md`.
3. **Texto de `README.md` (`L5`, `L47`, `L73`):**
   - O cabeçalho do app e o `prd.md` já foram atualizados para **"até cinco cidades"**, mas o `README.md` ainda afirma **"recebe 5 cidades recomendadas"** (`L5`, `L47`, `L73`).

---

## 3. Resumo de Prioridades para o Fechamento Visual

| Prioridade | Ação recomendada | Onde |
| :--- | :--- | :--- |
| **P0 (Bloqueante)** | Refazer o screenshot `docs/img/app-recomendacao.png` (atualmente 100% branco) e conferir renderização no `README.md`. | `docs/img/app-recomendacao.png` |
| **P1 (Polimento UI)** | Envolver o gráfico de barras da aba `Cidades` em `st.container(border=True, key="bloco_regioes")` transparente, ajustar `.escopo { margin-top: 4px; }` no mobile e usar `nticks=4` nos 3 gráficos lado a lado da aba `Cenário`. | `src/app/main.py` |
| **P2 (Clareza UX)** | Incorporar os anos nos títulos das colunas (`População (2026)`, `PIB 2023 (R$ mil)`) reduzindo de 13 para 11 colunas na aba `Cidades`, esclarecer que a aba `Cidades` consulta toda a base nacional (5.571 municípios) e rotular o gráfico de barras como panorama Brasil. | `src/app/main.py` |
| **P3 (Texto fino)** | Ajustar concordância de `"1 cidade"`, explicitar janela de 3 meses na seta do IPCA, citar `"média geométrica"` na nota do PIB per capita e alinhar `"até cinco cidades"` no `README.md`. | `src/app/main.py` e `README.md` |
