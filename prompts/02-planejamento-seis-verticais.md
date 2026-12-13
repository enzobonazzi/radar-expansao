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
