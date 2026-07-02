import pandas as pd


def gerar_nota_executiva_rtn(df_rtn: pd.DataFrame, is_real: bool, is_12m: bool) -> str:
    """Gera um texto executivo com base nos dados mais recentes do RTN."""
    if df_rtn.empty:
        return "Dados insuficientes para gerar análise."

    df = df_rtn.copy()
    data_ref = df["data"].max()
    mes_ref = data_ref.strftime("%m/%Y")

    # Pegar valores do último mês
    df_last = df[df["data"] == data_ref]

    try:
        rp = df_last[df_last["Serie"] == "Resultado Primário"]["valor"].values[0]
        rec = df_last[df_last["Serie"] == "Receita Líquida"]["valor"].values[0]
        des = df_last[df_last["Serie"] == "Despesa Total"]["valor"].values[0]
    except IndexError:
        return "Séries principais não encontradas no período mais recente."

    tipo_valor = "Reais (deflacionados)" if is_real else "Nominais"
    tipo_periodo = "Acumulado em 12 meses" if is_12m else "No mês"

    # Formatando números (supondo que vêm em milhões, passamos para bilhões para leitura mais limpa)
    # Se os dados reais do RTN já vêm em milhões:
    rp_bi = rp / 1000
    rec_bi = rec / 1000
    des_bi = des / 1000

    situacao = "Déficit" if rp < 0 else "Superávit"

    texto = f"**Síntese Executiva — Governo Central ({mes_ref})**\n\n"
    texto += f"No escopo do Governo Central, considerando valores {tipo_valor.lower()} na visão {tipo_periodo.lower()}, "
    texto += f"o Resultado Primário registrou um **{situacao} de R$ {abs(rp_bi):.2f} bilhões** no período referenciado. "
    texto += f"Isso é fruto de uma Receita Líquida de R$ {rec_bi:.2f} bi contraída por Despesas Totais de R$ {des_bi:.2f} bi. "

    return texto


def gerar_nota_executiva_mg(df_mg: pd.DataFrame, ipca_atual: float, selic_atual: float) -> str:
    """Gera texto para MG focado nas transferências e ambiente macro."""
    # Como as fontes estão distribuídas, faremos uma leitura descritiva baseada nos indicadores brutos.
    texto = "**Síntese Executiva — Ambiente Federativo de Minas Gerais**\n\n"

    texto += "A sustentabilidade fiscal do Tesouro Estadual de Minas Gerais é diretamente impactada pelas transferências da União "
    texto += "e pelas condições macroeconômicas vigentes. "
    texto += f"Atualmente, a taxa básica de juros (Selic) encontra-se em patamares de **{selic_atual:.2f}%** ao ano, "
    texto += f"com inflação (IPCA) pressionando os custos em **{ipca_atual:.2f}%**. "
    texto += "Este ambiente exige cautela na gestão de liquidez e monitoramento estrito das transferências constitucionais."

    return texto
