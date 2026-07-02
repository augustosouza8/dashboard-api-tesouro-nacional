import pandas as pd


def calcular_acumulado_12m(
    df: pd.DataFrame, coluna_valor: str, coluna_data: str = "data"
) -> pd.DataFrame:
    """Calcula o valor acumulado em 12 meses para uma série mensal."""
    if df.empty:
        return df

    df = df.copy()
    df = df.sort_values(coluna_data).reset_index(drop=True)

    # Soma móvel de 12 períodos
    coluna_acum = f"{coluna_valor}_12m"
    df[coluna_acum] = df[coluna_valor].rolling(window=12, min_periods=1).sum()

    return df


def classificar_semaforo_federal(df_rtn: pd.DataFrame) -> dict[str, str]:
    """
    Semáforo Federal (Heurística)
    Verde:
        - resultado primário melhora no acumulado em 12 meses; ou
        - receita líquida cresce acima da despesa
    Vermelho:
        - despesa cresce acima da receita; ou
        - resultado primário piora significativamente no acumulado em 12 meses
    Amarelo: sinais mistos
    """
    if df_rtn.empty:
        return {"cor": "cinza", "motivo": "Dados insuficientes"}

    # Extrair séries principais
    df_rp = df_rtn[df_rtn["Serie"] == "Resultado Primário"].copy()
    df_rec = df_rtn[df_rtn["Serie"] == "Receita Líquida"].copy()
    df_des = df_rtn[df_rtn["Serie"] == "Despesa Total"].copy()

    if df_rp.empty or df_rec.empty or df_des.empty:
        return {"cor": "cinza", "motivo": "Séries incompletas"}

    # Calcular 12m
    df_rp = calcular_acumulado_12m(df_rp, "valor")

    # Últimos dados
    rp_atual = df_rp["valor_12m"].iloc[-1]
    rp_anterior = df_rp["valor_12m"].iloc[-13] if len(df_rp) >= 13 else df_rp["valor_12m"].iloc[0]

    # Crescimento interanual
    rec_atual_12m = df_rec["valor"].iloc[-12:].sum()
    rec_anterior_12m = df_rec["valor"].iloc[-24:-12].sum() if len(df_rec) >= 24 else 1
    var_rec = (rec_atual_12m / rec_anterior_12m) - 1

    des_atual_12m = df_des["valor"].iloc[-12:].sum()
    des_anterior_12m = df_des["valor"].iloc[-24:-12].sum() if len(df_des) >= 24 else 1
    var_des = (des_atual_12m / des_anterior_12m) - 1

    # Heurística
    if var_rec > var_des and rp_atual > rp_anterior:
        return {"cor": "verde", "motivo": "Receita cresce mais que despesa e primário melhora."}
    elif var_des > var_rec and rp_atual < rp_anterior:
        return {"cor": "vermelho", "motivo": "Despesa cresce mais que receita e primário piora."}
    else:
        return {"cor": "amarelo", "motivo": "Sinais fiscais mistos no acumulado 12 meses."}
