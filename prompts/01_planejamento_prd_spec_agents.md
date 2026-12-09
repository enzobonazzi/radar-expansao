# Prompt 01 — Planejamento Estruturado (PRD, Spec e Agents)

## Etapa
Etapa 1 — Planejamento com IA antes do código.

## Prompt Utilizado
> Com base no desafio do Radar de Expansão (IBGE + Banco Central, arquitetura Medallion no Supabase, automação no n8n e dashboard no Streamlit), estruture os documentos `prd.md`, `spec.md` e `agents.md` para o cliente **PetViva** (rede de pet shops com plano de expansão nacional cobrindo todos os 5.570 municípios do Brasil). Defina critérios de ranking específicos para o varejo pet, pesos justificáveis e regras claras para lidar com limites de volume do IBGE e defasagem entre PIB e população.

## O Que a IA Entregou
- `prd.md` completo com definição do cliente PetViva, 8 perguntas de negócio (municipais, macroeconômicas e decisão integrada), fórmula de scoring ponderado por percentil (40% PIB per capita, 30% População, 20% Crescimento Populacional, 10% PIB Total) e definição de escopo.
- `spec.md` com diagrama da arquitetura Bronze → Silver → Gold → Streamlit/n8n, endpoints exatos do IBGE (`/api/v1/localidades` e `/api/v3/agregados`) e BCB (`/dados/serie/bcdata.sgs.{codigo}/dados`), modelagem completa das tabelas e regras de tratamento de nulos e descasamento temporal.
- `agents.md` com convenções de nomenclatura, regras de ouro da camada Bronze e padrão de commits.

## Ajustes e Decisões Humanas
- Optou-se pela **normalização por percentil (0–100)** em vez de min-max linear para impedir que cidades com PIB per capita extremo (como municípios pequenos com royalties de petróleo ou usinas hidrelétricas) ou São Paulo capital distorcessem a nota dos demais 5.569 municípios.
- Definida a regra explícita de calcular `pib_per_capita` usando a população do **mesmo ano de referência do PIB** (quando disponível), evitando distorção causada pela defasagem de ~2 anos na divulgação do PIB Municipal do IBGE.
