import datetime

import pandas as pd
import streamlit as st

from src.utils.config import COD_MG, SICONFI_BASE_URL
from src.utils.http import request_json


@st.cache_data(ttl=datetime.timedelta(days=7), show_spinner=False)
def get_entes() -> pd.DataFrame:
    """Busca a lista de entes federativos do SICONFI."""
    url = f"{SICONFI_BASE_URL}/entes"
    data = request_json(url)
    if isinstance(data, dict) and "items" in data:
        return pd.DataFrame(data["items"])
    return pd.DataFrame()


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_rreo(an_exercicio: int, nr_periodo: int, no_anexo: str, id_ente: str | int) -> pd.DataFrame:
    """Busca dados do RREO para um ente específico."""
    url = f"{SICONFI_BASE_URL}/rreo"
    params = {
        "an_exercicio": an_exercicio,
        "nr_periodo": nr_periodo,
        "co_tipo_demonstrativo": "RREO",
        "no_anexo": no_anexo,
        "id_ente": id_ente,
    }
    try:
        data = request_json(url, params=params)
        if isinstance(data, dict) and "items" in data:
            df = pd.DataFrame(data["items"])
            # Normalizar valores numéricos
            if "valor" in df.columns:
                df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
            return df
    except Exception as e:
        st.warning(
            f"Não foi possível obter RREO ({no_anexo}) para {id_ente} em {an_exercicio}/{nr_periodo}: {e}"
        )
    return pd.DataFrame()


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_receita_corrente_liquida(
    an_exercicio: int, nr_periodo: int, id_ente: str | int = COD_MG
) -> pd.DataFrame:
    """Busca a Receita Corrente Líquida (Anexo 03 do RREO)."""
    # O nome do anexo pode variar sutilmente, no SICONFI geralmente é "RREO-Anexo 03"
    return get_rreo(an_exercicio, nr_periodo, "RREO-Anexo 03", id_ente)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_transferencias_estado(
    an_exercicio: int, nr_periodo: int, id_ente: str | int = COD_MG
) -> pd.DataFrame:
    """Busca as transferências correntes recebidas (também no Anexo 03 do RREO ou Anexo 01)."""
    # Vamos usar o Anexo 01 (Balanço Orçamentário) que detalha as receitas por categoria econômica
    return get_rreo(an_exercicio, nr_periodo, "RREO-Anexo 01", id_ente)
