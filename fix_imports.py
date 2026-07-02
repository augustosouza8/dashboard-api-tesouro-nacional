import re

with open("app.py") as f:
    content = f.read()

# Add missing imports to the get_arrecadacao_tributos import block
content = content.replace(
    "from src.api.rtn import get_despesas_detalhes, get_investimentos, get_custeio_maquina, get_arrecadacao_tributos",
    "from src.api.rtn import get_despesas_detalhes, get_investimentos, get_custeio_maquina, get_arrecadacao_tributos, get_resultado_nominal, get_subsidios_agro, get_repasses_especificos",
)

# And because my previous replace might have failed if it had multiple lines, let's just do it dynamically:
content = re.sub(
    r"from src\.api\.rtn import (.*?)\n",
    r"from src.api.rtn import get_despesas_detalhes, get_investimentos, get_custeio_maquina, get_arrecadacao_tributos, get_resultado_nominal, get_subsidios_agro, get_repasses_especificos\n",
    content,
)

with open("app.py", "w") as f:
    f.write(content)
