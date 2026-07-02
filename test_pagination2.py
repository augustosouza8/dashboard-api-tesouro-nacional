import requests

url = "https://apiapex.tesouro.gov.br/aria/v1/series-temporais/custom/resultado-fiscal"
for tema in [13, 20]:
    params = {"tema": tema, "data_inicio": "01/2022", "pageSize": 10000}
    r = requests.get(url, params=params)
    data = r.json()
    print(f"Tema {tema} - Registros:", len(data.get("registros", [])))
