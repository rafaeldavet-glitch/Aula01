# Trabalho Snowflake, Streamlit e Power BI

Nome completo: Rafael Friedrich Davet


## Objetivo

Desenvolver um pipeline completo de análise de dados:

API pública brasileira do IBGE -> armazenamento no Snowflake -> dashboard em Streamlit -> dashboard no Power BI.

## Estrutura do projeto

```text
Trabalho\_Snowflake/
├── README.md
├── carregar\_dados.py
├── dashboard.py
├── App.py
├── requirements.txt
├── powerbi\_medidas\_dax.txt
├── .env.example
├── .streamlit/
│   └── secrets.toml.example
├── sql/
│   ├── 01\_snowflake.sql
│   └── 02\_validacao.sql
├── src/
│   └── ibge\_snowflake.py
└── prints/
    └── README.md
```

## Tabela criada no Snowflake

O projeto usa exatamente a base e o schema indicados no exercício:

* Database: `BRASIL\_DB`
* Schema: `PUBLIC`
* Warehouse: `COMPUTE\_WH`
* Tabela: `TB\_MUNICIPIOS`

Campos da tabela:

```text
CODIGO\_IBGE
NOME\_MUNICIPIO
UF
REGIAO
POPULACAO
LATITUDE
LONGITUDE
DATA\_CARGA
```

Observação: a API de Localidades do IBGE não retorna população municipal. Por isso, a coluna `POPULACAO` é criada na tabela, mas fica nula. O enunciado indica população "se disponível".

## 1\. Criar ambiente local

```bash
python -m venv venv
```

No Windows PowerShell:

```powershell
.\\venv\\Scripts\\Activate.ps1
```

Se houver bloqueio de execução de scripts no PowerShell:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\\venv\\Scripts\\Activate.ps1
```

Instale as bibliotecas:

```bash
pip install -r requirements.txt
```

## 2\. Configurar credenciais do Snowflake

Para teste local no Streamlit, copie:

```text
.streamlit/secrets.toml.example
```

para:

```text
.streamlit/secrets.toml
```

E preencha:

```toml
\[snowflake]
account = "SUA\_CONTA"
user = "SEU\_USUARIO"
password = "SUA\_SENHA"
role = "ACCOUNTADMIN"
warehouse = "COMPUTE\_WH"
database = "BRASIL\_DB"
schema = "PUBLIC"
```

Nunca envie `.streamlit/secrets.toml` ou `.env` para o GitHub.

## 3\. Executar a carga de dados

Rode:

```bash
streamlit run carregar\_dados.py
```

Na interface, clique em:

```text
Executar carga no Snowflake
```

O script executa as tarefas solicitadas:

1. Busca dados da API do IBGE.
2. Usa o CSV alternativo se a API estiver indisponível.
3. Conecta ao Snowflake usando `snowflake-connector-python`.
4. Cria a tabela `TB\_MUNICIPIOS`.
5. Carrega os dados na tabela.
6. Exibe o total de registros inseridos na interface.

## 4\. Validar no Snowflake

No worksheet do Snowflake, execute:

```sql
sql/02\_validacao.sql
```

Resultado esperado:

* Aproximadamente 5.570 municípios.
* 27 UFs.
* Nordeste como região com mais municípios.
* Minas Gerais como estado com mais municípios.

## 5\. Executar o dashboard Streamlit

Rode:

```bash
streamlit run dashboard.py
```

O dashboard lê diretamente a tabela `BRASIL\_DB.PUBLIC.TB\_MUNICIPIOS` no Snowflake.

O dashboard contém exatamente os 4 componentes solicitados:

1. Cards de métricas usando `st.metric()`:

   * Total de Municípios
   * Total de Estados
   * Região com Mais Municípios
2. Gráfico de barras usando `plotly.express.bar()`:

   * Título: `Municípios por Região`
   * Eixo X: Região
   * Eixo Y: Quantidade de municípios
3. Gráfico de pizza usando `plotly.express.pie()`:

   * Título: `Distribuição por Região`
   * Fatias: regiões
   * Valores: percentual/quantidade de municípios
4. Tabela Top 10:

   * Título: `Estados com Mais Municípios`
   * Colunas: UF e Quantidade
   * Ordenação decrescente
   * Exibição Top 10 apenas

Também foi incluído um botão lateral para atualizar os dados do Snowflake.

## 6\. Deploy no GitHub

```bash
git init
git add .
git commit -m "Trabalho Snowflake Streamlit Power BI"
git branch -M main
git remote add origin https://github.com/SEU\_USUARIO/trabalho-snowflake-streamlit.git
git push -u origin main
```

## 7\. Deploy no Streamlit Cloud

1. Acesse o Streamlit Community Cloud.
2. Clique em `New app`.
3. Selecione seu repositório do GitHub.
4. Em `Main file path`, use:

```text
dashboard.py
```

5. Em `App settings > Secrets`, cole:

```toml
\[snowflake]
account = "SUA\_CONTA"
user = "SEU\_USUARIO"
password = "SUA\_SENHA"
role = "ACCOUNTADMIN"
warehouse = "COMPUTE\_WH"
database = "BRASIL\_DB"
schema = "PUBLIC"
```

6. Clique em `Deploy`.
7. Copie a URL gerada e envie ao professor.

## 8\. Power BI

No Power BI Desktop:

1. Clique em `Obter Dados`.
2. Pesquise por `Snowflake`.
3. Configure:

   * Server: `\[sua\_conta].snowflakecomputing.com`
   * Warehouse: `COMPUTE\_WH`
   * Database: `BRASIL\_DB`
   * Schema: `PUBLIC`
4. Importe a tabela `TB\_MUNICIPIOS`.
5. Crie as medidas DAX contidas em `powerbi\_medidas\_dax.txt`.
6. Recrie os 4 visuais do Streamlit:

   * 3 cards
   * gráfico de barras
   * gráfico de pizza
   * tabela Top 10

## 9\. Principais insights esperados

Com a carga concluída, os dados tendem a mostrar:

* O Brasil possui cerca de 5.570 municípios.
* O Nordeste é a região com maior quantidade de municípios.
* Minas Gerais é o estado com maior quantidade de municípios.
* A distribuição territorial dos municípios é desigual entre as regiões.

## 10\. Dificuldades e soluções

* A API de Localidades do IBGE não traz população municipal. Solução: criar a coluna `POPULACAO` como nula, pois o enunciado indica população somente se disponível.
* A API pode ficar temporariamente indisponível. Solução: implementar fallback para o CSV alternativo indicado no exercício.
* Credenciais Snowflake não devem ser expostas. Solução: usar `.streamlit/secrets.toml` localmente e `App settings > Secrets` no Streamlit Cloud.

## 

