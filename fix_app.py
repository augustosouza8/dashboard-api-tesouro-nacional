import re

with open("app.py") as f:
    content = f.read()

# Fix the duplicate imports issue that failed formatting
correct_imports = """import datetime

import pandas as pd
import streamlit as st

from src.api import (
    get_ipca,
    get_rtn_historico,
    get_selic,
    get_transferencias_constitucionais_mg,
)
from src.api.rtn import (
    get_arrecadacao_tributos,
    get_custeio_maquina,
    get_despesas_detalhes,
    get_investimentos,
    get_resultado_nominal,
    get_subsidios_agro,
    get_repasses_especificos,
)
from src.components import (
    gerar_nota_executiva_mg,
    gerar_nota_executiva_rtn,
    metric_card,
    plot_area_empilhada,
    plot_barras_agrupadas,
    plot_cascata_resultado,
    plot_composicao_pie,
    plot_dispersao,
    plot_heatmap_temporal,
    plot_linha_temporal,
    render_sidebar,
    setup_page,
    status_indicator,
)
from src.transform.deflators import aplicar_deflator_ipca
from src.transform.federative_metrics import classificar_semaforo_mg
from src.transform.fiscal_metrics import calcular_acumulado_12m, classificar_semaforo_federal"""

content = re.sub(
    r"import datetime\n.*?from src\.transform\.fiscal_metrics import calcular_acumulado_12m, classificar_semaforo_federal",
    correct_imports,
    content,
    flags=re.DOTALL,
)

with open("app.py", "w") as f:
    f.write(content)
