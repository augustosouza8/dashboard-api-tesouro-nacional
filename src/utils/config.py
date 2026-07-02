# Mapeamento de Estados
UF_CODIGOS = {
    11: "RO",
    12: "AC",
    13: "AM",
    14: "RR",
    15: "PA",
    16: "AP",
    17: "TO",
    21: "MA",
    22: "PI",
    23: "CE",
    24: "RN",
    25: "PB",
    26: "PE",
    27: "AL",
    28: "SE",
    29: "BA",
    31: "MG",
    32: "ES",
    33: "RJ",
    35: "SP",
    41: "PR",
    42: "SC",
    43: "RS",
    50: "MS",
    51: "MT",
    52: "GO",
    53: "DF",
}

UF_NOMES = {
    11: "Rondônia",
    12: "Acre",
    13: "Amazonas",
    14: "Roraima",
    15: "Pará",
    16: "Amapá",
    17: "Tocantins",
    21: "Maranhão",
    22: "Piauí",
    23: "Ceará",
    24: "Rio Grande do Norte",
    25: "Paraíba",
    26: "Pernambuco",
    27: "Alagoas",
    28: "Sergipe",
    29: "Bahia",
    31: "Minas Gerais",
    32: "Espírito Santo",
    33: "Rio de Janeiro",
    35: "São Paulo",
    41: "Paraná",
    42: "Santa Catarina",
    43: "Rio Grande do Sul",
    50: "Mato Grosso do Sul",
    51: "Mato Grosso",
    52: "Goiás",
    53: "Distrito Federal",
}

# Código de MG
COD_MG = 31

# URLs Base
SICONFI_BASE_URL = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt"
BCB_SGS_BASE_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{}/dados"
IBGE_AGREGADOS_BASE_URL = "https://servicodados.ibge.gov.br/api/v3/agregados"

# Fallbacks e Datasets Abertos (CKAN)
RTN_FALLBACK_URL = (
    "http://sisweb.tesouro.gov.br/apex/cosis/thot/link/rtn/serie-historica?conteudo=cdn"
)
# Vamos usar o SICONFI para transferências caso falhe o acesso ao histórico manual do CKAN,
# mas mapeamos a busca caso implementemos a extração dos CSVs mensais do CKAN no futuro.

# Códigos SGS Importantes
SGS_IPCA_MENSAL = 433
SGS_SELIC_ACUMULADA = 4390  # Taxa de juros - Selic acumulada no mês %

# Mapeamento de Cores para Semáforo
COLOR_GREEN = "#28a745"
COLOR_YELLOW = "#ffc107"
COLOR_RED = "#dc3545"
COLOR_GRAY = "#6c757d"
