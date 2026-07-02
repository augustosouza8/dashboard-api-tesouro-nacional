import datetime

import pandas as pd
import streamlit as st

from src.utils.config import COD_MG, IBGE_AGREGADOS_BASE_URL
from src.utils.http import request_json

# Tabela 6579 - População residente estimada (Estimativas de População)
# Variável 9324 - População residente estimada
# Tabela 5938 - Produto Interno Bruto a preços correntes (PIB)
# Variável 37 - Produto Interno Bruto a preços correntes


@st.cache_data(ttl=datetime.timedelta(days=30), show_spinner=False)
def get_populacao_uf(cod_uf: int = COD_MG) -> pd.DataFrame:
    """Busca a estimativa de população mais recente do IBGE para a UF."""
    # Agregado 6579, Variavel 9324. Nivel territorial 3 (Unidade da Federação)
    url = f"{IBGE_AGREGADOS_BASE_URL}/6579/periodos/-1/variaveis/9324?localidades=N3[{cod_uf}]"

    try:
        data = request_json(url)
        if data and isinstance(data, list) and len(data) > 0:
            resultados = data[0].get("resultados", [])
            if resultados and len(resultados) > 0:
                series = resultados[0].get("series", [])
                if series and len(series) > 0:
                    serie_dados = series[0].get("serie", {})
                    # A chave é o ano, o valor é a população
                    anos = list(serie_dados.keys())
                    valores = list(serie_dados.values())
                    df = pd.DataFrame({"ano": anos, "populacao": valores})
                    df["populacao"] = pd.to_numeric(df["populacao"], errors="coerce")
                    df["ano"] = pd.to_numeric(df["ano"], errors="coerce")
                    return df
    except Exception as e:
        st.warning(f"Erro ao obter população do IBGE: {e}")

    return pd.DataFrame()


@st.cache_data(ttl=datetime.timedelta(days=30), show_spinner=False)
def get_pib_uf(cod_uf: int = COD_MG) -> pd.DataFrame:
    """Busca a série histórica do PIB anual a preços correntes para a UF."""
    url = f"{IBGE_AGREGADOS_BASE_URL}/5938/periodos/all/variaveis/37?localidades=N3[{cod_uf}]"

    try:
        data = request_json(url)
        if data and isinstance(data, list) and len(data) > 0:
            resultados = data[0].get("resultados", [])
            if resultados and len(resultados) > 0:
                series = resultados[0].get("series", [])
                if series and len(series) > 0:
                    serie_dados = series[0].get("serie", {})
                    # A chave é o ano, o valor é o PIB (em mil Reais)
                    anos = list(serie_dados.keys())
                    valores = list(serie_dados.values())
                    df = pd.DataFrame({"ano": anos, "pib_mil_reais": valores})
                    df["pib_mil_reais"] = pd.to_numeric(df["pib_mil_reais"], errors="coerce")
                    df["ano"] = pd.to_numeric(df["ano"], errors="coerce")
                    return df
    except Exception as e:
        st.warning(f"Erro ao obter PIB do IBGE: {e}")

    return pd.DataFrame()
