# 🐾 Radar de Expansão — PetViva (Lakehouse IBGE + Banco Central)

Sistema ponta a ponta de engenharia de dados desenvolvido na **Bússola Pública** para apoiar a expansão nacional da **PetViva** (rede de pet shops com varejo premium, banho & tosa e clínica veterinária) em todos os **5.570 municípios do Brasil**.

## 1. O Problema e o Cliente

A **PetViva** decidia onde abrir novas unidades de forma empírica, sem cruzar o potencial econômico/demográfico dos municípios com o cenário macroeconômico nacional. O **Radar de Expansão** resolve esse gargalo integrando duas fontes públicas oficiais:

- **IBGE:** Localidades, População Estimada (Agregado `6579` / Variável `9324`), PIB Municipal (Agregado `5938` / Variável `37`) e IPCA Mensal (Agregado `7060` / Variável `63`).
- **Banco Central (SGS):** Meta da Taxa Selic (Série `432`) e Dólar Comercial (Série `10813`).

## 2. Arquitetura (Medallion Lakehouse no Supabase)

```text
APIs Públicas (IBGE + BCB)
        │  requests em lotes (UF × Ano no IBGE; janelas anuais no BCB)
        ▼
[BRONZE] Supabase (JSONB bruto imutável + hash SHA-256 + timestamp)
        │  Pandas + SQLAlchemy (achatamento, tratamento de '-'/'...', tipagem)
        ▼
[SILVER] Supabase (Modelo Estrela: dim_regiao, dim_estado, dim_municipio,
                   dim_calendario, fato_indicadores_municipais, fato_indicadores_macro)
        │  Cálculo de PIB per capita alinhado ao ano do PIB + Percentis + Semáforo Macro
        ▼
[GOLD]   Supabase (gold.indicadores_municipio, gold.ranking_expansao, gold.contexto_macro)
        │
        ├──► Automação semanal incremental via n8n (n8n/radar_expansao_workflow.json)
        └──► Dashboard Executivo no Streamlit (src/app/app.py)
```

### Metodologia do Ranking (`gold.ranking_expansao`)

| Critério | Peso | Justificativa (Pet Shop) |
| :--- | :---: | :--- |
| **PIB per Capita** | 40% | Renda discricionária para rações super premium, estética e serviços veterinários |
| **População Estimada** | 30% | Massa crítica de potenciais tutores e animais domésticos |
| **Crescimento Populacional (%)** | 20% | Dinamismo demográfico e menor saturação de grandes redes |
| **PIB Total Municipal** | 10% | Densidade comercial e efeito polo regional |

As quatro dimensões são normalizadas por **percentil nacional (0–100)** para evitar distorções de outliers extremos.

## 3. Estrutura do Repositório

```text
radar-expansao/
├── README.md
├── prd.md                                # Requisitos de negócio e critérios do ranking
├── spec.md                               # Arquitetura técnica, endpoints e modelo de dados
├── agents.md                             # Regras de governança para desenvolvimento com IA
├── prompts/                              # Registro auditável de prompts e ajustes
├── sql/                                  # Scripts DDL idempotentes (Bronze, Silver e Gold)
├── src/
│   ├── config.py
│   ├── db.py
│   ├── ingestao/                         # Coleta resiliente IBGE + BCB -> Bronze
│   ├── transformacao/                    # Bronze -> Silver -> Gold
│   ├── run_pipeline.py                   # CLI principal do pipeline
│   └── app/app.py                        # Dashboard executivo Streamlit
├── n8n/radar_expansao_workflow.json      # Workflow semanal exportável (n8n Cloud)
├── docs/Radar_de_Expansao_PetViva.pptx   # Apresentação executiva (6 slides)
├── tests/test_pipeline.py                # Testes unitários das regras de negócio
├── requirements.txt
├── .env.example
└── .gitignore
```

## 4. Como Rodar o Projeto

### Pré-requisitos
- Python 3.10+
- Conta gratuita no [Supabase](https://supabase.com) (PostgreSQL)

### Passo a passo local
```bash
# 1. Crie e ative o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate

# 2. Instale as dependências
pip install -r requirements.txt

# 3. Configure sua conexão do Supabase
cp .env.example .env
# Edite o .env e cole a DATABASE_URL do seu projeto Supabase

# 4. Crie os schemas/tabelas e execute o pipeline completo (Bronze -> Silver -> Gold)
python -m src.run_pipeline --init-db

# Para atualizações incrementais (usado pelo n8n):
python -m src.run_pipeline --incremental

# 5. Rode os testes unitários
pytest -v

# 6. Suba o dashboard Streamlit
streamlit run src/app/app.py
```

### Automação no n8n
1. Importe o arquivo `n8n/radar_expansao_workflow.json` no seu n8n.
2. Configure a credencial **Supabase Postgres (Radar de Expansao)** com o host, banco, usuário e senha do seu projeto Supabase.
3. Ajuste o caminho do repositório no nó **Executar Pipeline Incremental** (ou substitua por chamada HTTP caso hospede o pipeline como serviço).
4. Ative o workflow (agendado para toda segunda-feira às 06h, horário de Brasília).

### Deploy no Streamlit Cloud
1. Suba este repositório no GitHub (garantindo que `.env` **não** seja versionado).
2. Acesse [Streamlit Community Cloud](https://streamlit.io/cloud), selecione o repositório e defina o arquivo principal como `src/app/app.py`.
3. Em **App Settings → Secrets**, adicione:
   ```toml
   DATABASE_URL = "postgresql://postgres.SEU_PROJETO:SUA_SENHA@aws-0-sa-east-1.pooler.supabase.com:6543/postgres?sslmode=require"
   ```
4. **Link do App Publicado:** [https://radar-expansao-6vxdveu6xmsdve8giy4w9e.streamlit.app/](https://radar-expansao-6vxdveu6xmsdve8giy4w9e.streamlit.app/)
5. **Apresentação Executiva (6 slides):** [docs/Radar_de_Expansao_PetViva.pptx](docs/Radar_de_Expansao_PetViva.pptx) e [Google Slides](https://docs.google.com/presentation/d/1UJBRITiZ-LoZZMOrokHA5rxKydx48e5dgRNR4_orBlo/edit)

## 5. Como eu usei IA neste projeto

O desenvolvimento seguiu um fluxo orientado por documentação e regras explícitas:

1. **Planejamento antes do código:** antes de escrever qualquer script Python ou SQL, foram elaborados `prd.md`, `spec.md` e `agents.md` para alinhar o problema da PetViva, os endpoints exatos do IBGE/BCB, a modelagem das três camadas e as restrições de segurança (zero credenciais no código, Bronze imutável).
2. **Registro auditável em `prompts/`:** cada etapa (planejamento, ingestão em lotes, transformação Silver/Gold e automação n8n/Streamlit) foi documentada em `prompts/` com o objetivo do prompt, o resultado gerado e as decisões de revisão humana (como o uso de percentis no ranking, juros compostos no IPCA 12m e alinhamento do denominador do PIB per capita ao ano de referência do PIB).
3. **Validação automatizada:** a lógica crítica de limpeza de valores ausentes (`"-"`, `"..."`), janelas de datas do Banco Central e scoring ponderado foi coberta por testes unitários em `tests/test_pipeline.py`.
