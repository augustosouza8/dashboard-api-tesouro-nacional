import requests

url = "https://apiapex.tesouro.gov.br/aria/v1/series-temporais/custom/resultado-fiscal"
params = {"tema": 10, "data_inicio": "01/2024", "pageSize": 10000}
r = requests.get(url, params=params)
data = r.json()
print("Registros:", len(data.get("registros", [])))
print("PageSize:", data.get("pageSize"))
print("Status:", data.get("status"))
