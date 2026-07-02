import datetime

import pandas as pd
import streamlit as st

from src.api.siconfi import get_transferencias_estado
from src.utils.config import COD_MG


@st.cache_data(ttl=datetime.timedelta(days=1), show_spinner=False)
def get_transferencias_constitucionais_mg(ano_base: int) -> pd.DataFrame:
    """
    Atua como um substituto resiliente para a APIApex de transferências,
    utilizando a base de dados oficial do SICONFI (RREO) do Tesouro Nacional.
    Isso garante que Minas Gerais tenha os dados consolidados de repasses federais
    sem depender de URLs instáveis ou arquivos mensais não normalizados.
    """
    # Buscamos os dados orçamentários bimestrais consolidados
    # RREO é publicado bimestralmente. Buscamos o 6º bimestre que traz o acumulado do ano,
    # ou tentamos todos os bimestres para construir a série.

    # Para o dashboard, vamos tentar extrair os bimestres disponíveis
    dfs = []

    # Iterar sobre bimestres
    for bimestre in range(1, 7):
        df_bim = get_transferencias_estado(ano_base, bimestre, COD_MG)
        if not df_bim.empty:
            df_bim["bimestre"] = bimestre
            df_bim["ano"] = ano_base
            dfs.append(df_bim)

    if not dfs:
        return pd.DataFrame()

    df_consolidado = pd.concat(dfs, ignore_index=True)

    # Filtrar apenas as linhas de receita que indicam Transferências Correntes ou da União
    # As rubricas mudam levemente com os anos, buscamos os radicais
    # Filtro focado em "Transferências Correntes", "Cota-Parte do FPE", etc.
    if "conta" in df_consolidado.columns:
        mask = df_consolidado["conta"].str.contains(
            "Transferências da União|Cota-Parte do FPE|Fundo de Participação dos Estados",
            case=False,
            na=False,
        )
        df_transf = df_consolidado[mask].copy()

        # Manter apenas as colunas relevantes (Receitas Realizadas/Arrecadadas no Ano)
        if "coluna" in df_transf.columns:
            # Pegar valores realizados até o bimestre atual
            df_realizado = df_transf[
                df_transf["coluna"].str.contains("Até o Bimestre|Realizada", case=False, na=False)
            ]
            return df_realizado

    return df_consolidado
