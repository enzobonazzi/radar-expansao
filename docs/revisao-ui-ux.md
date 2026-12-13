# Radar de Expansão | Revisão Visual e de UI/UX

**Data:** 13/12/2026  
**Escopo avaliado:** [src/app/main.py](../src/app/main.py), [.streamlit/config.toml](../.streamlit/config.toml), [docs/img/app-recomendacao.png](img/app-recomendacao.png), [docs/img/app-cenario.png](img/app-cenario.png), [prd.md](../prd.md) e [desafio/desafio.md](../desafio/desafio.md).  
**Objetivo de negócio:** permitir que um diretor ou diretora de expansão entenda em **até 30 segundos** quais cidades priorizar, por que cada uma entrou no ranking, quais os pontos de atenção e se o momento econômico favorece investir agora.

---

## 1. Diagnóstico Geral (O que já está excelente)

Visualmente, o projeto foge completamente da aparência padrão ("cara de protótipo") do Streamlit e entrega uma estética limpa, executiva e orientada a produto:

1. **Identidade visual e hierarquia no topo (`.topo` e `.momento`):**
   - O cabeçalho azul-marinho (`#0f2742` → `#173a63`) estabelece marca (*Bússola Pública*), título, proposta de valor e metadados de confiança (fonte, data/hora da última atualização e cadência semanal) sem poluir a leitura.
   - A faixa de **Momento Econômico** logo abaixo funciona como um *status bar* executivo: o selo semântico (`✓` verde, `!` âmbar, `✕` vermelho) com borda lateral colorida separa claramente o **"quando expandir"** do **"onde expandir"**, exatamente como definido no PRD.
2. **Design dos cartões de recomendação (`mostrar_cidade`):**
   - Excelente escaneabilidade em 30 segundos: posição em destaque à esquerda, nome + UF + posições nacional/estadual no centro e nota final (`75,9 /100`) com barra visual à direita.
   - Divisão em duas colunas equilibradas (`1.15fr` vs `1fr`): narrativa em linguagem natural à esquerda (*"Por que foi recomendada"*) e decomposição analítica dos 7 critérios com peso e barra de 0 a 100 à direita.
   - **Revelação progressiva (*progressive disclosure*):** manter os 7 números detalhados, evolução da renda 2010–2022 e PIB per capita dentro do `st.expander` evita sobrecarga cognitiva no primeiro olhar.
   - **Caixa de Observações (`.obs`):** o fundo âmbar suave (`#fff8e8`) destaca outliers (ex.: renda baixa para o ramo ou queda de renda real) sem expulsar a cidade do ranking, respeitando a autonomia do decisor.
3. **Cuidado com responsividade CSS:**
   - As *media queries* para `900px` e `640px` reorganizam o grid de 2 colunas para 1 coluna, ajustam os KPIs macroeconômicos e adaptam as barras de critérios para telas de celular.

---

## 2. Pontos de Atenção em Navegação, Fluxo e Objetivo de Negócio (UX)

### 2.1. Aba "Como a nota é calculada" perde o contexto e obriga troca de aba (Severidade: Alta)
- **Onde:** [src/app/main.py](../src/app/main.py#L336-L356) e [L433-L437](../src/app/main.py#L433-L437).
- **Problema:** Os seletores `Ramo de negócio` e `Onde procurar` ficam **dentro** da primeira aba (`Recomendação`), e não acima das abas. Quando a pessoa clica na aba `"Como a nota é calculada"`, a tela mostra apenas os pesos do ramo que estava selecionado na aba 1 (`Como a nota de Escolas de idiomas é calculada`), sem permitir trocar de ramo ali mesmo ou comparar os pesos entre as seis verticais.
- **Impacto na navegação:** Se o diretor quiser comparar por que *Farmácias* prioriza volume enquanto *Academias* prioriza renda, ele precisa fazer um "vai e volta" entre a Aba 1 e a Aba 2 repetidas vezes.
- **Sugestão:**
  - Mover o seletor de `Ramo de negócio` para **acima** do `st.tabs` (ou adicionar uma visão comparativa/seletor próprio na aba de cálculo), tornando claro que o ramo escolhido governa a experiência ou permitindo comparar as 6 verticais lado a lado.

### 2.2. Aba "Consulta por cidade" limita a exploração e omite o PIB total exigido (Severidade: Alta)
- **Onde:** [src/app/main.py](../src/app/main.py#L358-L395).
- **Problema 1 (Navegação restrita):** O seletor `"O que você quer ver"` só oferece recortes fechados (`head(10)` ou `head(20)`), exceto na visão de cidades médias acima da média estadual. Se um diretor de expansão quiser procurar uma cidade específica onde já tem interesse comercial (ex.: *"Quero ver os dados de Pouso Alegre - MG"* ou *"Itapetininga - SP"*), ele não consegue encontrá-la se ela não estiver no Top 10/20 daquele filtro. Também não há filtro por **Região**, embora o PRD (seção 7) preveja responder às perguntas 1 a 5 com filtro por estado e região.
- **Problema 2 (Objetivo do desafio):** A Etapa 7 do desafio pede explicitamente *"Os indicadores de cada município (população, PIB, PIB per capita)"*. A coluna `pib_mil_reais` já existe pronta em `gold.indicadores_municipio`, mas não está incluída no `st.dataframe` da consulta.
- **Problema 3 (Transparência do dado):** A legenda fixa diz `"PIB per capita de 2023, renda do Censo 2022..."` em texto estático (`L394`), sem usar os anos reais da tabela (`ano_pib`, `ano_populacao`) e sem indicar quando `populacao_pib_interpolada` foi aplicada.
- **Sugestão:**
  - Adicionar um campo de **busca textual por nome da cidade** (`st.text_input`), filtro opcional de **Região**, e uma opção `"Todas as cidades"` no seletor de visão.
  - Exibir a coluna de **PIB total** (formatada em R$ milhões/milhares para leitura executiva) ao lado do PIB per capita.

### 2.3. Leitura do Momento Econômico não contextualiza o impacto para o ramo escolhido (Severidade: Média)
- **Onde:** [prd.md](../prd.md#L136) e [prd.md](../prd.md#L145) vs [src/app/main.py](../src/app/main.py#L238-L253).
- **Problema:** O PRD (seções 5.5 e 5.6) especifica: *"A tela mostra o sinal, os três números e o que eles significam para a vertical escolhida (por exemplo, o dólar pesa mais em academias e clínicas, que dependem de equipamento importado)"*. Hoje, a frase do bloco `.momento` é genérica e estática (`"Um dos três indicadores pesa contra. Vale rever o custo do investimento."`), igual para todos os ramos.
- **Impacto no objetivo:** Conectar o macro ao ramo escolhido aumenta muito a percepção de inteligência consultiva para o diretor de expansão (sem precisar recalcular indicador — apenas exibindo a leitura contextual ou observação da vertical).

### 2.4. Semântica visual dos badges (`delta`) no Momento Econômico gera ambiguidade (Severidade: Média)
- **Onde:** [src/app/main.py](../src/app/main.py#L248-L250) e visível em `docs/img/app-recomendacao.png`.
- **Problema:**
  - No KPI **Dólar**, o badge mostra `▲ +6,1% em 12 meses` em **cinza neutro** (`.delta.neutro`), porque a regra de corte do sinal é `> 10%`. Para um executivo batendo o olho em 30 segundos, ver `▲ +6,1%` sem saber de imediato que o gatilho de risco é `+10%` pode parecer incoerente ao lado da Selic (`▼ -1,25 p.p.` em verde) e da Inflação (`acima de 4,5%` em vermelho, sem mostrar se acelerou ou desacelerou).
  - Além disso, a Pergunta 7 do PRD pergunta *"A inflação (IPCA) está acelerando ou desacelerando?"*, mas o badge do IPCA diz apenas `"acima de 4,5%"` ou `"até 4,5%"`, sem indicar a direção recente nem explicar no card quais são os 3 gatilhos da regra.
- **Sugestão:**
  - Deixar explícito no subtítulo ou legenda curta os gatilhos avaliados (ex.: *Selic em alta em 12m · IPCA > 4,5% · Dólar > +10% em 12m*), tornando os três badges autoexplicativos instantaneamente.

### 2.5. Promessa fixa de "cinco cidades" quebra em recortes estaduais pequenos (Severidade: Média)
- **Onde:** [src/app/main.py](../src/app/main.py#L228) e [L310-L333](../src/app/main.py#L310-L333).
- **Problema:** O cabeçalho promete *"veja as cinco cidades mais indicadas"*, mas em recortes como `Rede de academias` + `Estado: AC` (porte mínimo de 100 mil hab.), existe apenas **1 cidade elegível** (Rio Branco). A tela renderiza apenas 1 cartão sem explicar que só 1 município atingiu os critérios no estado, o que pode parecer erro de carregamento.
- **Observação correlata:** No subtítulo do cartão aparece `Nordeste · 1ª no Brasil · 1ª no estado`, enquanto o número grande no quadrado azul à esquerda (`1`, `2`, `3`...) é a posição **dentro do filtro atual**. Quando o usuário filtra uma **Região** (ex.: Sul), o quadrado mostra `1`, e o texto diz `Xª no Brasil · 1ª no estado`, faltando dizer que é `1ª na região` ou deixando dúvida se o ranking foi recalculado ou apenas filtrado (regra importante da seção 5.4 do PRD).
- **Sugestão:**
  - Quando `0 < len(do_ramo) < 5`, ajustar o texto informativo (`.nota-rodape`) para deixar claro: *"Apenas X cidade(s) neste recorte atinge(m) o porte mínimo de Y habitantes"*, e explicitar brevemente que a nota é nacional (0 a 100) para permitir comparação justa entre estados.

---

## 3. Pontos Visuais, Formatação e Consistência de UI

### 3.1. Mistura de formatação numérica e idioma (Inglês vs Português) em tabelas e gráficos (Severidade: Alta)
- **Onde:**
  - `st.dataframe` em [src/app/main.py](../src/app/main.py#L386-L392) (`format="localized"`, `format="%.2f"`, `format="%.1f"`).
  - Gráficos Plotly em [src/app/main.py](../src/app/main.py#L296-L307) e visível em [docs/img/app-cenario.png](img/app-cenario.png).
- **Problema:**
  - Nos cartões HTML da Aba 1, os números estão impecáveis em português (`273.952 habitantes`, `R$ 1.847`, `75,9 /100`).
  - Porém, nos gráficos do Plotly (`app-cenario.png`), o eixo X renderiza datas em **inglês** (`Jan 2022`, `Jul 2022`, `Jan 2023`...), quebrando a unidade linguística do produto.
  - No `st.dataframe` da Aba 3, `format="%.2f"` e `format="%.1f"` usam **ponto decimal** (`1.25` em vez de `1,25`), e `format="localized"` depende do *locale* do navegador do visitante (em navegadores `en-US`, exibe `273,952` com vírgula nos milhares).
- **Sugestão:**
  - Nos eixos de data do Plotly, usar formato numérico/português (`tickformat="%m/%Y"` ou meses abreviados em PT-BR) para manter 100% da interface em português, assim como já foi feito no `hovertemplate="%{x|%m/%Y}"`.
  - Padronizar separadores numéricos na tabela ou validar a exibição em PT-BR.

### 3.2. Contraste visual dos containers nas abas secundárias vs fundo `#f4f6f9` (Severidade: Média)
- **Onde:** Abas `"Como a nota é calculada"`, `"Consulta por cidade"` e `"Cenário econômico"` ([src/app/main.py](../src/app/main.py#L296-L307), [L399-L405](../src/app/main.py#L399-L405)).
- **Problema:**
  - O fundo geral do aplicativo é cinza-azulado claro (`.stApp { background: #f4f6f9; }`).
  - Na Aba 1 (`Recomendação`), os cartões têm fundo `#ffffff`, borda `#e3e7ee`, cantos arredondados (`16px`) e sombra suave — criando um acabamento premium.
  - Já nas Abas 3 e 4, os gráficos Plotly têm `paper_bgcolor="#ffffff"` retangular seco, **sem `border-radius`, sem borda e sem padding interno generoso**, colando direto no fundo `#f4f6f9` (ou ficando com aspecto de "retângulo branco solto"). Além disso, na Aba 4 há três gráficos empilhados verticalmente (`280px` cada + legendas), exigindo bastante rolagem vertical em desktop para comparar Selic, IPCA e Dólar no mesmo período.
- **Sugestão:**
  - Envolver cada gráfico (ou grupo de gráficos) em `st.container(border=True)` estilizado com fundo branco e `border-radius: 14px` (igual aos cartões da Aba 1), e usar `paper_bgcolor="rgba(0,0,0,0)"` no Plotly.
  - Em desktop (`layout="wide"`, até `1680px`), considerar dispor os 3 gráficos do Cenário Econômico em grade ou 2+1 / 3 colunas (ou manter empilhados em container único coeso com eixo temporal alinhado) para permitir comparar juros, inflação e câmbio sem rolar a tela inteira.

### 3.3. Espaço vazio assimétrico na barra de filtros quando "Onde procurar = Brasil" (Severidade: Baixa)
- **Onde:** [src/app/main.py](../src/app/main.py#L311-L321) e visível em [docs/img/app-recomendacao.png](img/app-recomendacao.png).
- **Problema:** A linha usa sempre `st.columns([2, 1, 2])`. Quando `"Brasil"` está selecionado (estado inicial padrão para 100% dos usuários), a 3ª coluna (40% da largura total, até ~650px em monitores grandes) fica completamente vazia, deixando os dois seletores espremidos à esquerda enquanto os cartões abaixo ocupam 100% da largura.
- **Sugestão:**
  - Quando `tipo == "Brasil"`, usar colunas proporcionais ou preencher a 3ª coluna com um resumo compacto do escopo ativo (ex.: porte mínimo da vertical + total de cidades elegíveis), alinhando visualmente a barra de controle à largura dos cartões.

### 3.4. Microcopy e clareza metodológica nos cartões (Severidade: Baixa/Média)
1. **Observações da vertical ocultas em 4 dos 6 ramos:**
   - Em `silver.dim_vertical` ([sql/05_verticais.sql](../sql/05_verticais.sql#L8-L25)), `farmacia`, `academia` e `alimentacao` possuem observações úteis de negócio (ex.: *"A contagem não distingue loja de rede de loja independente"*, *"A classe junta estúdios pequenos e redes grandes"*), mas `main.py` (`L326`) só exibe `vertical["observacao"]` quando `concorrencia_precisao == "aproximada"` (odontologia e pet shop). Exibir essa nota sutilmente na linha `.nota-rodape` para todos os ramos que tiverem `observacao` enriquece a transparência sem alarmar.
2. **Precisão de "Ritmo de abertura" vs saldo líquido:**
   - Na frase do critério (`L194-L195`): *"Eram X estabelecimentos em 2022 e são Y em 2024. Abriu menos que Z% das cidades avaliadas."* Como o CEMPRE mede o estoque ativo em cada ano (variação líquida = aberturas menos fechamentos), quando uma cidade reduz o número de unidades (`Y < X`), a frase *"Abriu menos que..."* soa estranha. Ajustar para *"Saldo de +N / -N estabelecimentos no período (variação menor que Z% das cidades avaliadas)"* evita interpretação equivocada.
3. **Diferença visual de 0,1 ponto na soma manual das notas:**
   - As barras dos 7 critérios exibem a nota arredondada sem casas decimais (`67`, `84`, `92`...), enquanto a `nota_final` (`75,9`) foi calculada no SQL com os percentis exatos antes do arredondamento. Na aba `"Como a nota é calculada"`, vale acrescentar uma frase curta em `st.caption` explicando que a nota final usa os percentis exatos antes do arredondamento visual das barras.
4. **Inconsistência na captura `docs/img/app-cenario.png` do README:**
   - A imagem `app-cenario.png` no repositório é de uma versão visual anterior do app (sem o cabeçalho azul-marinho `.topo`, com botões `Deploy` do Streamlit visíveis no canto superior direito e badges antigos no card de momento), contrastando com `app-recomendacao.png`, que já mostra o design novo. Vale atualizar esse print para manter consistência estética no README.

### 3.5. Resiliência visual e Responsividade Mobile (Severidade: Baixa)
- **Abas no celular (`<= 640px`):** As quatro abas (`"Recomendação"`, `"Como a nota é calculada"`, `"Consulta por cidade"`, `"Cenário econômico"`) somam ~72 caracteres. Em telas de `360px–390px`, o conjunto ultrapassa a largura da tela e exige arraste horizontal sem indicador visual claro. Encurtar rótulos secundários (ex.: `"Cálculo da nota"`, `"Consultar cidades"`, `"Cenário macro"`) melhora o encaixe em mobile e tablet sem perder clareza.
- **Proteção contra ranking vazio no carregamento (`L431`):** `pd.Timestamp(ranking["atualizado_em"].max()).tz_convert(...)` quebrará com `AttributeError` (`NaT` não aceita `tz_convert` da mesma forma ou falha na formatação) caso `gold.ranking_expansao` esteja vazia durante uma manutenção. Tratar `NaT` garante mensagem amigável.

---

## 4. Priorização Recomendada de Ajustes de UI/UX

| Prioridade | Ajuste | Esforço | Ganho para o usuário / avaliação |
| :--- | :--- | :---: | :--- |
| **P0 (Essencial)** | Na aba **Consulta por cidade**, adicionar busca por município, opção *"Todas as cidades"*, filtro por Região e coluna de **PIB total** (além do PIB per capita). | Baixo | Atende 100% da Etapa 7 do desafio e destrava consulta real de qualquer cidade pelo diretor. |
| **P1 (Alto)** | Permitir trocar/comparar o **Ramo de negócio** sem precisar voltar para a Aba 1 ao consultar *"Como a nota é calculada"*. | Baixo | Elimina atrito de navegação entre abas e facilita auditoria dos pesos. |
| **P1 (Alto)** | Padronizar **idioma e números** nos gráficos Plotly (datas em PT-BR `%m/%Y`) e colunas do `st.dataframe`, e colocar gráficos em cards brancos arredondados. | Baixo | Coesão visual entre a Aba 1 (muito polida) e as Abas 2, 3 e 4. |
| **P2 (Médio)** | Explicitar os **3 gatilhos da regra** no card de Momento Econômico + leitura contextual para o ramo selecionado (ex.: câmbio em equipamentos importados). | Baixo | Cumpre integralmente as seções 5.5 e 5.6 do PRD e reforça leitura em 30 segundos. |
| **P2 (Médio)** | Ajustar mensagens para recortes com **menos de 5 cidades elegíveis**, exibir observações sutis de CNAE das verticais e refinar texto de variação líquida do CEMPRE. | Baixo | Evita sensação de bug em estados menores e aumenta rigor conceitual. |
| **P3 (Polimento)** | Encurtar títulos das abas para mobile, ajustar 3ª coluna vazia no filtro `"Brasil"` e atualizar o screenshot `docs/img/app-cenario.png` (desatualizado em relação ao tema novo). | Muito baixo | Acabamento final de portfólio no app e no README. |
