# PRD: Radar de Expansão

> Status: escopo redefinido em 13/12/2026. O Radar deixa de atender uma única vertical e passa a atender as seis sugeridas no desafio, com a vertical escolhida na tela.
> Os critérios, os pesos, os portes mínimos e a regra de momento foram validados em 13/12/2026 por quem conduz o projeto.
> Este documento diz **o que** o cliente precisa. O **como** fica no [spec.md](spec.md). Os números que sustentam as escolhas estão em [docs/exploracao-apis.md](docs/exploracao-apis.md).

## 1. Contexto

A Bússola Pública lançou o Radar de Expansão: um sistema que cruza dados oficiais do IBGE e do Banco Central para indicar onde uma rede deve abrir as próximas unidades. Hoje essa decisão costuma ser tomada por intuição, e errar a cidade custa caro: a loja ruim consome o lucro das boas e o contrato de aluguel costuma ser longo.

O projeto é individual. A proposta inicial de fazer em dupla foi encerrada em 13/12/2026, com cada pessoa seguindo com a própria versão.

## 2. Cliente e verticais

O cliente é a própria Bússola Pública, que vende o Radar a redes de varejo e serviços. Quem usa a tela é o diretor ou a diretora de expansão de uma dessas redes, que precisa entender em 30 segundos quais cidades priorizar e por quê.

Em vez de escolher uma vertical, o Radar atende as seis do desafio. A pessoa escolhe a vertical na tela e recebe a recomendação calibrada para ela. A base de dados é a mesma para todas. O que muda por vertical são os pesos dos critérios, o porte mínimo de cidade e a atividade usada para medir a concorrência.

| Vertical | O que pesa mais | Por quê | Concorrência (CEMPRE) |
| --- | --- | --- | --- |
| Rede de farmácias | População e concorrência | Produto de necessidade básica, margem apertada, depende de volume. A renda quase não pesa | Exata: classe 47.71-7 |
| Rede de academias | Renda | Serviço discricionário, mensalidade é o primeiro gasto cortado | Exata: classe 93.13-1 |
| Franquia de alimentação | População e renda | Depende de fluxo de gente e de renda disponível para comer fora | Exata: classe 56.11-2 |
| Escolas de idiomas | Renda | Gasto de famílias com renda acima da média | Exata: classe 85.93-7 |
| Rede de clínicas odontológicas | Renda e população | Tratamento particular depende de renda. Mercado local precisa sustentar a clínica | Aproximada: classe 86.30-5, que junta médicos e dentistas |
| Rede de pet shops | Renda e crescimento recente | Gasto discricionário, ligado a famílias novas na cidade | Aproximada: classe 75.00-1 (veterinárias). O CEMPRE não separa pet shop |

A lógica de calibrar por vertical vem do podcast do Datacast: o dado é neutro, e a estratégia do cliente é que dá a direção. A mesma cidade pode ser ótima para uma farmácia popular e ruim para uma academia.

## 3. Problema

A rede decide onde abrir por impressão ("aquela cidade parece estar crescendo", "o concorrente abriu"). Os dados para decidir existem, são públicos e têm API, mas chegam em formatos difíceis: JSON aninhado, limite de volume por chamada, valores ausentes como texto e periodicidades diferentes (população e PIB anuais, juros e câmbio diários). Falta quem capture, organize e entregue uma resposta que o diretor entenda.

Há dois erros que o Radar precisa evitar, ambos citados no podcast:

- Escolher a cidade só porque a população cresce, sem olhar se há renda para sustentar a unidade.
- Confundir cidade que produz muito com cidade onde o morador ganha bem. Cidades de mineração, refino e royalties têm PIB alto e renda comum.
- Escolher a cidade certa na hora errada, com juros, inflação ou dólar inviabilizando o investimento.

## 4. Perguntas de negócio

A base do projeto são as perguntas guia do desafio. Cada uma é respondida por uma tabela da gold.

### Sobre os municípios

| Nº | Pergunta | Tabela da gold |
| --- | --- | --- |
| 1 | Quais são os 10 municípios mais populosos do estado escolhido? | `indicadores_municipio` |
| 2 | Quais municípios mais cresceram em população, na janela longa (Censo 2010 a 2022) e na recente (Censo 2022 em diante)? | `indicadores_municipio` |
| 3 | Quais municípios têm o maior PIB per capita? | `indicadores_municipio` |
| 4 | Quais cidades médias (100 a 500 mil habitantes) têm PIB per capita acima da média do estado? | `indicadores_municipio` |
| 5 | Qual região concentra mais municípios com PIB per capita alto? | `indicadores_municipio` |

### Sobre o cenário econômico

| Nº | Pergunta | Tabela da gold |
| --- | --- | --- |
| 6 | A Selic subiu ou caiu nos últimos 12 meses? Está mais caro financiar uma nova unidade? | `contexto_macro` |
| 7 | A inflação (IPCA) está acelerando ou desacelerando? | `contexto_macro` |
| 8 | O dólar subiu? Isso encarece equipamentos e produtos importados? | `contexto_macro` |

### Juntando as duas coisas

| Nº | Pergunta | Tabela da gold |
| --- | --- | --- |
| 9 | Para a vertical escolhida, e dentro do recorte escolhido (Brasil, região ou estado), quais são os 5 melhores municípios para abrir uma unidade, e por que cada um foi recomendado? | `ranking_expansao` e `criterios_vertical` |
| 10 | O momento econômico favorece expandir agora ou esperar? | `contexto_macro` |

A pergunta 9 é a principal. As perguntas 1 a 5 são a base de consulta que dá contexto à recomendação.

## 5. A recomendação

### 5.1 O que a pessoa escolhe na tela

- A vertical (obrigatória).
- O recorte geográfico: Brasil, uma região ou um estado (opcional).

Com isso o Radar devolve **até 5 cidades** (num recorte pequeno pode haver menos de cinco com o porte mínimo: academias no Acre têm uma só), cada uma com a nota final, a nota de cada critério e uma justificativa em linguagem simples (por exemplo: "população maior que a de 82% das cidades avaliadas" ou "9 academias por 100 mil habitantes, contra 33 na mediana").

### 5.2 Critérios

São sete critérios, em três grupos: o tamanho do mercado, o histórico da cidade e a saturação do ramo.

| Grupo | Critério | Fonte | Indicador | Sentido |
| --- | --- | --- | --- | --- |
| Mercado | População | IBGE 6579 / 9324 | Estimativa mais recente | Maior é melhor |
| Mercado | Renda | IBGE Censo 2022, 10295 / 13431 | Rendimento domiciliar por pessoa, em R$ por mês | Maior é melhor |
| Histórico | Crescimento estrutural | IBGE 4709 / 10605 | Taxa anual da população, Censo 2010 a 2022 (contagem) | Maior é melhor |
| Histórico | Crescimento recente | IBGE 4714 e 6579 | Taxa anual da população, Censo 2022 à estimativa mais recente | Maior é melhor |
| Histórico | Estabilidade econômica | IBGE 5938 / 37 | Oscilação do PIB: desvio padrão das 10 últimas variações anuais | Menor é melhor |
| Saturação | Concorrência | IBGE CEMPRE 9528 / 706 | Unidades locais da atividade da vertical por 100 mil habitantes | Menor é melhor |
| Saturação | Ritmo de abertura | IBGE CEMPRE 9528 / 706 | Variação líquida das unidades entre o primeiro e o último ano do CEMPRE (2022 a 2024), por 100 mil habitantes | Menor é melhor |

Por que a renda vem do Censo, e não do PIB per capita: o PIB mede o que a cidade produz, e não o que o morador ganha. Parauapebas (PA) tem PIB per capita de R$ 93 mil, maior que o de Florianópolis (R$ 56 mil), mas a renda mensal por pessoa é de R$ 1.322 contra R$ 3.636. O PIB per capita continua na base de consulta (perguntas 3 a 5), fora da nota.

A evolução da renda também fica fora da nota e aparece só como referência: a tela mostra a renda de 2010, a de 2022 e a inflação do período (106,1%), para a pessoa ver se a renda da cidade ganhou ou perdeu poder de compra. Ela não é critério porque cidades de renda baixa crescem mais em porcentagem, e a nota passaria a premiá-las.

Por que a estabilidade econômica: a mediana da oscilação nas cidades com mais de 50 mil habitantes é 7,6. Maricá (RJ) tem 64,1 e Parauapebas 37,3. Uma economia que depende de um setor só é um risco para quem assina um contrato de aluguel de 10 anos.

### 5.3 Pesos por vertical

Em porcentagem. Cada linha soma 100. Validados em 13/12/2026.

| Vertical | População | Renda | Cresc. estrutural | Cresc. recente | Estabilidade | Concorrência | Ritmo de abertura | Porte mínimo |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Farmácias | 30 | 5 | 15 | 15 | 10 | 20 | 5 | 50 mil hab. |
| Academias | 15 | 25 | 10 | 15 | 10 | 20 | 5 | 100 mil hab. |
| Alimentação | 25 | 20 | 10 | 15 | 10 | 15 | 5 | 50 mil hab. |
| Idiomas | 15 | 30 | 10 | 10 | 10 | 20 | 5 | 100 mil hab. |
| Clínicas odontológicas | 20 | 25 | 10 | 15 | 10 | 15 | 5 | 50 mil hab. |
| Pet shops | 20 | 25 | 10 | 20 | 10 | 10 | 5 | 50 mil hab. |

Justificativas:

- **Renda varia com o ramo:** pesa 5 em farmácias, que vendem necessidade básica, e de 20 a 30 nos ramos de gasto opcional.
- **Estabilidade econômica:** pesa 10 em todos os ramos, porque o risco de um contrato longo numa economia instável é o mesmo para qualquer rede.
- **Ritmo de abertura:** pesa só 5 porque tem leitura dupla. Muita abertura pode ser corrida de concorrentes ou mercado aquecido.
- **Alimentação:** volume e renda pesam juntos. A concorrência pesa menos porque há restaurante em quase toda cidade e a classe é ampla.
- **Idiomas:** a renda é o critério central. O dado de concorrência é exato e separa bem as cidades (em MG, só 242 de 853 municípios têm escola).
- **Clínicas odontológicas e pet shops:** a concorrência pesa menos porque o dado é aproximado. Dar peso alto a uma medida imprecisa enfraqueceria a recomendação.

### 5.4 Regras

- **Elegibilidade:** só entram cidades com população igual ou acima do porte mínimo da vertical. Abaixo disso o mercado local dificilmente sustenta a unidade.
- **Nota de cada critério:** posição percentual da cidade entre as elegíveis da vertical, de 0 a 100.
- **Nota final:** soma das notas dos critérios multiplicadas pelos pesos, de 0 a 100.
- **Escalas invertidas:** na estabilidade econômica, na concorrência e no ritmo de abertura, o valor menor recebe a nota maior.
- **Ritmo de abertura pela população:** a variação é medida em unidades por 100 mil habitantes, e não em porcentagem, porque muitas cidades não tinham nenhuma unidade no primeiro ano.
- **Ritmo de abertura é um saldo:** o IBGE publica o número de unidades em cada ano, e não as aberturas e os fechamentos. Dez aberturas e oito fechamentos aparecem como duas unidades a mais.
- **Ano de referência:** cada indicador usa o ano mais recente em que todas as UFs têm dado. Se o IBGE publicar um ano novo aos poucos, o ranking continua no ano anterior até o novo ficar completo.
- **Dado ausente:** a cidade sem valor em um critério fica fora do ranking daquela vertical e aparece listada como "sem dado suficiente". Nenhum valor é inventado.
- **Recorte por região ou estado:** as notas são calculadas uma vez, sobre o Brasil. O recorte só filtra a lista, então a nota de uma cidade é a mesma em qualquer recorte.

### 5.5 Momento econômico

O contexto macro não entra na nota das cidades. Ele aparece como um sinal separado, que responde à pergunta 10. O podcast chama isso de "fator quando": a melhor cidade não compensa um momento ruim.

O sinal olha três coisas nos últimos 12 meses: se a Selic subiu, se o IPCA acumulado está acima de 4,5% e se o dólar subiu mais de 10%. Nenhuma: momento favorável. Uma: atenção. Duas ou três: cautela. A tela mostra o sinal, os três números, os gatilhos da regra e o que eles significam para a vertical escolhida (por exemplo, o dólar pesa mais em academias e clínicas, que dependem de equipamento importado). Essa leitura é um texto por vertical, guardado em tabela, e não entra em cálculo nenhum.

### 5.6 A tela

O Radar é um aplicativo de negócios, e não um painel técnico. Quem abre é uma pessoa de expansão, que não precisa conhecer as tabelas nem os termos de dados.

- **Entrada:** a pessoa escolhe o ramo de negócio e, se quiser, a região ou o estado.
- **Resposta principal:** até 5 cidades recomendadas, cada uma com a nota e os motivos em frases curtas.
- **Observações:** quando uma cidade recomendada foge do padrão em algum ponto (renda baixa num ramo que depende de renda, economia instável, concorrentes abrindo rápido, renda que perdeu poder de compra), a tela avisa no cartão da cidade. A cidade continua na lista: quem decide é a pessoa.
- **Leituras prontas:** além dos números, a tela diz o que eles significam para aquele ramo. Por exemplo: "poucas academias para o tamanho da cidade" ou "o dólar subiu 12% em 12 meses, o que encarece equipamento importado".
- **Momento:** o sinal de favorável, atenção ou cautela aparece junto da recomendação.
- **Confiança no dado:** a tela mostra a data da última atualização, o ano de cada indicador e os avisos de medida aproximada. A atualização é automática e semanal.
- **Consulta:** quem quiser se aprofundar encontra os indicadores de cada município, a evolução da renda entre 2010 e 2022 comparada com a inflação e a evolução de Selic, câmbio e IPCA desde 2000.

## 6. Escopo

### **Dentro do escopo**

- Ingestão das APIs do IBGE e do Banco Central em camadas bronze, silver e gold.
- Base de consulta que responde às perguntas 1 a 8.
- Recomendação de até 5 cidades para qualquer uma das seis verticais, com justificativa por critério.
- Sinal de momento econômico.
- Atualização automática pelo n8n.
- Dashboard público no Streamlit Cloud.

### **Fora do escopo**

- Pesos ajustáveis pela pessoa na tela. Os pesos são fixos por vertical e ficam visíveis.
- Vertical proposta livremente, fora das seis.
- Concorrência além da contagem de unidades por atividade: porte da loja, rede ou independente, alvarás.
- Escolha de bairro ou de ponto comercial dentro da cidade.
- Aluguel, logística e outras fontes que não sejam IBGE e Banco Central.
- Previsões com modelos de machine learning.

## 7. Critérios de sucesso

- [ ] O pipeline roda do início ao fim, com as duas APIs, sem intervenção manual.
- [ ] Todo número da gold pode ser rastreado até a resposta original na bronze.
- [ ] Para cada uma das seis verticais, a tela devolve até 5 cidades com nota e justificativa por critério.
- [ ] Os critérios, os pesos e os limites de cada dado estão explicados na tela.
- [ ] As perguntas 1 a 8 podem ser respondidas na tela, com filtro por estado e região.
- [ ] O n8n atualiza os dados sozinho, com ao menos uma execução bem-sucedida registrada.
- [ ] Um diretor de expansão entende a recomendação em até 30 segundos.

## 8. Premissas e riscos

| Item | Descrição | Mitigação |
| --- | --- | --- |
| Defasagem do PIB | O PIB municipal mais recente é de 2023 | Usar o último ano disponível e dizer o ano na tela |
| Anos da população | Não há estimativa para 2007, 2010, 2022 e 2023 | Consultar `/periodos` antes de ingerir |
| Limite do IBGE | A API aceita até 100.000 valores por chamada | Uma chamada por UF, com todos os anos juntos |
| Valores ausentes | `"-"`, `"..."` e `"X"` no lugar de número | Converter na silver, pela regra de cada tabela |
| Quebra de série da população | Estimativas até 2021 e de 2024 em diante têm bases diferentes, e 2022 é Censo | Nunca calcular crescimento atravessando a quebra |
| Crescimento recente é estimado | Os anos depois do Censo 2022 são projeção do IBGE | Mostrar também o crescimento estrutural e dizer na tela qual é qual |
| PIB per capita não é renda | Cidades industriais e de royalties têm PIB per capita muito acima da renda do morador | A nota usa o rendimento domiciliar do Censo. O PIB per capita fica só na base de consulta |
| Renda é de 2022 | O rendimento por município só sai no Censo, a cada dez anos. O histórico tem só dois pontos, 2010 e 2022 | Dizer o ano na tela e mostrar a evolução ao lado da inflação do período |
| Oscilação usa PIB nominal | A variação anual inclui a inflação do ano | A inflação é a mesma para todas as cidades, então a comparação entre elas vale |
| Ritmo de abertura tem leitura dupla | Muita abertura pode ser corrida de concorrentes ou mercado aquecido. E o dado é um saldo, que não mostra aberturas e fechamentos | Peso baixo (5) e as duas leituras ditas na tela |
| Atualização parcial | Um ano novo chega para parte das UFs, ou a API devolve uma resposta vazia | A gold só troca de ano com as 27 UFs completas, e a bronze recusa resposta vazia ou fora do formato |
| Concorrência aproximada em duas verticais | O CEMPRE só chega à classe do CNAE. Clínica odontológica vem junto com consultório médico, e pet shop não tem classe própria | Usar a classe mais próxima, dar peso menor ao critério e marcar a medida como aproximada na tela |
| Concorrência não mede porte | A contagem não distingue loja pequena de rede grande | Tratar como indicador de saturação, e não de participação de mercado |
| Pesos são julgamento | Não há dado de resultado de lojas para calibrar os pesos | Deixar pesos e justificativas visíveis e fáceis de alterar (ficam em tabela, e não no código) |
| Seis rankings em vez de um | Mais verticais significam mais casos a validar | A base é única e só os pesos mudam. Validar o topo de cada vertical antes de publicar |
