import streamlit as st
import pandas as pd
import plotly.express as px
import snowflake.connector


# =========================================================
# CONFIGURAÇÃO DA PÁGINA
# =========================================================

st.set_page_config(
    page_title="Dashboard - Municípios Brasileiros",
    page_icon="📊",
    layout="wide"
)


# =========================================================
# CONEXÃO COM O SNOWFLAKE
# =========================================================

def conectar_snowflake():
    """
    Cria conexão com o Snowflake usando as credenciais do arquivo:
    .streamlit/secrets.toml
    """

    conn = snowflake.connector.connect(
        account=st.secrets["snowflake"]["account"],
        user=st.secrets["snowflake"]["user"],
        password=st.secrets["snowflake"]["password"],
        role=st.secrets["snowflake"]["role"],
        warehouse=st.secrets["snowflake"]["warehouse"],
        database=st.secrets["snowflake"]["database"],
        schema=st.secrets["snowflake"]["schema"]
    )

    return conn


# =========================================================
# CARREGAMENTO DOS DADOS
# =========================================================

@st.cache_data
def carregar_dados():
    """
    Carrega os dados da tabela TB_MUNICIPIOS no Snowflake.

    Observação:
    Os campos numéricos são trazidos como VARCHAR e convertidos depois
    no pandas para evitar erro de conversão do Snowflake Connector.
    """

    conn = conectar_snowflake()

    query = """
        SELECT
            CAST(CODIGO_IBGE AS VARCHAR) AS CODIGO_IBGE,
            CAST(NOME_MUNICIPIO AS VARCHAR) AS NOME_MUNICIPIO,
            CAST(UF AS VARCHAR) AS UF,
            CAST(REGIAO AS VARCHAR) AS REGIAO,
            CAST(POPULACAO AS VARCHAR) AS POPULACAO,
            CAST(LATITUDE AS VARCHAR) AS LATITUDE,
            CAST(LONGITUDE AS VARCHAR) AS LONGITUDE
        FROM BRASIL_DB.PUBLIC.TB_MUNICIPIOS
    """

    df = pd.read_sql(query, conn)

    conn.close()

    # Padroniza nomes das colunas
    df.columns = df.columns.str.upper()

    # Converte campos numéricos com segurança
    df["CODIGO_IBGE"] = pd.to_numeric(df["CODIGO_IBGE"], errors="coerce")
    df["POPULACAO"] = pd.to_numeric(df["POPULACAO"], errors="coerce")
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"], errors="coerce")
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"], errors="coerce")

    # Remove registros sem código IBGE, se houver
    df = df.dropna(subset=["CODIGO_IBGE"])

    # Garante que UF e região estejam como texto
    df["UF"] = df["UF"].astype(str)
    df["REGIAO"] = df["REGIAO"].astype(str)
    df["NOME_MUNICIPIO"] = df["NOME_MUNICIPIO"].astype(str)

    return df


# =========================================================
# CABEÇALHO DO DASHBOARD
# =========================================================

st.title("Dashboard - Municípios Brasileiros")

st.markdown(
    """
    Análise dos municípios brasileiros com dados extraídos da API do IBGE,
    armazenados no Snowflake e visualizados com Streamlit e Plotly.
    """
)


# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:
    st.header("Configurações")

    if st.button("Atualizar dados do Snowflake"):
        st.cache_data.clear()
        st.success("Dados atualizados. Recarregue a página se necessário.")

    st.markdown("---")
    st.caption("Fonte: IBGE / Snowflake")


# =========================================================
# EXECUÇÃO DO CARREGAMENTO
# =========================================================

try:
    df = carregar_dados()

    if df.empty:
        st.warning(
            "A tabela TB_MUNICIPIOS está vazia. "
            "Execute primeiro o arquivo carregar_dados.py."
        )
        st.stop()

except Exception as erro:
    st.error("Erro ao conectar ou carregar os dados do Snowflake.")
    st.exception(erro)
    st.stop()


# =========================================================
# TRATAMENTO DOS DADOS PARA OS INDICADORES
# =========================================================

total_municipios = df["CODIGO_IBGE"].nunique()
total_estados = df["UF"].nunique()

municipios_por_regiao = (
    df.groupby("REGIAO", as_index=False)
    .agg(QUANTIDADE=("CODIGO_IBGE", "count"))
    .sort_values("QUANTIDADE", ascending=False)
)

regiao_mais_municipios = municipios_por_regiao.iloc[0]["REGIAO"]


# =========================================================
# COMPONENTE 1: CARDS DE MÉTRICAS
# =========================================================

st.subheader("Indicadores Gerais")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="Total de Municípios",
        value=f"{total_municipios:,}".replace(",", ".")
    )

with col2:
    st.metric(
        label="Total de Estados",
        value=total_estados
    )

with col3:
    st.metric(
        label="Região com Mais Municípios",
        value=regiao_mais_municipios
    )

st.markdown("---")


# =========================================================
# COMPONENTE 2: GRÁFICO DE BARRAS
# COMPONENTE 3: GRÁFICO DE PIZZA
# =========================================================

col_grafico_1, col_grafico_2 = st.columns(2)

with col_grafico_1:
    st.subheader("Municípios por Região")

    fig_bar = px.bar(
        municipios_por_regiao,
        x="REGIAO",
        y="QUANTIDADE",
        text="QUANTIDADE",
        title="Municípios por Região",
        labels={
            "REGIAO": "Região",
            "QUANTIDADE": "Quantidade de municípios"
        }
    )

    fig_bar.update_traces(
        textposition="outside"
    )

    fig_bar.update_layout(
        xaxis_title="Região",
        yaxis_title="Quantidade de municípios",
        showlegend=False
    )

    st.plotly_chart(fig_bar, use_container_width=True)


with col_grafico_2:
    st.subheader("Distribuição por Região")

    fig_pie = px.pie(
        municipios_por_regiao,
        names="REGIAO",
        values="QUANTIDADE",
        title="Distribuição por Região"
    )

    fig_pie.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    st.plotly_chart(fig_pie, use_container_width=True)


st.markdown("---")


# =========================================================
# COMPONENTE 4: TABELA TOP 10
# =========================================================

st.subheader("Estados com Mais Municípios")

top10_estados = (
    df.groupby("UF", as_index=False)
    .agg(QUANTIDADE=("CODIGO_IBGE", "count"))
    .sort_values("QUANTIDADE", ascending=False)
    .head(10)
)

st.dataframe(
    top10_estados,
    use_container_width=True,
    hide_index=True
)


# =========================================================
# RODAPÉ
# =========================================================

st.caption(
    f"Total de registros carregados do Snowflake: {len(df):,}".replace(",", ".")
)