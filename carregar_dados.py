import streamlit as st
import pandas as pd
import requests
import snowflake.connector
from snowflake.connector.pandas_tools import write_pandas
from datetime import datetime


# =========================================================
# CONFIGURAÇÃO DA PÁGINA
# =========================================================

st.set_page_config(
    page_title="Carga IBGE para Snowflake",
    page_icon="❄️",
    layout="wide"
)


# =========================================================
# CONSTANTES
# =========================================================

URL_MUNICIPIOS = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios"
URL_CSV_FALLBACK = "https://raw.githubusercontent.com/kelvins/municipios-brasileiros/main/csv/municipios.csv"

UFS_VALIDAS = [
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS",
    "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC",
    "SP", "SE", "TO"
]

MAPA_UF = {
    11: {"UF": "RO", "REGIAO": "Norte"},
    12: {"UF": "AC", "REGIAO": "Norte"},
    13: {"UF": "AM", "REGIAO": "Norte"},
    14: {"UF": "RR", "REGIAO": "Norte"},
    15: {"UF": "PA", "REGIAO": "Norte"},
    16: {"UF": "AP", "REGIAO": "Norte"},
    17: {"UF": "TO", "REGIAO": "Norte"},
    21: {"UF": "MA", "REGIAO": "Nordeste"},
    22: {"UF": "PI", "REGIAO": "Nordeste"},
    23: {"UF": "CE", "REGIAO": "Nordeste"},
    24: {"UF": "RN", "REGIAO": "Nordeste"},
    25: {"UF": "PB", "REGIAO": "Nordeste"},
    26: {"UF": "PE", "REGIAO": "Nordeste"},
    27: {"UF": "AL", "REGIAO": "Nordeste"},
    28: {"UF": "SE", "REGIAO": "Nordeste"},
    29: {"UF": "BA", "REGIAO": "Nordeste"},
    31: {"UF": "MG", "REGIAO": "Sudeste"},
    32: {"UF": "ES", "REGIAO": "Sudeste"},
    33: {"UF": "RJ", "REGIAO": "Sudeste"},
    35: {"UF": "SP", "REGIAO": "Sudeste"},
    41: {"UF": "PR", "REGIAO": "Sul"},
    42: {"UF": "SC", "REGIAO": "Sul"},
    43: {"UF": "RS", "REGIAO": "Sul"},
    50: {"UF": "MS", "REGIAO": "Centro-Oeste"},
    51: {"UF": "MT", "REGIAO": "Centro-Oeste"},
    52: {"UF": "GO", "REGIAO": "Centro-Oeste"},
    53: {"UF": "DF", "REGIAO": "Centro-Oeste"},
}


# =========================================================
# CONEXÃO COM O SNOWFLAKE
# =========================================================

def conectar_snowflake():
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
# EXTRAÇÃO DOS DADOS DA API DO IBGE
# =========================================================

def extrair_dados_ibge():
    response = requests.get(URL_MUNICIPIOS, timeout=30)
    response.raise_for_status()

    municipios = response.json()
    lista = []

    for item in municipios:
        municipio = {
            "CODIGO_IBGE": item.get("id"),
            "NOME_MUNICIPIO": item.get("nome"),
            "UF": item.get("microrregiao", {})
                      .get("mesorregiao", {})
                      .get("UF", {})
                      .get("sigla"),
            "REGIAO": item.get("microrregiao", {})
                          .get("mesorregiao", {})
                          .get("UF", {})
                          .get("regiao", {})
                          .get("nome"),
            "POPULACAO": None,
            "LATITUDE": None,
            "LONGITUDE": None,
            "DATA_CARGA": datetime.now()
        }

        lista.append(municipio)

    df = pd.DataFrame(lista)
    return df


# =========================================================
# FALLBACK CSV
# =========================================================

def extrair_dados_csv_fallback():
    df_csv = pd.read_csv(URL_CSV_FALLBACK)

    # Padroniza nomes das colunas do CSV
    df_csv.columns = df_csv.columns.str.lower().str.strip()

    # Identifica as colunas principais de forma segura
    coluna_codigo = "codigo_ibge"
    coluna_nome = "nome"
    coluna_codigo_uf = "codigo_uf"
    coluna_latitude = "latitude"
    coluna_longitude = "longitude"

    df = pd.DataFrame()

    df["CODIGO_IBGE"] = df_csv[coluna_codigo]
    df["NOME_MUNICIPIO"] = df_csv[coluna_nome]

    df["CODIGO_UF"] = pd.to_numeric(df_csv[coluna_codigo_uf], errors="coerce")

    df["UF"] = df["CODIGO_UF"].map(
        lambda x: MAPA_UF.get(int(x), {}).get("UF") if pd.notna(x) else None
    )

    df["REGIAO"] = df["CODIGO_UF"].map(
        lambda x: MAPA_UF.get(int(x), {}).get("REGIAO") if pd.notna(x) else None
    )

    df["POPULACAO"] = None
    df["LATITUDE"] = df_csv[coluna_latitude] if coluna_latitude in df_csv.columns else None
    df["LONGITUDE"] = df_csv[coluna_longitude] if coluna_longitude in df_csv.columns else None
    df["DATA_CARGA"] = datetime.now()

    df = df.drop(columns=["CODIGO_UF"])

    return df


# =========================================================
# LIMPEZA DOS DADOS
# =========================================================

def limpar_dados(df):
    df.columns = df.columns.str.upper()

    df["UF"] = df["UF"].astype(str).str.strip().str.upper()
    df["REGIAO"] = df["REGIAO"].astype(str).str.strip()
    df["NOME_MUNICIPIO"] = df["NOME_MUNICIPIO"].astype(str).str.strip()

    # Mantém apenas as 27 UFs válidas
    df = df[df["UF"].isin(UFS_VALIDAS)]

    # Converte código IBGE para número
    df["CODIGO_IBGE"] = pd.to_numeric(df["CODIGO_IBGE"], errors="coerce")

    # Remove linhas sem código IBGE válido
    df = df.dropna(subset=["CODIGO_IBGE"])

    # Converte para inteiro
    df["CODIGO_IBGE"] = df["CODIGO_IBGE"].astype(int)

    # Remove duplicidades pelo código IBGE
    df = df.drop_duplicates(subset=["CODIGO_IBGE"], keep="first")

    # Converte campos numéricos opcionais
    df["POPULACAO"] = pd.to_numeric(df["POPULACAO"], errors="coerce")
    df["LATITUDE"] = pd.to_numeric(df["LATITUDE"], errors="coerce")
    df["LONGITUDE"] = pd.to_numeric(df["LONGITUDE"], errors="coerce")

    # Garante a ordem das colunas
    df = df[
        [
            "CODIGO_IBGE",
            "NOME_MUNICIPIO",
            "UF",
            "REGIAO",
            "POPULACAO",
            "LATITUDE",
            "LONGITUDE",
            "DATA_CARGA"
        ]
    ]

    return df


# =========================================================
# CRIAÇÃO DA TABELA NO SNOWFLAKE
# =========================================================

def criar_tabela(conn):
    cursor = conn.cursor()

    cursor.execute("USE DATABASE BRASIL_DB")
    cursor.execute("USE SCHEMA PUBLIC")

    cursor.execute(
        """
        CREATE OR REPLACE TABLE BRASIL_DB.PUBLIC.TB_MUNICIPIOS (
            CODIGO_IBGE INTEGER,
            NOME_MUNICIPIO VARCHAR,
            UF VARCHAR,
            REGIAO VARCHAR,
            POPULACAO INTEGER,
            LATITUDE FLOAT,
            LONGITUDE FLOAT,
            DATA_CARGA TIMESTAMP_NTZ
        )
        """
    )

    cursor.close()


# =========================================================
# CARGA NO SNOWFLAKE
# =========================================================

def carregar_no_snowflake(df):
    conn = conectar_snowflake()

    criar_tabela(conn)

    sucesso, nchunks, nrows, output = write_pandas(
        conn=conn,
        df=df,
        table_name="TB_MUNICIPIOS",
        database="BRASIL_DB",
        schema="PUBLIC",
        auto_create_table=False,
        overwrite=False
    )

    conn.close()

    return sucesso, nrows


# =========================================================
# INTERFACE STREAMLIT
# =========================================================

st.title("Carga de Dados IBGE para Snowflake")

st.markdown(
    """
    Este processo baixa os dados de municípios brasileiros,
    limpa os registros e grava na tabela `BRASIL_DB.PUBLIC.TB_MUNICIPIOS`.
    """
)

st.info(
    "A carga será feita com filtro para as 27 UFs válidas e remoção de municípios duplicados pelo código IBGE."
)

if st.button("Executar carga no Snowflake"):
    try:
        with st.spinner("Baixando dados da API do IBGE..."):
            try:
                df = extrair_dados_ibge()
                fonte = "API do IBGE"
            except Exception as erro_api:
                st.warning("A API do IBGE não respondeu corretamente. Usando CSV alternativo.")
                st.caption(f"Erro da API: {erro_api}")
                df = extrair_dados_csv_fallback()
                fonte = "CSV alternativo do GitHub"

        with st.spinner("Limpando e validando dados..."):
            df = limpar_dados(df)

        st.subheader("Validação antes da carga")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric("Total de municípios únicos", df["CODIGO_IBGE"].nunique())

        with col2:
            st.metric("Total de UFs", df["UF"].nunique())

        with col3:
            st.metric("Fonte dos dados", fonte)

        st.dataframe(df.head(20), use_container_width=True)

        if df["CODIGO_IBGE"].nunique() != 5570:
            st.warning(
                "Atenção: o total de municípios únicos está diferente de 5.570."
            )

        if df["UF"].nunique() != 27:
            st.warning(
                "Atenção: o total de UFs está diferente de 27."
            )

        with st.spinner("Gravando dados no Snowflake..."):
            sucesso, nrows = carregar_no_snowflake(df)

        if sucesso:
            st.success("Carga concluída com sucesso!")
            st.write(f"Registros inseridos no Snowflake: {nrows}")
        else:
            st.error("A carga no Snowflake não foi concluída.")

    except Exception as erro:
        st.error("Erro durante a carga dos dados.")
        st.exception(erro)