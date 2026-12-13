# 02. Planejamento: mudança de escopo para seis verticais

- Data: 13/12/2026
- Ferramenta: Claude Code (Opus 5.5 e Fable 5.2)

Rascunho escrito pela IA a partir da conversa. Os prompts são os textos enviados, na ordem. Revise os ajustes antes da entrega, porque são o registro do seu processo.

## 1. Retomada do projeto em outra máquina

### Prompt
> Quero abrir esse repositório aqui [link do GitHub]

### O que a IA entregou
O repositório clonado, um resumo do estado a partir do PROGRESSO.md e a sugestão de começar pela ingestão da bronze.

### O que foi ajustado
A pessoa interrompeu a sugestão: o escopo tinha mudado, e nada deveria ser construído antes de atualizar o planejamento.

## 2. Comparação com a descrição do desafio

### Prompt
> Criei uma pasta "desafio" com um arquivo "desafio.md". O escopo e as informações sobre o projeto foram atualizadas. [...] atualizar tudo sobre o projeto pra que reflita as novas informações

### O que a IA entregou
A IA comparou o arquivo com os documentos do repositório e respondeu que não havia mudança de escopo no texto: o repositório já refletia aquela descrição. Não alterou nada e perguntou o que tinha mudado.

### O que foi ajustado
A mudança não estava no arquivo, e sim em duas decisões da pessoa: o projeto passou a ser individual, e em vez de escolher uma vertical o Radar atende as seis, com a pessoa escolhendo a vertical na tela e recebendo 5 cidades com as justificativas. A base parte das perguntas guia do desafio.

## 3. O banco aguenta o novo escopo?

### Prompt
> consegue confirmar se o banco está acessível e se as alterações "cabem" nele?

### O que a IA entregou
A confirmação, pelo histórico do n8n, de que o ping diário vinha consultando o banco com sucesso, e uma estimativa de 57 MB a 155 MB para seis verticais, contra 500 MB do plano. A conexão direta demorou: o conector do Supabase estava em outra organização, o Windows bloqueava o Python (Controle de Aplicativo) e o `.env` foi preenchido primeiro com a chave da API no lugar da string do Postgres. Depois de resolvido, o banco mostrou 11 MB usados, as tabelas vazias e 27 pings com sucesso.

### O que foi ajustado
A IA parou no bloqueio do Windows em vez de contorná-lo, e a pessoa decidiu desativar a política. A IA apontou que as variáveis coladas no `.env` eram da API pública, que não enxerga os schemas do projeto.

## 4. As verticais novas existem no CEMPRE?

### Prompt
> Pode seguir, mas antes, dê uma olhada nos arquivos que adicionei na pasta desafio e o datacast

### O que a IA entregou
A comparação entre a descrição antiga e a nova (iguais no conteúdo, diferentes só na formatação), a leitura da transcrição do podcast e um teste na API do IBGE. O CEMPRE só chega à classe do CNAE: alimentação e idiomas têm classe própria, clínica odontológica vem junto com consultório médico e pet shop não tem classe. A IA propôs usar a classe de veterinárias para pet shop e marcar as duas medidas como aproximadas, com peso menor no ranking.

Em seguida reescreveu o prd.md e atualizou spec.md, agents.md, README.md e PROGRESSO.md para o novo escopo.

### O que foi ajustado
A revisar. Os pesos das quatro verticais novas, os portes mínimos, o teto do PIB per capita no percentil 95 e a regra do sinal de momento são propostas da IA, marcadas com `[PROPOSTA]` no PRD.

## 5. Stack e atualização só pelo n8n

### Prompt
> qual stack vc recomenda?

> Só uma coisa, a ingestão inicial é em python, a incremental não poderia ser só com n8n?

### O que a IA entregou
Na primeira resposta, a IA recomendou que o n8n agendasse a atualização e disparasse o pipeline em Python pelo GitHub Actions. Depois da segunda pergunta, reconheceu que a atualização só pelo n8n era melhor, com uma condição: a transformação precisava ser SQL dentro do banco, para que o Python e o n8n chamassem a mesma regra.

### O que foi ajustado
A ideia de fazer a atualização só com o n8n foi da pessoa e mudou a arquitetura proposta pela IA. O spec.md passou a prever funções SQL de transformação, e o `pandas` saiu do pipeline.

## 6. Modelo novo e carga inicial da bronze

### Prompt
> pode [fazer o push, escrever o SQL do modelo novo e aplicar no Supabase]

> Sim, pode atualizar [o spec.md e o agents.md e seguir para a ingestão em Python]

### O que a IA entregou
O SQL do modelo de seis verticais, com as verticais e os pesos carregados por arquivo e uma trava que falha se os pesos não somarem 100. Depois a carga inicial em `src/ingestao/`, com uma chave única por lote, e a execução no Supabase: 171 lotes na bronze.

### O que foi ajustado
A carga precisou de três execuções. A API do Banco Central devolveu erros 502 e 503 por cerca de 15 minutos, e os lotes que falharam foram buscados nas execuções seguintes, sem repetir os que já estavam gravados. A IA também encontrou datas futuras na série da Selic, que ficaram anotadas para a transformação.

## 7. Transformação em SQL e primeiro ranking

### Prompt
> se remova como co-autor meu caro. pode seguir com a transformação, mas não faça push

### O que a IA entregou
As funções `silver.atualizar()` e `gold.atualizar()`, o script que as chama e a primeira execução no Supabase: as três camadas carregadas em 9 segundos, sem fato órfão na rastreabilidade e com o ranking das seis verticais.

### O que foi ajustado
A primeira execução falhou: a função que achata o JSON do IBGE era fundida pelo Postgres com a consulta do CEMPRE, cada linha carregava o JSON inteiro e o banco ficou sem espaço temporário. A IA reescreveu a função em `plpgsql` e a carga passou.

A IA também apontou um problema no próprio ranking que tinha proposto: cidades de mineração, refino e royalties dominam o topo das seis verticais, porque o PIB per capita não mede a renda do morador. A decisão sobre o indicador de renda ficou em aberto.

A coautoria da IA foi retirada das mensagens de commit a pedido da pessoa.

## 8. Ranking com sete critérios

### Prompt
> tem mais coisa pra considerar, tipo, saturação do mercado, histórico da cidade, como vc mesmo deu exemplo. dá pra mudar o peso da renda sim, até pq dependendo da categoria a influencia pode ser menor

> Não, está OK

### O que a IA entregou
Antes de propor, a IA procurou no IBGE o que existia para medir cada ponto. Achou o rendimento domiciliar por pessoa do Censo 2022 (agregado 10295) e comparou com o PIB per capita em dez cidades: Parauapebas tem PIB per capita maior que o de Florianópolis e renda quase três vezes menor. Propôs sete critérios em três grupos (mercado, histórico e saturação), com a renda do Censo no lugar do PIB per capita, a oscilação do PIB em 10 anos como estabilidade econômica e o ritmo de abertura de concorrentes entre 2022 e 2024. Depois do aceite, ingeriu a renda (27 lotes), ajustou as funções SQL e os pesos e refez o ranking.

### O que foi ajustado
A direção veio da pessoa: considerar saturação e histórico da cidade, e variar o peso da renda por ramo. A IA tinha proposto antes só a troca do indicador de renda. Os pesos propostos foram aceitos sem mudança.

Dois pontos a IA decidiu na implementação e avisou: o ritmo de abertura é medido em unidades por 100 mil habitantes, e não em porcentagem, porque muitas cidades não tinham nenhuma unidade em 2022. E o teto no percentil 95 saiu, porque só existia para conter o PIB per capita.

O topo deixou de ser dominado por cidades de mineração e royalties. A IA apontou um caso a olhar: em academias, Boa Vista e Manaus aparecem no top 5 com renda baixa.

## 9. Histórico da renda

### Prompt
> estamos analisando os dados desde quando?

> sobre a renda por pessoa, não tem informações anteriores, pra saber também desse histórico?

> concordo, apenas como referência, pois serve apenas pra mostrar a evolução da renda, e talvez mostrar da inflação tb, na precisa ser um novo critério

### O que a IA entregou
A IA listou o período de cada dado e o que a nota de fato usa. Sobre a renda, encontrou a mesma medida no Censo 2010 (tabela 3578), testou em oito estados e mostrou que os valores são nominais e que cidades de renda baixa crescem mais em porcentagem. Recomendou usar o dado só como referência. Depois do aceite, carregou a renda de 2010, trocou a fonte do IPCA pela série histórica (tabela 1737, desde 2000) e calculou a inflação entre os dois Censos (106,1%) e a variação real da renda de cada município.

### O que foi ajustado
A ideia de olhar o histórico da renda e de mostrar a inflação ao lado foi da pessoa. A decisão de não criar um oitavo critério foi tomada em conjunto.

## 10. Atualização semanal no n8n

### Prompt
> pode fazer commit e push e seguir

### O que a IA entregou
O workflow `radar-expansao-atualizacao-semanal`, criado pelo conector do n8n: lê as chaves de lote da bronze, consulta os períodos do IBGE, busca só o que falta, grava o JSON bruto, chama `silver.atualizar()` e `gold.atualizar()` e registra o resultado. Rodou uma vez em modo manual, com sucesso, e foi publicado. Antes disso, a IA corrigiu a transformação da silver, que regravava todas as linhas a cada execução e tinha feito o banco crescer de 68 MB para 95 MB.

### O que foi ajustado
A IA mudou dois pontos do desenho que estava no spec. A comparação passou a ser com os lotes da bronze, e não com o último período da silver, para que um lote que falhou seja buscado de novo na semana seguinte. E a consulta ao Banco Central passou a incluir a última data salva, porque na segunda-feira cedo o intervalo ficaria sem cotação e a API devolveria erro.

Limite do teste: o caminho do IBGE não gravou lote, porque não havia período novo no dia.

## 11. Dashboard em Streamlit

### Prompt
> pode fazer commit e push e seguir

### O que a IA entregou
O app em `src/app/main.py`, seguindo a seção 5.6 do PRD: escolha do ramo e do recorte, cinco cidades com os três motivos mais fortes e um ponto de atenção, sinal de momento no topo, e abas com o cálculo da nota, a consulta por cidade e a evolução de Selic, inflação e dólar. A IA abriu o app no navegador e conferiu as abas.

### O que foi ajustado
Para a tela ler só a gold, a IA criou a visão `gold.verticais`. As frases dos motivos são montadas na tela com os valores e as notas já gravados, sem recalcular nada. Os textos da tela são da IA e ainda não foram revisados pela pessoa.

## 12. Correções depois da revisão externa

### Prompt
> Pedi uma revisão ao seu amigo da openai [...] tem pendências minhas e suas aí. dá uma olhada e toca a sua parte

### O que a IA entregou
A IA leu o parecer em [docs/avaliacao.md](../docs/avaliacao.md), feito por outra ferramenta (registro em [03-revisao-entrega.md](03-revisao-entrega.md)), e corrigiu os pontos técnicos: a gold passou a usar só anos com as 27 UFs completas, a bronze passou a recusar resposta vazia ou fora do formato (no Python e no n8n, pela mesma função SQL), a renda deixou de poder recuar para o Censo anterior, e a consulta por cidade ganhou busca, a lista completa e o PIB total. Cada correção teve um teste de aceite, descrito no spec.

### O que foi ajustado
A revisão cruzada foi ideia da pessoa. A IA concordou com os dois riscos principais e os reproduziu em simulação antes de corrigir. Ficaram abertos, por escolha da IA, a contagem de linhas rejeitadas na silver, a instalação do zero num banco isolado e o teste de leitura da tela com uma pessoa de fora.

## 13. Ajustes depois da revisão de UX

### Prompt
> e adicionei mais uma revisão, de UX/UI. dá uma olhada, na pasta docs

### O que a IA entregou
A IA leu [docs/revisao-ui-ux.md](../docs/revisao-ui-ux.md), feita por outra ferramenta sobre uma versão anterior da tela. Parte dos pontos já estava resolvida. Aplicou o resto: ramo e recorte acima das abas, comparação dos pesos dos seis ramos, gatilhos da regra e leitura do ramo no cartão de momento, gráficos em cartões lado a lado com datas em português, frase do ritmo de abertura como saldo e nomes de aba mais curtos.

### O que foi ajustado
Os seis textos de leitura do momento por ramo foram escritos pela IA, com conhecimento geral, e ficaram em tabela. Precisam da revisão de quem conduz o projeto.

## 14. Segunda rodada de revisões

### Prompt
> Pedi pra ele reavaliar, seguem as analises [...] O UI/UX, é seu amigo antigravity que está analisando, segue o segundo parecer

### O que a IA entregou
A IA tratou os pontos das duas reavaliações. Na bronze, a validação passou a conferir se cada período pedido veio na resposta. Na gold, o ano das unidades locais só vale com as 27 UFs em todas as classes. Na tela, a aba de cidades passou a seguir o recorte do topo, o ano foi para o título das colunas e os textos ganharam singular e plural.

### O que foi ajustado
A revisão achou um erro da própria IA: o print de recomendação do README tinha sido salvo em branco, porque a IA copiou a captura sem abrir a imagem. A IA refez o print e passou a abrir cada imagem antes de copiar.

Os dois casos de validação que a revisão reproduziu (um devolvia nulo, o outro era aceito) estavam errados na versão da IA e foram corrigidos com teste.

## 15. Terceira rodada de revisões

### Prompt
> Terceira rodada: [...] Bronze: reproduzi um caso específico em que uma série válida mascara outra incompleta [...] Dashboard: falta identificar nominalmente os municípios excluídos

### O que a IA entregou
A validação da bronze passou a conferir cada série e cada classe pedida, em vez do conjunto da resposta. A tela passou a listar pelo nome as cidades com porte mínimo que ficam fora por falta de dado, como o PRD previa.

### O que foi ajustado
A IA tinha corrigido a validação duas vezes e nas duas deixou um caso passar, que a revisão reproduziu. Desta vez, antes de apertar a regra, conferiu nas 72.408 séries já gravadas que a regra mais rígida não recusaria nenhum lote existente.
