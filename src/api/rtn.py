import datetime
import os
import re

import pandas as pd
import streamlit as st

from src.utils.cache import get_cache_path
from src.utils.config import RTN_FALLBACK_URL
from src.utils.http import download_file, request_json

RTN_API_URL = "https://apiapex.tesouro.gov.br/aria/v1/series-temporais/custom/resultado-fiscal"

RTN_CODIGOS_MACRO = {
    "10.01.1": "Receita Total",
    "10.02.1": "Transferências a Estados e Municípios",
    "10.01.2": "Receita Líquida",
    "10.03.1": "Despesa Total",
    "10.04.1": "Resultado Primário",
}

RTN_SERIES_MAP = {
    r"^1\.\s*RECEITA TOTAL.*": "Receita Total",
    r"^2\.\s*TRANSF\.\s*POR REPARTIÇÃO.*": "Transferências a Estados e Municípios",
    r"^3\.\s*RECEITA LÍQUIDA.*": "Receita Líquida",
    r"^4\.\s*DESPESA TOTAL.*": "Despesa Total",
    r"^5\.\s*RESULTADO PRIMÁRIO GOVERNO CENTRAL.*": "Resultado Primário",
}


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def fetch_tema_api(tema: int, is_real: bool, anos_historico: int = 4) -> pd.DataFrame:
    """Busca todas as séries de um tema da API de Séries Temporais do Tesouro em uma única chamada."""
    try:
        ano_inicio = datetime.datetime.now().year - anos_historico
        params = {
            "tema": tema,
            "correcao_ipca": "true" if is_real else "false",
            "data_inicio": f"01/{ano_inicio}",
            "pageSize": 10000,
        }
        response = request_json(RTN_API_URL, params=params, timeout=15)
        if isinstance(response, dict) and "registros" in response:
            registros = response["registros"]
            if registros:
                df = pd.DataFrame(registros)
                df["data"] = pd.to_datetime(df["data"])
                df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
                return df
    except Exception as e:
        st.warning(f"Não foi possível consultar Tema {tema} na API: {e}")
    return pd.DataFrame()


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_rtn_historico(is_real: bool = False) -> pd.DataFrame:
    df_api = fetch_tema_api(10, is_real)
    if not df_api.empty:
        df_macro = df_api[df_api["codigoSerie"].isin(RTN_CODIGOS_MACRO.keys())].copy()
        if not df_macro.empty:
            df_macro["Serie"] = df_macro["codigoSerie"].map(RTN_CODIGOS_MACRO)
            return (
                df_macro[["data", "Serie", "valor"]]
                .sort_values(["Serie", "data"])
                .reset_index(drop=True)
            )

    st.info("API Apex instável. Acionando fallback resiliente (CKAN/Excel)...")
    df_fallback = _get_rtn_historico_fallback()
    if is_real:
        st.warning(
            "⚠️ Dados exibidos em valores Nominais (Fallback ativado e deflação nativa indisponível)."
        )
    return df_fallback


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_despesas_detalhes(is_real: bool = False) -> pd.DataFrame:
    df_api = fetch_tema_api(10, is_real)
    if df_api.empty:
        return pd.DataFrame()

    # 10.03.1.1: Previdência
    # 10.03.1.2: Pessoal
    # 10.03.1.4.2: Discricionárias
    # 10.03.1.3.14: Sentenças e Precatórios
    codigos = {
        "10.03.1.1": "Benefícios Previdenciários",
        "10.03.1.2": "Pessoal e Encargos",
        "10.03.1.4.2": "Discricionárias",
        "10.03.1.3.14": "Sentenças e Precatórios",
    }
    df_det = df_api[df_api["codigoSerie"].isin(codigos.keys())].copy()
    df_det["Serie"] = df_det["codigoSerie"].map(codigos)
    return df_det[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_precatorios_detalhes(is_real: bool = False) -> pd.DataFrame:
    df_api = fetch_tema_api(10, is_real)
    if df_api.empty:
        return pd.DataFrame()

    codigos = {
        "10.03.1.3.14": "Outras Obrigatórias - Precatórios",
        "10.03.1.2.1": "Pessoal - Precatórios",
        "10.03.1.1.1.1": "Previdência (Urbano) - Precatórios",
        "10.03.1.1.2.1": "Previdência (Rural) - Precatórios",
    }
    df_det = df_api[df_api["codigoSerie"].isin(codigos.keys())].copy()
    df_det["Serie"] = df_det["codigoSerie"].map(codigos)
    return df_det[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_arrecadacao_tributos(is_real: bool = False) -> pd.DataFrame:
    df_api = fetch_tema_api(10, is_real)
    if df_api.empty:
        return pd.DataFrame()

    codigos = {
        "10.01.1.1.03": "Imposto de Renda",
        "10.01.1.1.02": "IPI",
        "10.01.1.1.05": "Cofins",
        "10.01.1.1.07": "CSLL",
    }
    df_det = df_api[df_api["codigoSerie"].isin(codigos.keys())].copy()
    df_det["Serie"] = df_det["codigoSerie"].map(codigos)
    return df_det[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_subsidios_agro(is_real: bool = False) -> pd.DataFrame:
    """Extrai os subsídios federais voltados ao Agronegócio do Tema 10."""
    df_api = fetch_tema_api(10, is_real)
    if df_api.empty:
        return pd.DataFrame()

    codigos = {
        "10.03.1.3.15.1.12": "Funcafé",
        "10.03.1.3.15.1.01": "Equalização de Custeio Agropecuário",
        "10.03.1.3.15.1.03.3": "Garantia à Sustentação de Preços",
        "10.03.1.3.15.1.02": "Equalização de Investimento Rural",
        "10.03.1.3.15.2": "Proagro",
    }
    df_det = df_api[df_api["codigoSerie"].isin(codigos.keys())].copy()
    df_det["Serie"] = df_det["codigoSerie"].map(codigos)
    return df_det[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_resultado_nominal(is_real: bool = False) -> pd.DataFrame:
    """Extrai as séries abaixo da linha (Juros e Nominal)."""
    df_api = fetch_tema_api(10, is_real)
    if df_api.empty:
        return pd.DataFrame()

    # 10.04.1.1.2: Juros
    # O RTN possui a série "9. JUROS NOMINAIS" e "10. RESULTADO NOMINAL"
    # Vamos achar o código correto filtrando pelo nome
    df_juros = df_api[
        df_api["nomeSerie"].str.contains("Juros Nominais", case=False, na=False)
    ].copy()
    df_nominal = df_api[
        df_api["nomeSerie"].str.contains(
            "Resultado Nominal do Governo Central", case=False, na=False
        )
    ].copy()
    df_primario = df_api[df_api["codigoSerie"] == "10.04.1"].copy()

    dfs = []
    if not df_primario.empty:
        df_primario["Serie"] = "Resultado Primário"
        dfs.append(df_primario)
    if not df_juros.empty:
        df_juros["Serie"] = "Juros Nominais"
        dfs.append(df_juros)
    if not df_nominal.empty:
        df_nominal["Serie"] = "Resultado Nominal"
        dfs.append(df_nominal)

    if not dfs:
        return pd.DataFrame()

    df_det = pd.concat(dfs, ignore_index=True)
    return df_det[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_repasses_especificos(is_real: bool = False) -> pd.DataFrame:
    """Extrai transferências além do FPE."""
    df_api = fetch_tema_api(10, is_real)
    if df_api.empty:
        return pd.DataFrame()

    codigos = {
        "10.02.1.3": "Salário Educação",
        "10.02.1.4": "Recursos Naturais (Royalties)",
        "10.02.1.5": "CIDE Combustíveis",
        "10.02.1.2": "Fundos Constitucionais",
    }
    df_det = df_api[df_api["codigoSerie"].isin(codigos.keys())].copy()
    df_det["Serie"] = df_det["codigoSerie"].map(codigos)
    return df_det[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_investimentos(is_real: bool = False) -> pd.DataFrame:
    """Tema 13: Investimento (GND 4) por Função"""
    df_api = fetch_tema_api(13, is_real)
    if df_api.empty:
        return pd.DataFrame()

    # Filtrar apenas as séries que começam com 13.1.1.1 (GND 4 por função)
    df_gnd4 = df_api[df_api["codigoSerie"].str.startswith("13.1.1.1.")].copy()

    # Remover o prefixo "Função " do nome da série para ficar mais limpo
    df_gnd4["Serie"] = df_gnd4["nomeSerie"].str.replace("Função ", "")

    return df_gnd4[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_custeio_maquina(is_real: bool = False) -> pd.DataFrame:
    """Tema 20: Custeio Administrativo por Item"""
    df_api = fetch_tema_api(20, is_real)
    if df_api.empty:
        return pd.DataFrame()

    # Pegar os itens do grupo 20.1.1 (Custeio por item)
    # Ignorar totais
    df_itens = df_api[
        df_api["codigoSerie"].str.startswith("20.1.1.")
        & (df_api["codigoSerie"] != "20.1.1")
        & (df_api["nomeSerie"] != "Custeio Administrativo - Total")
    ].copy()

    # Pegar apenas os mais granulares (se for subcategoria, ignora categoria pai)
    # Por simplicidade, vamos pegar alguns grandes itens:
    itens_alvo = [
        "Diárias",
        "Passagens e Despesas com Locomoção",
        "Serviços de Comunicação em Geral",
        "Serviços de Telecomunicações",
        "Locação de Veículos",
        "Serviços de Limpeza e Conservação",
        "Vigilância Ostensiva",
        "Serviços de Energia Elétrica",
    ]
    df_itens = df_itens[df_itens["nomeSerie"].isin(itens_alvo)].copy()
    df_itens["Serie"] = df_itens["nomeSerie"]
    return (
        df_itens[["data", "Serie", "valor"]].sort_values(["data", "Serie"]).reset_index(drop=True)
    )


def _get_rtn_historico_fallback() -> pd.DataFrame:
    filename = "rtn_historico.xlsx"
    dest_path = get_cache_path(filename)
    try:
        download_file(RTN_FALLBACK_URL, dest_path, timeout=30)
    except Exception as e:
        if not os.path.exists(dest_path):
            st.error(f"Erro ao baixar RTN e sem cache local disponível: {e}")
            return pd.DataFrame()
        else:
            st.warning("Aviso: Utilizando base do RTN em cache local (offline/fallback).")

    try:
        df_raw = pd.read_excel(dest_path, sheet_name="1.1-A", skiprows=4)
        col_desc = df_raw.columns[0]

        def mapear_serie(valor: object) -> str | None:
            if not isinstance(valor, str):
                return None
            for pattern, name in RTN_SERIES_MAP.items():
                if re.match(pattern, str(valor).strip(), re.IGNORECASE):
                    return name
            return None

        df_raw["Serie"] = df_raw[col_desc].apply(mapear_serie)
        df_filtered = df_raw[df_raw["Serie"].notna()].copy()
        df_filtered = df_filtered.drop(columns=[col_desc])

        cols_to_keep = ["Serie"] + [
            c
            for c in df_filtered.columns
            if isinstance(c, datetime.datetime) or (isinstance(c, str) and c.startswith("20"))
        ]

        df_melted = df_filtered[cols_to_keep].melt(
            id_vars=["Serie"], var_name="data_raw", value_name="valor"
        )

        df_melted = df_melted.dropna(subset=["valor"])
        df_melted["data"] = pd.to_datetime(df_melted["data_raw"], errors="coerce")
        df_clean = df_melted.dropna(subset=["data"]).copy()
        df_clean["valor"] = pd.to_numeric(df_clean["valor"], errors="coerce")

        df_clean = df_clean.sort_values(["Serie", "data"])
        df_clean = df_clean[["data", "Serie", "valor"]].reset_index(drop=True)

        return df_clean

    except Exception as e:
        st.error(f"Erro ao processar a planilha do RTN: {e}")
        return pd.DataFrame()
