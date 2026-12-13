# Farmácia ou academia: comparativo para decidir

> Registro histórico, de 18/11/2026. A decisão mudou em 13/12/2026: o projeto passou a ser individual e o Radar atende as seis verticais do desafio, com a vertical escolhida na tela ([prd.md](../prd.md)). Os pesos de farmácia e academia propostos aqui foram mantidos no PRD. As seções "Pontos para decidir com a dupla" e "Minha leitura" não valem mais.

Rascunho para a conversa com a dupla. Reúne o que a exploração das APIs mostrou sobre cada vertical, com prós, contras e uma proposta de critérios. Os pesos são sugestões para vocês ajustarem, e os filtros usados nos testes são ilustrativos. Os números vêm de [exploracao-apis.md](exploracao-apis.md).

## Resumo

| | Farmácia popular | Academia premium |
| --- | --- | --- |
| Candidatas no teste | 201 cidades de 50 a 300 mil habitantes | 73 cidades de 100 a 500 mil habitantes |
| Onde ficam | Nordeste (121), Norte (38), Sudeste (25) | Sudeste (43), Sul (16) |
| Unidades no país em 2024 | 138.489 | 69.138 |
| Habitantes por unidade | 1.547 | 3.098 |
| Unidades por 100 mil habitantes (cidades de 50 a 300 mil e de 100 a 500 mil) | mediana de 60 | mediana de 32,6 |
| Crescimento das unidades | +1,8% ao ano (2006 a 2021), +2,6% no total de 2022 a 2024 | +12,1% ao ano (2006 a 2021), +22,2% no total de 2022 a 2024 |
| Principal limite do dado | Não distingue loja de rede de independente | Não separa academia premium das demais |
| Dependência do PIB per capita | Baixa | Alta |

A classe de farmácias é a 47.71-7 do CNAE e a de academias é a 93.13-1. Em ambas, o crescimento só vale dentro de cada série do IBGE, porque as tabelas de antes e depois de 2022 não se emendam.

## O que o podcast do Datacast sugere

- Cada vertical pede um ranking calibrado de forma diferente. O dado é neutro, e a estratégia do cliente é que dá a direção.
- A academia premium precisa de profundidade econômica: mensalidade alta, serviço discricionário, primeiro gasto que o cliente corta. O podcast diz que ela sobrevive em cidade menor desde que o PIB per capita seja alto.
- A farmácia popular depende de volume e circulação: produto de necessidade básica, margem apertada, muito cupom fiscal por dia. Cidade com PIB per capita menor e muita gente é boa para ela.
- A inflação pesa mais na academia (o cliente corta) do que na farmácia (que repassa o custo). O dólar pesa nas duas, em equipamentos, maquinário e princípios ativos.
- O ranking precisa ser explicável a um diretor que confia na intuição.

## Farmácia popular

### O que os dados mostram

- O filtro de teste (50 a 300 mil habitantes, crescimento acima da mediana nacional de 0,72% ao ano e PIB per capita abaixo da mediana de R$ 29,5 mil) deixou 201 cidades.
- No topo por crescimento aparecem cidades de região metropolitana: Camboriú-SC, Goianira-GO, São Cristóvão-SE, Iranduba-AM e Extremoz-RN.
- A concorrência é densa. Nas cidades de 50 a 300 mil habitantes, o primeiro quartil tem 49,7 farmácias por 100 mil habitantes e o terceiro 72,9.
- As menos atendidas nessa faixa são Tabatinga-AM (21,5 por 100 mil), São Gabriel da Cachoeira-AM (25,7), Moreno-PE (26,0), Ibirité-MG (26,1) e Tremembé-SP (26,1). As mais saturadas são Santa Inês-MA (131,3), Floriano-PI (125,4) e Picos-PI (119,4).
- Por região, as farmácias por 100 mil habitantes são 80,7 no Centro-Oeste, 71,8 no Sul, 68,4 no Nordeste, 61,9 no Norte e 57,2 no Sudeste.

### Prós

- O produto é de necessidade básica, o que reduz o risco de a demanda sumir num ciclo ruim.
- O ranking usa bem o crescimento da população, que é o indicador mais firme entre os que testamos.
- O PIB per capita, que é o dado mais distorcido, pesa pouco no critério. Cidades de royalties e indústria não contaminam o topo da lista.
- A lista de candidatas é grande (201), então o ranking tem de onde escolher e dá para filtrar por estado.
- O dado de concorrência é completo: só 8 municípios vêm sem unidade, e eles são pequenos.
- É um cliente fácil de explicar ao diretor de expansão.

### Contras

- O mercado já é saturado: uma farmácia para cada 1.547 habitantes. O dado de concorrência vai separar cidades dentro de uma faixa estreita.
- O crescimento do setor é lento (+1,3% ao ano de 2022 a 2024), então a decisão depende mais de onde a população cresce do que de uma tendência do setor.
- A contagem do CEMPRE não diferencia loja pequena de rede grande. Uma cidade com muitas lojas independentes e uma com poucas de rede aparecem iguais.
- O ranking tende a favorecer cidades pequenas e médias do Nordeste e do Norte, onde o crescimento recente vem de estimativa do IBGE e não de contagem.
- A classe 47.71-7 inclui produtos veterinários.

### Critérios e pesos propostos

| Critério | Peso | Por quê |
| --- | --- | --- |
| População | 30% | Volume de clientes, o fator principal para necessidade básica |
| Crescimento (estrutural 15%, recente 15%) | 30% | Demanda nova sem lealdade a marca. As duas janelas se confirmam (correlação de 0,80) |
| Concorrência: farmácias por 100 mil habitantes (menos é melhor) | 25% | Saturação do mercado |
| PIB per capita, em percentil e sem priorizar o topo | 15% | Evitar cidades sem poder de compra, sem premiar cidades de royalties |

O contexto macro entra como sinal de momento, fora do ranking de cidades.

### Perguntas de negócio

1. Quais 10 municípios de uma região têm maior potencial para uma nova farmácia?
2. Quais cidades de 50 a 300 mil habitantes crescem acima da média e têm poucas farmácias por habitante?
3. O momento de juros e câmbio favorece abrir agora, ou vale esperar?

## Academia premium

### **O que os dados mostram**

- O filtro de teste (100 a 500 mil habitantes e PIB per capita no quarto superior da faixa, a partir de R$ 66,9 mil) deixou 73 cidades, 43 delas no Sudeste.
- O topo por PIB per capita é Maricá-RJ, Paulínia-SP, Cubatão-SP, Barueri-SP e Araucária-PR. Pelo meu conhecimento geral, e não pelos dados, vários desses municípios têm economia ligada a petróleo, refino ou porto. O PIB deles não chega ao bolso do morador.
- O número de unidades cresceu de 6.167 em 2006 para 34.226 em 2021, e de 56.589 para 69.138 de 2022 a 2024. A população cresce menos de 1% ao ano.
- A concorrência por habitante é metade da das farmácias: 32,6 unidades por 100 mil habitantes nas cidades de 100 a 500 mil, com quartis de 24,2 e 41,4. O Sul tem 41,9, o Sudeste 35,5 e o Norte 18,7.
- Entre as cidades de 100 a 500 mil habitantes, as com menos academias por habitante são Cametá-PA (6,2), Breves-PA (9,4), Manacapuru-AM (10,6), São Lourenço da Mata-PE (11,0) e Parintins-AM (11,8). As que mais abriram unidades de 2022 a 2024 são Blumenau-SC (+48), Maringá-PR (+47), Jundiaí-SP (+40), Praia Grande-SP (+39) e Uberaba-MG (+37).

### **Prós**

- O setor está em expansão, e o crescimento de 2022 a 2024 volta a dois dígitos ao ano.
- A concorrência por habitante é baixa, então há mais espaço entre cidades para o ranking separar.
- O ranking usa critérios que se complementam: renda, população, crescimento e concorrência. Isso gera mais diferenciação que o da farmácia.
- A fala sobre "moda" ajuda a história do projeto: o cliente é mais fácil de visualizar e de apresentar.

### **Contras**

- A classe 93.13-1 junta estúdio pequeno e rede grande. Os dados não isolam a academia premium, que é o cliente descrito no podcast.
- A renda do morador é a variável mais importante, e só temos o PIB per capita como substituto, com a distorção das cidades industriais. Exige tratamento do valor extremo (percentil ou teto) antes de pontuar.
- A vertical é a mais sensível ao macro. Pelo podcast, a academia é o primeiro gasto cortado com a inflação, e os equipamentos dependem do dólar.
- O crescimento das unidades tem uma quebra de série em 2021 e 2022 (+65%). A tendência recente tem só três pontos.
- A lista de candidatas é menor e concentrada no Sudeste e no Sul, o que pode dar um ranking pouco surpreendente.

### **Critérios e pesos propostos**

| Critério | Peso | Por quê |
| --- | --- | --- |
| PIB per capita, em percentil e com teto | 30% | Poder de compra para mensalidade alta, com o valor extremo contido |
| População | 20% | Mercado suficiente para sustentar a unidade |
| Crescimento (estrutural 10%, recente 15%) | 25% | Demanda nova, com mais peso ao ritmo recente |
| Concorrência: academias por 100 mil habitantes (menos é melhor) | 25% | Espaço no mercado |

O contexto macro entra como sinal de momento, com leitura mais cautelosa que na farmácia.

### **Perguntas de negócio**

1. Quais 10 municípios de uma região têm maior potencial para uma nova academia?
2. Quais cidades de 100 a 500 mil habitantes têm PIB per capita alto, crescem e têm poucas academias por habitante?
3. Com Selic em 13,75% e dólar em alta, o momento favorece comprar equipamento e abrir agora?

## O que vale nas duas

- A janela dupla de crescimento (Censo 2010 a 2022 e Censo 2022 a 2026).
- A concorrência medida pelo CEMPRE, na mesma API do IBGE e dentro das regras do desafio.
- O macro como sinal de momento, separado do ranking.
- A ingestão por UF, com todos os anos juntos.

## Pontos para decidir com a dupla

- Qual vertical, e se o ranking final vai mostrar uma região ou o Brasil inteiro.
- Se aceitam um substituto imperfeito para "premium" (PIB per capita com tratamento), caso a escolha seja academia.
- Como combinar as duas janelas de crescimento: peso fixo, ou usar a estrutural como filtro e a recente para ordenar.
- Os pesos finais, que hoje são proposta minha.
- Se a concorrência entra como critério do ranking ou como filtro.

## Minha leitura

Eu escolheria farmácia, pelo motivo de negócio que você deu (é necessidade básica) e por um motivo técnico: os dados dão suporte direto ao cliente. Os três indicadores principais (população, crescimento e concorrência) são firmes, e o PIB per capita, que é o mais problemático, pesa pouco. Na academia, o critério central depende de um substituto para renda que o IBGE não oferece bem.

Eu mudaria de ideia se a dupla valorizar mais o crescimento do setor e a história de uma vertical em alta, e aceitar que "premium" fica como aproximação. Nesse caso a academia é viável, com o tratamento do PIB per capita descrito acima.
