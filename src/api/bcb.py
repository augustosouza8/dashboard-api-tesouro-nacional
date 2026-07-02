import datetime

import pandas as pd
import streamlit as st

from src.utils.config import BCB_SGS_BASE_URL, SGS_IPCA_MENSAL, SGS_SELIC_ACUMULADA
from src.utils.http import request_json


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_sgs_series(
    codigo_serie: int,
    data_inicial: str | None = None,
    data_final: str | None = None,
    ultimos: int | None = None,
) -> pd.DataFrame:
    """
    Busca uma série temporal no SGS do Banco Central.
    """
    url = BCB_SGS_BASE_URL.format(codigo_serie)

    if ultimos is not None:
        url = f"{url}/ultimos/{ultimos}"

    params = {"formato": "json"}
    if data_inicial and ultimos is None:
        params["dataInicial"] = data_inicial
    if data_final and ultimos is None:
        params["dataFinal"] = data_final

    data = request_json(url, params=params)

    if not data:
        return pd.DataFrame()

    df = pd.DataFrame(data)
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    return df


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_ipca() -> pd.DataFrame:
    """Retorna a série completa do IPCA mensal."""
    return get_sgs_series(SGS_IPCA_MENSAL)


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_selic() -> pd.DataFrame:
    """Retorna a série completa da Selic acumulada mensal."""
    return get_sgs_series(SGS_SELIC_ACUMULADA)
