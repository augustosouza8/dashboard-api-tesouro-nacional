import pandas as pd


def aplicar_deflator_ipca(
    df: pd.DataFrame, df_ipca: pd.DataFrame, coluna_valor: str, coluna_data: str = "data"
) -> pd.DataFrame:
    """
    Deflaciona uma série de valores para o mês mais recente disponível no IPCA.
    """
    if df.empty or df_ipca.empty:
        return df

    df = df.copy()
    df_ipca = df_ipca.copy()

    # Garantir datetime
    df[coluna_data] = pd.to_datetime(df[coluna_data])
    df_ipca["data"] = pd.to_datetime(df_ipca["data"])

    # Ordenar o IPCA e calcular o número índice
    # IPCA do mês (variação percentual, ex: 0.5 para 0.5%)
    # Transformar em fator: (1 + ipca/100)
    df_ipca = df_ipca.sort_values("data")
    df_ipca["fator"] = 1 + (df_ipca["valor"] / 100)

    # Mês base para trazer a valor presente (último mês da série de IPCA)
    data_base = df_ipca["data"].max()

    # Calcular índice acumulado de trás pra frente
    # O valor no mês N a preços do mês Atual = Valor Mês N * Produtório do IPCA de N+1 até Atual

    # Criamos um DataFrame de todos os meses para não perder buracos
    datas_todas = pd.date_range(start=df_ipca["data"].min(), end=data_base, freq="MS")
    # O SGS manda o primeiro dia do mês. 'MS' = Month Start

    df_fator = pd.DataFrame({"data": datas_todas})
    df_fator = pd.merge(df_fator, df_ipca[["data", "fator"]], on="data", how="left").fillna(1.0)
    df_fator = df_fator.sort_values("data", ascending=False)

    # Cumprod do futuro para o passado
    # Para o mês mais recente, multiplicador = 1
    # Para o mês anterior, multiplicador = fator do mês recente
    df_fator["multiplicador_deflator"] = df_fator["fator"].shift(1).fillna(1.0).cumprod()

    # Arredondar todas as datas de ambos df e fator para o primeiro dia do mês
    df["data_mes"] = df[coluna_data].dt.to_period("M").dt.to_timestamp()
    df_fator["data_mes"] = df_fator["data"].dt.to_period("M").dt.to_timestamp()

    # Fazer o merge do multiplicador
    df = pd.merge(df, df_fator[["data_mes", "multiplicador_deflator"]], on="data_mes", how="left")

    # Aplicar o deflator
    coluna_real = f"{coluna_valor}_real"
    df[coluna_real] = df[coluna_valor] * df["multiplicador_deflator"]

    # Limpeza
    df = df.drop(columns=["data_mes", "multiplicador_deflator"])

    return df
