# Radar Federativo MG — Inteligência Fiscal com APIs Públicas

Este é um protótipo de dashboard executivo focado em traduzir o cenário fiscal e macroeconômico federal para a realidade do Tesouro Estadual de Minas Gerais. O projeto é 100% desenvolvido em Python (Streamlit) e consome apenas APIs públicas oficiais brasileiras, visando autonomia e resiliência de dados.

## 🏛️ Objetivos do Protótipo
1. **Radar RTN Brasil:** Exibir a evolução da saúde fiscal do Governo Central, utilizando os dados históricos e mensais do Resultado do Tesouro Nacional (RTN).
2. **Radar Federativo MG:** Avaliar as Transferências Constitucionais correntes efetivamente recebidas pelo estado, cruzando essa arrecadação com pressões macroeconômicas vigentes (IPCA e Selic).
3. **Resiliência:** Garantir que o dashboard funcione de modo autônomo, prevendo instabilidade de APIs. Para isso, há cacheamento de dados locais (`data/cache`) e fallbacks automáticos para extração de planilhas e datasets abertos caso as APIs parem de responder.

## 📡 Fontes de Dados e Endpoints Descobertos

Durante o diagnóstico das APIs fornecidas, adotamos a seguinte arquitetura para garantir a estabilidade do app:

- **SGS - Banco Central (Validado e Estável):**
  - **Série 433 (IPCA Mensal) e Série 4390 (Selic Acumulada Mensal).**
  - O app consome dados diretamente da rota de fallback oficial em `api.bcb.gov.br/dados/serie/bcdata.sgs.{id}/dados`.

- **SICONFI - Tesouro Nacional (Validado e Estável):**
  - Utilizamos a API de dados abertos para extrair as transferências recebidas por MG a partir dos demonstrativos orçamentários (RREO - Balanço Orçamentário e Anexo 03).
  - Rota: `https://apidatalake.tesouro.gov.br/ords/siconfi/tt/rreo`

- **Série Histórica RTN (Séries Temporais - API Apex):**
  - Utilizada a API Apex moderna na rota `/v1/series-temporais/custom/resultado-fiscal` consumindo o `Tema=10` e repassando o parâmetro de Correção do IPCA (`correcao_ipca=true/false`) nativo do Tesouro Nacional.
  - A API permite mapear a Receita Líquida, Despesa e Resultado Primário, sem necessidade de deflacionamento local.
  - *Fallback Híbrido:* O módulo `src/api/rtn.py` foi construído com resiliência: se o serviço principal da API Apex falhar, ele intercepta a exceção e automaticamente executa o raspador local da base `.xlsx` aberta do CKAN, transformando colunas caóticas num _DataFrame_ equivalente ao da API original.

- **Transferências Constitucionais:**
  - *Diagnóstico:* Da mesma forma que a API do RTN, as documentações da APIApex retornavam Erro 403 (Acesso Negado) ou redirecionamentos de login para scripts.
  - *Solução adotada:* Utilizamos a base de dados do próprio **SICONFI** (RREO) do estado de MG para ter com clareza o fluxo de caixa das transferências recebidas (FPE e afins), o que se provou mais seguro e alinhado aos números reais dos balanços do Estado.

## 🛠️ Como Instalar e Rodar Localmente

O projeto utiliza `uv` como gerenciador de dependências por sua imensa velocidade, mas é totalmente compatível com pip padrão.

### 1. Requisitos
- Python 3.11+
- `uv` instalado (opcional, recomendado: `pip install uv`)

### 2. Instalação e Execução

```bash
# 1. Crie o ambiente e instale as dependências
uv venv
source .venv/bin/activate  # No Windows: .venv\Scripts\activate
uv pip install -r pyproject.toml --extra dev

# Ou com pip tradicional:
# python -m venv .venv
# source .venv/bin/activate
# pip install streamlit pandas numpy requests plotly pyarrow tenacity python-dateutil openpyxl

# 2. Rode o Dashboard
streamlit run app.py
```

### 3. Validação de Código (Dev)
Seguindo regras estritas, o projeto é validado com:
```bash
uv run ruff format .
uv run ruff check .
uv run mypy --explicit-package-bases src/
uv run pytest
```

## 🚥 Limitações e Próximos Passos
- **Classificação Heurística:** Os semáforos verde/amarelo/vermelho são cálculos matemáticos simples (crescimento real de despesa x receita e limites de inflação) e **não substituem avaliação técnica**.
- **Deploy:** O projeto encontra-se na fase de desenvolvimento e prototipação local; credenciais em nuvem ou bancos de dados remotos não foram configurados.
- **Próxima iteração:** Inserir mapa dinâmico de todas as UFs para comparação de transferências por repasse *per capita* (Cruzando SICONFI com a recém adicionada API do IBGE).
