def classificar_semaforo_mg(
    var_transferencias: float, ipca_12m: float, selic_atual: float
) -> dict[str, str]:
    """
    Semáforo Federativo MG (Risco Fiscal/Macro)
    Verde: Baixo risco
    Amarelo: Atenção
    Vermelho: Risco elevado
    """
    # Heurística:
    # Se IPCA 12m > 6% ou Selic > 12% -> Macro ruim (amarelo/vermelho)
    # Se Transferências reais < 0 -> Risco fiscal (vermelho/amarelo)

    risco_macro = 0
    if ipca_12m > 6.0:
        risco_macro += 1
    if selic_atual > 12.0:
        risco_macro += 1

    risco_transf = 0
    if var_transferencias < 0:
        risco_transf += 2
    elif var_transferencias < 2.0:
        risco_transf += 1

    score_total = risco_macro + risco_transf

    if score_total >= 3:
        return {
            "cor": "vermelho",
            "motivo": "Queda real de repasses em ambiente de juros/inflação altos.",
        }
    elif score_total >= 1:
        return {
            "cor": "amarelo",
            "motivo": "Atenção: desaceleração de repasses ou ambiente macro restritivo.",
        }
    else:
        return {
            "cor": "verde",
            "motivo": "Crescimento real de repasses em ambiente macro controlado.",
        }
