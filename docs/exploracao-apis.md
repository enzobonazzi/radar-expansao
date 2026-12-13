# Exploração das APIs (Etapa 2)

Relatório de leitura das APIs do IBGE e do Banco Central, feito em 18/11/2026 para apoiar a escolha do cliente e as regras do ranking. Só leitura: nada foi gravado em banco.

Script usado: [exploracao/explorar_apis.py](../exploracao/explorar_apis.py). Os números abaixo vêm dele, exceto onde indicado.

## 1. Resumo

1. **Os dados cobrem o Brasil inteiro** e são utilizáveis: 5.571 municípios, 27 UFs, com pouquíssimos valores ausentes.
2. **Há três armadilhas que mudam o desenho do projeto:**
   - não existe estimativa de população para 2022 e 2023, e o PIB mais recente é 2023;
   - as estimativas de população anteriores a 2022 e as de 2024 em diante têm bases diferentes, então o crescimento não pode cruzar essa fronteira. A saída é medir em duas janelas, Censo 2010 a 2022 (12 anos, contagem real) e Censo 2022 a 2026 (4 anos, estimada), que se correlacionam em 0,80;
   - o PIB per capita sozinho premia cidades industriais e de royalties, não necessariamente cidades com consumidor rico.
3. **O IBGE limita cada chamada a 100.000 valores** (município × ano), e acima disso responde erro 500. O Brasil inteiro passa até 17 anos, e por região ou por UF passam todos os 22 (a chamada por região duplica 63 municípios, então prefiro UF). O BCB recusa chamadas sem data ou com mais de 10 anos (erro 406).
4. **O cenário macro hoje é de juros altos, mas em queda.** Selic em 13,75% (era 15% há 12 meses), IPCA em 12 meses em 4,63%.
5. **As duas verticais testadas têm candidatas de sobra**, mas em regiões diferentes: academia premium concentra-se no Sudeste e no Sul, farmácia popular no Nordeste.
6. **A concorrência pode ser medida com o CEMPRE**, do próprio IBGE (seção 9.1): unidades locais por município e por CNAE. Testado com farmácias, dá uma mediana de 60 por 100 mil habitantes nas cidades de 50 a 300 mil.

## 2. Cobertura e períodos disponíveis

| Indicador | Agregado | Anos disponíveis | Mais recente |
| --- | --- | --- | --- |
| População estimada | 6579 / 9324 | 2001 a 2006, 2008, 2009, 2011 a 2021, 2024 a 2026 | **2026** |
| População, Censo | 4714 / 93 | só 2022 | 2022 |
| Crescimento Censo 2010 a 2022 | 4709 / 10605 | só 2022 (taxa entre os dois censos) | 2022 |
| PIB dos municípios | 5938 / 37 | 2002 a 2023 | **2023** |
| IPCA mensal | 7060 / 63 | jan/2020 a out/2026 | out/2026 |
| IPCA histórico (alternativa) | 1737 | dez/1979 em diante | out/2026 |

Pontos de atenção:

- **Lacunas na série de população:** faltam 2007, 2010, 2022 e 2023. Em 2007 e 2010 houve contagem e censo, e em 2022 o Censo.
- **A defasagem do PIB é de 3 anos**, não 2: hoje o PIB mais recente é 2023 e a população mais recente é 2026.
- **O IPCA da tabela 7060 só começa em 2020.** Se o projeto quiser histórico mais longo, a tabela 1737 cobre desde 1979 (não testei os parâmetros dela).
- **Séries diárias do BCB** (Selic meta e câmbio) têm cerca de 3.600 e 2.500 pontos em 10 anos. O câmbio (série 10813) só tem dias úteis.

## 3. Qualidade dos dados

| Ano | Fonte | Linhas | Válidas | Ausentes |
| --- | --- | --- | --- | --- |
| 2016 | População | 5.571 | 5.570 | 1 |
| 2021 | População | 5.571 | 5.570 | 1 |
| 2022 | Censo | 5.570 | 5.570 | 0 |
| 2024 | População | 5.571 | 5.570 | 1 |
| 2025 | População | 5.571 | 5.571 | 0 |
| 2026 | População | 5.571 | 5.571 | 0 |
| 2018 | PIB | 5.570 | 5.570 | 0 |
| 2023 | PIB | 5.570 | 5.570 | 0 |

- **O valor ausente aparece como `"..."`** na população. O PIB não trouxe nenhum ausente nos anos testados. O tratamento de `"-"` e `"X"` segue previsto no spec, mas não apareceu nestes recortes.
- **O município 5.571º é Boa Esperança do Norte (MT).** É novo: aparece com `"..."` até 2024 e não tem PIB. A API de localidades lista 5.571, não 5.570. Isso vale para as dimensões e para os testes de contagem do pipeline.
- **Um município vem com `microrregiao` nulo** na API de localidades. É preciso usar a hierarquia nova (`regiao-imediata` → `regiao-intermediaria` → UF) como alternativa ao montar a dimensão de municípios. Só um registro tem esse problema, mas ele derruba um script ingênuo.

## 4. Limites das APIs (testados)

### 4.1 IBGE: o limite é de 100.000 valores por chamada

Um valor é uma combinação de município e ano. Testei o Brasil inteiro (`N6[all]`) aumentando o número de anos da população:

| Anos na chamada | Valores | Resultado |
| --- | --- | --- |
| 1 | 5.571 | OK (0,7 s) |
| 10 | 55.710 | OK (2,1 s) |
| 15 | 83.565 | OK (3,3 s) |
| 16 | 89.136 | OK |
| 17 | 94.707 | OK |
| **18** | **100.278** | **HTTP 500** |
| 19 e 20 | 105.849 e 111.420 | HTTP 500 |
| 22 (todos) | 122.562 | HTTP 500 |

O PIB se comporta igual: 10 anos (55.700 valores) passa e os 22 anos falham. A falha é uma regra de volume, não um problema de rede: o erro aparece em 0,1 s, antes de qualquer processamento.

Por região, **todos os 22 anos passam** nos dois indicadores:

| Região | Municípios | Valores (22 anos) | Tempo, população | Tempo, PIB |
| --- | --- | --- | --- | --- |
| Norte | 450 | 9.900 | 1,1 s | 1,6 s |
| Nordeste | 1.794 | 39.468 | 2,1 s | 2,4 s |
| Sudeste | 1.668 | 36.696 | 3,1 s | 2,6 s |
| Sul | 1.191 | 26.202 | 2,6 s | 1,8 s |
| Centro-Oeste | 531 | 11.682 | 0,7 s | 0,7 s |

A região mais pesada (Nordeste) usa 39% do limite, então há folga mesmo se o histórico crescer.

**Anomalia da chamada por região:** a soma das cinco regiões dá 5.634 municípios, 63 a mais que os 5.571 reais. O excesso está no Centro-Oeste, que devolve 531 municípios em vez de 468: além de GO (246), MT (142), MS (79) e DF (1), vêm **62 de Tocantins e 1 de Rondônia**, que pertencem ao Norte e já aparecem na chamada do Norte. Não investiguei a causa, parece um comportamento da API para esse filtro. Por UF isso não acontece: as 27 chamadas somam exatamente 5.571.

Sintaxe usada: `localidades=N6[N2[3]]` para a região Sudeste (1 Norte, 2 Nordeste, 3 Sudeste, 4 Sul, 5 Centro-Oeste).

### 4.2 Banco Central

| Teste | Resultado |
| --- | --- |
| Série 432 sem datas | **HTTP 406**, mensagem pedindo `dataInicial` |
| Série 432 de 2010 a 2023 (mais de 10 anos) | **HTTP 406** |
| Janela de 10 anos | Funciona |

### 4.3 Estratégia de lotes recomendada

Duas formas funcionam, e a escolha é do spec:

| Estratégia | Chamadas por indicador (22 anos) | Observação |
| --- | --- | --- |
| **Uma chamada por UF** (27), todos os anos juntos | 27 | Resultado exato (5.571 municípios, sem duplicidade), e dá para reprocessar só o estado que falhou. A que eu recomendo |
| Uma chamada por região (5) | 5 | Menos chamadas e folga no limite, mas o Centro-Oeste traz 63 municípios duplicados do Norte, o que exige deduplicar |
| Brasil inteiro por faixas de até 17 anos | 2 | Funciona, mas fica a cerca de 5% do limite, e qualquer ano novo exige refazer a divisão |

Na carga incremental (n8n), o volume é pequeno: um ano novo para 5.571 municípios são 5.571 valores, longe do limite. Nesse caso, uma chamada nacional com os anos novos basta.

## 5. A quebra de série da população

A população estimada tem duas bases. Até 2021, as estimativas partiam de projeções anteriores ao Censo 2022. De 2024 em diante, partem do Censo 2022. Somando todos os municípios:

| Ano | População total | Origem |
| --- | --- | --- |
| 2016 | 206,1 mi | Estimativa, base antiga |
| 2021 | 213,3 mi | Estimativa, base antiga |
| 2022 | 203,1 mi | **Censo** |
| 2024 | 212,6 mi | Estimativa, base Censo 2022 |
| 2025 | 213,4 mi | Estimativa |
| 2026 | 214,2 mi | Estimativa |

A estimativa de 2021 superestimava a população em cerca de 10 milhões de pessoas em relação ao Censo. Consequência para o crescimento populacional, por mediana dos municípios:

| Janela | Mediana ao ano | 1º e 99º percentis ao ano |
| --- | --- | --- |
| 2021 → 2024 (cruza a quebra) | **-0,28%** | n/d |
| 2021 → 2026 (cruza a quebra) | n/d | -7,3% a +8,1% |
| 2022 (Censo) → 2026 | **+0,72%** | -1,0% a +3,3% |

Cruzar a quebra produz crescimento negativo e extremos irreais, que só refletem a revisão metodológica. O problema é cruzar a quebra, e não usar o passado: o IBGE publica o crescimento entre o Censo 2010 e o Censo 2022 por município, com limites compatibilizados, o que dá uma janela longa e consistente.

### 5.1 Duas janelas de crescimento

| Janela | Fonte | Base | Anos | Mediana ao ano | 1º e 99º percentis |
| --- | --- | --- | --- | --- | --- |
| Estrutural | Tabela 4709, variável 10605 | Dois censos (contagem real) | 12 | **+0,13%** | -2,0% a +3,9% |
| Recente | Censo 2022 e estimativa 2026 | Estimativa do IBGE | 4 | **+0,72%** | -1,0% a +3,3% |

A tabela 4709 cobre 5.570 municípios, sem nenhum ausente (só Boa Esperança do Norte, o município novo, fica de fora).

Como as duas janelas se relacionam, medido entre os 5.570 municípios:

- Correlação de 0,80 (Pearson) e 0,81 (Spearman).
- Das cidades no quarto superior de crescimento em 2010 a 2022, **71%** continuam no quarto superior em 2022 a 2026.
- Só nas cidades de 100 a 500 mil habitantes (289), a correlação cai para 0,64 e 69% continuam no topo.

Leituras:

1. As duas janelas apontam em boa parte as mesmas cidades, o que dá confiança ao indicador.
2. Os níveis diferem bastante (+0,13% contra +0,72%). Os 4 anos recentes são projeção do IBGE, e podem estar superestimando o crescimento. Não consegui medir quanto.

**Recomendação:** guardar as duas janelas em colunas separadas. A estrutural mostra a tendência medida, e a recente mostra o ritmo atual. Isso também permite separar cidades que crescem de forma consistente das que aceleraram só agora. Como combinar as duas no ranking continua em aberto.

## 6. Como calculei o PIB per capita

Não existe população estimada para 2023, o ano do PIB mais recente. Para não desperdiçar o PIB de 2023, interpolei a população de 2023 pela média geométrica entre o Censo 2022 e a estimativa de 2024. É uma decisão de modelagem, a confirmar no spec.

## 7. Retrato dos municípios (população 2026, PIB 2023)

### 7.1 Tamanho

- **Mediana de 11.386 habitantes.** 68% dos municípios (3.816) têm menos de 20 mil.
- **338 municípios têm 100 mil ou mais** e concentram **58% da população** do país.
- Total: 214,2 milhões de habitantes.

| Faixa | Municípios | População (mi) | PIB per capita, mediana (R$) | Cresc. pop., mediana a.a. |
| --- | --- | --- | --- | --- |
| < 20 mil | 3.816 | 32,0 | 27.990 | 0,56% |
| 20 a 50 mil | 1.068 | 32,9 | 27.007 | 1,00% |
| 50 a 100 mil | 349 | 24,4 | 38.050 | 1,25% |
| 100 a 500 mil | 289 | 58,4 | 44.039 | 1,48% |
| 500 mil a 1 mi | 34 | 23,6 | 48.891 | 1,67% |
| > 1 mi | 15 | 42,9 | 58.852 | 1,27% |

Quanto maior a cidade, maiores o PIB per capita e o crescimento mediano. Isso importa para o ranking: **"cidade que cresce" precisa ser medido dentro da faixa de tamanho**, porque a faixa de 100 a 500 mil cresce quase o dobro da mediana nacional.

### 7.2 Região

| Região | Municípios | População (mi) | PIB per capita, mediana (R$) | Cresc. pop., mediana a.a. |
| --- | --- | --- | --- | --- |
| Centro-Oeste | 468 | 17,4 | 49.484 | 0,77% |
| Nordeste | 1.794 | 57,4 | 14.983 | 0,77% |
| Norte | 450 | 18,9 | 25.205 | 1,41% |
| Sudeste | 1.668 | 89,0 | 32.585 | 0,70% |
| Sul | 1.191 | 31,5 | 47.437 | 0,55% |

- O PIB per capita mediano do Nordeste (R$ 15 mil) é cerca de um terço do Centro-Oeste e do Sul.
- O Norte tem o maior crescimento mediano (1,41%), mas parte de bases pequenas.
- O detalhe por UF é gerado pelo script, mas não foi incluído aqui.

### 7.3 Distribuição nacional (todos os municípios)

| | P10 | P25 | Mediana | P75 | P90 | P99 | Máx. |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PIB per capita (R$) | 12.658 | 16.591 | 29.454 | 49.093 | 74.009 | 195.642 | 700.707 |
| Crescimento pop. (% a.a.) | 0,05 | 0,42 | 0,72 | 1,15 | 1,70 | 3,33 | 5,93 |

## 8. Cuidado com o PIB per capita

A cauda do PIB per capita é longa (máximo de R$ 700 mil contra mediana de R$ 29 mil). Entre as cidades com 100 mil habitantes ou mais, as de maior PIB per capita são:

| Município | UF | População | PIB per capita (R$) |
| --- | --- | --- | --- |
| Maricá | RJ | 212.703 | 655.709 |
| Paulínia | SP | 117.554 | 593.074 |
| Cubatão | SP | 114.681 | 244.467 |
| Barueri | SP | 336.015 | 221.589 |
| Araucária | PR | 164.291 | 218.716 |
| Ipojuca | PE | 107.370 | 175.803 |
| Itajaí | SC | 302.247 | 174.986 |

Pelo meu conhecimento geral, e não pelos dados, vários desses municípios têm a economia ligada a petróleo (royalties), refino, petroquímica ou porto. Nesses casos o PIB mostra a produção da cidade, que não chega ao bolso do morador. O próprio podcast do Datacast alerta para isso ao falar de "poder de compra real".

Se o ranking usar PIB per capita como proxy de renda, ele vai empurrar essas cidades para o topo. Opções a discutir, todas com os dados do IBGE que já temos:

- limitar o peso do PIB per capita (por exemplo, usar percentil em vez de valor bruto, o que reduz o efeito dos extremos);
- aplicar um teto ou winsorizar os valores no P95 ou P99;
- explorar outras variáveis da tabela 5938 (por exemplo, impostos, variável 543) e checar se há valor adicionado por setor, para separar indústria de serviços. Não fiz essa verificação.

## 9. Teste rápido de candidatas por vertical

Filtros **ilustrativos**, só para medir se há massa de candidatas. Não são os critérios definitivos.

| Vertical | Filtro | Candidatas | Distribuição por região |
| --- | --- | --- | --- |
| Academia premium | 100 a 500 mil hab. e PIB per capita no top 25% dessa faixa (≥ R$ 66,9 mil) | **73** | Sudeste 43, Sul 16, Nordeste 6, Centro-Oeste 6, Norte 2 |
| Farmácia popular | 50 a 300 mil hab., crescimento ≥ mediana nacional (0,72%) e PIB per capita ≤ mediana (R$ 29,5 mil) | **201** | Nordeste 121, Norte 38, Sudeste 25, Centro-Oeste 9, Sul 8 |
| Cidade média em crescimento (genérico) | 100 a 500 mil hab. e crescimento no top 25% nacional (≥ 1,15% a.a.) | **197** de 289 | Sudeste 75, Nordeste 49, Sul 28, Norte 24, Centro-Oeste 21 |

Leituras:

- **Academia:** 73 candidatas, mas a lista vem dominada por cidades industriais (Maricá, Paulínia, Cubatão, Barueri). Sem tratar o PIB per capita (seção 8), o ranking de academia ficaria pouco confiável.
- **Farmácia:** a lista é bem mais robusta, com a maior parte no Nordeste e no Norte, e os primeiros colocados são cidades de região metropolitana em forte crescimento (Camboriú-SC, Goianira-GO, São Cristóvão-SE, Iranduba-AM, Extremoz-RN).
- **Genérico:** no terceiro filtro, 68% das cidades médias (197 de 289) passam do corte de crescimento do P75 nacional. Um critério que aprova dois terços da faixa não discrimina quase nada. Ele precisa ser relativo à faixa de tamanho (ver seção 7.1).

Os cinco primeiros por crescimento nesse filtro genérico: Sinop-MT (4,2% a.a.), Camboriú-SC, Palhoça-SC, São Cristóvão-SE e Parauapebas-PA.

### 9.1 Concorrência: CEMPRE (testado com varejo farmacêutico)

O IBGE e o BCB não trazem concorrência diretamente, mas o **Cadastro Central de Empresas (CEMPRE)** do IBGE conta unidades locais por município e por atividade (CNAE). Isso fica dentro do desafio, que permite "outros indicadores das duas fontes".

| Item | Valor |
| --- | --- |
| Tabela | 9528 (2022 a 2024). A 6450 cobre 2006 a 2021, mas as duas séries **não se emendam** (seção 9.2) |
| Variável | 706, número de unidades locais |
| Classe testada | 47.71-7, comércio varejista de produtos farmacêuticos para uso humano e veterinário (id 117471 na classificação 12762) |
| Chamada | `/agregados/9528/periodos/2024/variaveis/706?localidades=N6[N3[{uf}]]&classificacao=12762[117471]` |
| Total de unidades | 134.927 (2022), 138.637 (2023), 138.489 (2024) |
| Cobertura em 2024 | 5.563 de 5.571 municípios com contagem. Os outros 8 vêm como `-`, que na convenção do IBGE significa zero. Os 7 com `-` nessa classe e com população conhecida são pequenos (mediana de 1.695 habitantes, máximo de 2.804), o que é coerente com zero farmácias. É uma leitura da convenção, que confirmei só por esse padrão |

Resultado, cidades de 50 a 300 mil habitantes (589 municípios), em farmácias por 100 mil habitantes:

| Medida | Valor |
| --- | --- |
| Mediana | 60,0 |
| 1º e 3º quartis | 49,7 e 72,9 |
| Menos atendidas | Tabatinga-AM (21,5), São Gabriel da Cachoeira-AM (25,7), Moreno-PE (26,0), Ibirité-MG (26,1), Tremembé-SP (26,1) |
| Mais saturadas | Santa Inês-MA (131,3), Floriano-PI (125,4), Picos-PI (119,4), Santa Luzia-MA (119,3), Santiago-RS (119,2) |

Por região, o Brasil tem uma farmácia para cada 1.547 habitantes. Farmácias por 100 mil habitantes: Centro-Oeste 80,7; Sul 71,8; Nordeste 68,4; Norte 61,9; Sudeste 57,2.

Limitações:

- A contagem é de unidades locais cadastradas no CNAE. Não mede alvará, tamanho da loja nem se pertence a rede.
- A classe inclui produtos veterinários.
- A variável de pessoal ocupado (707) vem muito suprimida (`X`). Usar só a contagem de unidades.

Outras fontes, só do meu conhecimento e **não verificadas**: o CNPJ aberto da Receita Federal (estabelecimentos por CNAE, com situação cadastral e data de abertura, mas em arquivos grandes, sem API, com código de município próprio e como terceira fonte) e cadastros da Anvisa e do Conselho Federal de Farmácia.

### 9.2 Academias (CNAE 93.13-1) e a quebra entre as séries

Mesma verificação para a classe 93.13-1, "Atividades de condicionamento físico" (id 117856 na classificação 12762), nas duas tabelas do CEMPRE. Total nacional de unidades locais, com farmácia ao lado:

| Ano | Academias | Farmácias | Tabela |
| --- | --- | --- | --- |
| 2006 | 6.167 | 78.916 | 6450 |
| 2010 | 13.670 | 87.056 | 6450 |
| 2015 | 24.324 | 91.976 | 6450 |
| 2019 | 31.915 | 95.687 | 6450 |
| 2020 | 31.643 | 98.661 | 6450 |
| 2021 | 34.226 | 103.244 | 6450 |
| **2022** | **56.589** | **134.927** | **9528** |
| 2023 | 62.639 | 138.637 | 9528 |
| 2024 | 69.138 | 138.489 | 9528 |

**As duas séries não se emendam.** De 2021 para 2022 as academias saltam 65% e as farmácias 31%, contra 8% e 5% no ano anterior. A tabela 6450 é marcada pelo IBGE como "série encerrada em 2021", e a 9528 começa em 2022. O número de municípios com academia também salta (3.447 para 4.464, contra +184 no ano anterior). O motivo não está nos nomes das tabelas, e não consegui explicá-lo. Por isso o crescimento só pode ser medido **dentro de cada série**, e o nível de 2022 em diante não é comparável com o de 2021 ou antes.

Crescimento das unidades locais, dentro de cada série:

| Janela | Série | Academias | Farmácias |
| --- | --- | --- | --- |
| 2006 a 2021 (15 anos) | 6450 | **+12,1% ao ano** (5,5 vezes) | +1,8% ao ano |
| 2016 a 2021 (5 anos) | 6450 | +6,6% ao ano | +2,2% ao ano |
| 2019 a 2021 (2 anos, pandemia) | 6450 | +3,6% ao ano (queda leve em 2020) | +3,9% ao ano |
| 2022 a 2024 (2 anos) | 9528 | **+22,2% no período** (+10,5% ao ano) | +2,6% no período (+1,3% ao ano) |

Leitura: o setor de academias cresce muito acima da população (que cresce menos de 1% ao ano) e das farmácias, e o ritmo recente (2022 a 2024) está de volta à faixa de dois dígitos. Isso confirma que academia está "em alta". O crescimento de farmácias é lento e estável.

Densidade em 2024, academias por 100 mil habitantes (municípios sem valor entram como zero):

| Faixa de população | Municípios | Academias | Por 100 mil hab. | Sem nenhuma |
| --- | --- | --- | --- | --- |
| < 20 mil | 3.815 | 8.019 | 25,1 | 685 |
| 20 a 50 mil | 1.068 | 8.459 | 25,7 | 20 |
| 50 a 100 mil | 349 | 7.296 | 29,9 | 2 |
| 100 a 500 mil | 289 | 19.939 | 34,1 | 0 |
| > 500 mil | 49 | 25.425 | 38,2 | 0 |

- Por região: Sul 41,9; Sudeste 35,5; Centro-Oeste 34,5; Nordeste 25,8; Norte 18,7. Brasil: uma academia para cada 3.098 habitantes, contra uma farmácia para cada 1.547.
- Nas cidades de 100 a 500 mil habitantes, a mediana é de 32,6 academias por 100 mil (quartis 24,2 e 41,4), e o crescimento mediano de 2022 a 2024 é de 22,8%.
- Cidades de 100 a 500 mil com **menos** academias por habitante: Cametá-PA (6,2), Breves-PA (9,4), Manacapuru-AM (10,6), São Lourenço da Mata-PE (11,0), Parintins-AM (11,8).
- Cidades de 100 a 500 mil que **mais abriram** academias de 2022 a 2024: Blumenau-SC (+48), Maringá-PR (+47), Jundiaí-SP (+40), Praia Grande-SP (+39), Uberaba-MG (+37).
- A correlação entre academias e farmácias por habitante (cidades de 50 mil ou mais) é de 0,22: fraca, ou seja, os dois indicadores de concorrência dizem coisas diferentes.

Limitações específicas de academia:

- A classe 93.13-1 junta qualquer unidade de condicionamento físico, de estúdio pequeno a rede grande. **Não separa academia premium**, que é o que o cliente hipotético queria. Um filtro "premium" teria de vir do PIB per capita, com a distorção descrita na seção 8.
- O `-` aparece em 707 municípios (mediana de 3.927 habitantes), coerente com zero academias em cidade pequena.
- A janela de 2022 a 2024 tem só três pontos.

### 9.3 As outras quatro verticais (teste de 13/12/2026)

Com a mudança de escopo para as seis verticais do desafio, testei se o CEMPRE cobre alimentação, idiomas, clínicas odontológicas e pet shops. Script: [explorar_verticais.py](../exploracao/explorar_verticais.py).

O CEMPRE só detalha a atividade até a classe do CNAE: a classificação 12762 tem 674 classes no nível mais fino e nenhuma subclasse. Isso resolve bem quatro verticais e mal duas.

| Vertical | Classe usada | Unidades no Brasil (2022, 2023, 2024) | Municípios de MG com unidade em 2024 (de 853) | Precisão |
| --- | --- | --- | --- | --- |
| Farmácias | 47.71-7 | 134.927, 138.637, 138.489 | 852 | Exata |
| Academias | 93.13-1 | 56.589, 62.639, 69.138 | 705 | Exata |
| Alimentação | 56.11-2 Restaurantes e outros estabelecimentos de alimentação e bebidas | 365.083, 381.943, 383.216 | 793 | Exata |
| Idiomas | 85.93-7 Ensino de idiomas | 13.632, 13.879, 13.865 | 242 | Exata |
| Clínicas odontológicas | 86.30-5 Atenção ambulatorial executada por médicos e odontólogos | 309.519, 352.033, 394.980 | 795 | Aproximada |
| Pet shops | 75.00-1 Atividades veterinárias | 24.062, 28.930, 34.351 | 496 | Aproximada |

O que isso significa:

- **Clínicas odontológicas:** a classe junta consultórios médicos e odontológicos. O número mede a oferta de atendimento ambulatorial particular, e não só a de dentistas.
- **Pet shops:** não há classe própria. A loja de animais fica dentro da 47.89-0 (comércio varejista de outros produtos, 194.187 unidades em 2024), que mistura dezenas de tipos de loja e foi descartada. A classe de veterinárias é a mais próxima: mede clínicas, e não lojas, mas acompanha o mesmo público.
- **Idiomas:** é a classe que mais separa cidades. Em MG, 611 dos 853 municípios não têm escola.
- **Valores ausentes:** nas sete classes testadas em MG só apareceram números e `-` (zero). Nenhum `X` nem `...`.
- **Volume:** as classes de todas as verticais cabem numa chamada por UF. A de MG, com sete classes e três anos, respondeu em 8,8 s com 0,9 MB.

## 10. Cenário macro

### 10.1 Situação atual

| Indicador | Agora | 12 meses atrás | Leitura |
| --- | --- | --- | --- |
| Meta da Selic | 13,75% | 15,00% | Em queda, mas ainda alta |
| Câmbio (média do mês) | R$ 5,60 | R$ 5,34 | Dólar mais caro |
| IPCA acumulado em 12 meses | 4,63% | 4,68% | Estável, perto do teto da meta |

A Selic de 13,75% é a mesma do fim de 2022. O IPCA mensal mais recente é o de outubro de 2026 (0,14%), e o câmbio de novembro é parcial.

### 10.2 Série anual

| Ano | Selic no fim do ano (%) | Câmbio, média (R$) | IPCA do ano (%) |
| --- | --- | --- | --- |
| 2017 | 7,00 | 3,19 | n/d |
| 2018 | 6,50 | 3,65 | n/d |
| 2019 | 4,50 | 3,94 | n/d |
| 2020 | 2,00 | 5,16 | 4,52 |
| 2021 | 9,25 | 5,39 | 10,06 |
| 2022 | 13,75 | 5,16 | 5,78 |
| 2023 | 11,75 | 4,99 | 4,62 |
| 2024 | 12,25 | 5,39 | 4,83 |
| 2025 | 15,00 | 5,59 | 4,26 |
| 2026 (até out.) | 13,75 | 5,19 | n/d |

- Na janela de 10 anos a Selic foi de 2,00% a 15,00%, com 50 mudanças de meta. O câmbio ficou entre R$ 3,05 e R$ 6,21.
- O IPCA aparece como "n/d" onde a tabela 7060 não tem os 12 meses (antes de 2020 e 2026 incompleto).

### 10.3 Resposta provisória às perguntas do desafio

- **A Selic subiu ou caiu nos últimos 12 meses?** Caiu, de 15,00% para 13,75%. Financiar uma unidade segue caro, mas menos que há um ano.
- **O IPCA acelera ou desacelera?** Está estável em torno de 4,6%.
- **O dólar subiu?** Sim, cerca de 5% em 12 meses na média mensal. Quem importa equipamento sente isso.
- **Expandir agora ou esperar?** O dado sozinho não diz. Sugestão: tratar o macro como um sinal de "momento" separado do ranking de cidades, com regra explícita (por exemplo, Selic em queda e câmbio estável).

## 11. O que isso muda no planejamento

### **Para o spec.md**

- Ingestão por UF (`N6[N3[x]]`) com todos os anos juntos: 27 chamadas por indicador, a maior (MG) com cerca de 19.000 valores, bem abaixo do limite de 100.000 (seção 4). A chamada por região funciona, mas duplica 63 municípios no Centro-Oeste.
- Tratar o 5.571º município (Boa Esperança do Norte) e o município com `microrregiao` nulo.
- Registrar a lacuna de população 2022 e 2023 e a regra de interpolação (seção 6).
- Incluir a tabela 4709 / variável 10605 (crescimento Censo 2010 a 2022) como fonte do crescimento estrutural.
- Incluir o Censo 2022 (4714 / 93) como fonte de população. Também traz área territorial (variável 6318), que permite calcular densidade demográfica, relevante para farmácia e útil para varejo em geral.
- Usar o IPCA da tabela 7060 (2020 em diante), ou a 1737 se quisermos histórico.
- Incluir o CEMPRE (tabela 9528, variável 706) como fonte de concorrência, com a classe CNAE da vertical escolhida (seção 9.1).

### **Para o prd.md**

- Declarar as duas janelas de crescimento (Censo 2010 a 2022, medida, e Censo 2022 a 2026, estimada) e como cada uma entra no ranking.
- Declarar a defasagem do PIB (2023) ao lado da população (2026).
- Definir como tratar PIB per capita extremo.
- Definir crescimento relativo à faixa de tamanho.

### **Para escolher o cliente**

- **Farmácia popular** tem dados mais limpos para o ranking, uma lista de candidatas ampla e coerente, e usa bem o crescimento, que é o indicador mais robusto dos três.
- **Academia premium** é viável, mas depende de resolver a distorção do PIB per capita.
- Qualquer vertical que pese renda vai herdar esse mesmo problema.

Essa escolha continua sendo sua. Os filtros da seção 9 são ilustrativos e precisam ser refeitos com os critérios e pesos definitivos.

## 12. Limitações desta exploração

- Os filtros de vertical usam cortes escolhidos por mim, sem validação com cliente.
- Não testei outras variáveis do IBGE nem outras séries do BCB. Do CEMPRE, testei só a classe de varejo farmacêutico.
- A caracterização das cidades industriais e de royalties (seção 8) vem do meu conhecimento geral, não dos dados do IBGE.
- Não confirmei por que a população de 2007, 2010, 2022 e 2023 está ausente na tabela 6579. A explicação (contagem e censo) é uma hipótese razoável, não verificada.
- O relatório é um retrato de 18/11/2026. As APIs mudam, e a tabela de população recebe novos anos todo ano.
