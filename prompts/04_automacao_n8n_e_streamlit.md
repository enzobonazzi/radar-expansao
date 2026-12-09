# Prompt 04 — Automação n8n e Dashboard Executivo Streamlit

## Etapa
Etapas 6, 7 e 8 — Automação n8n, Dashboard Streamlit e README final.

## Prompt Utilizado
> Crie o workflow exportável `n8n/radar_expansao_workflow.json` com agendamento semanal (segunda-feira às 06h), consulta ao último período salvo no Supabase (Postgres), decisão condicional se há novos dados disponíveis nas APIs do IBGE/BCB e disparo da atualização incremental das camadas Bronze, Silver e Gold. Em seguida, construa o dashboard `src/app/app.py` em Streamlit lendo exclusivamente da camada Gold, com filtros de região, estado, porte e faixa populacional, gráficos Plotly de ranking e contexto macroeconômico, além de explicação clara da metodologia.

## O Que a IA Entregou
- Workflow `n8n/radar_expansao_workflow.json` pronto para importar no n8n, estruturado com Schedule Trigger, consulta Postgres no Supabase, chamadas HTTP de verificação de novos períodos (IBGE + BCB), nó condicional IF e disparo do pipeline Python incremental.
- Dashboard Streamlit (`src/app/app.py`) com 4 visões executivas: **Ranking de Expansão**, **Explorar Municípios & Cidades Médias**, **Contexto Macroeconômico (Semáforo)** e **Metodologia & Auditoria**, incluindo modo de demonstração offline caso a variável `DATABASE_URL` ainda não esteja configurada.

## Ajustes e Decisões Humanas
- Adicionado suporte tanto a `.env` local quanto a `st.secrets` do Streamlit Cloud, permitindo publicar o app com segurança sem expor credenciais no repositório.
- Incluída exportação em CSV do ranking filtrado diretamente na interface para que o time de expansão da PetViva leve a shortlist de cidades para reuniões de comitê.
