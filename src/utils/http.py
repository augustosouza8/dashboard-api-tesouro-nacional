import logging
from typing import Any

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

# Configurar logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# User-Agent para requisições a órgãos públicos
HEADERS: dict[str, str] = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
}


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10),
    retry=retry_if_exception_type((requests.exceptions.RequestException, ValueError)),
    reraise=True,
)
def request_json(
    url: str, params: dict[str, Any] | None = None, timeout: int = 15
) -> dict[str, Any] | list[Any]:
    """
    Faz uma requisição HTTP GET esperando um JSON, com retries e tratamento de erro.
    """
    try:
        logger.info(f"Requisitando URL: {url} | Params: {params}")
        response = requests.get(url, params=params, headers=HEADERS, timeout=timeout)
        response.raise_for_status()

        # O SICONFI pode retornar 200 OK mas o body vir vazio em algumas falhas
        if not response.content:
            raise ValueError("Resposta vazia da API.")

        return response.json()  # type: ignore

    except requests.exceptions.HTTPError as e:
        status_code = getattr(e.response, "status_code", "Unknown")
        text = getattr(e.response, "text", "No text")
        logger.error(f"Erro HTTP {status_code} na URL {url}: {text}")
        raise
    except requests.exceptions.RequestException as e:
        logger.error(f"Erro de conexão na URL {url}: {e}")
        raise
    except ValueError as e:
        logger.error(f"Erro ao processar JSON da URL {url}: {e}")
        raise


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=2, min=4, max=15),
    retry=retry_if_exception_type(requests.exceptions.RequestException),
    reraise=True,
)
def download_file(url: str, dest_path: str, timeout: int = 30) -> str:
    """
    Baixa um arquivo da internet com retries.
    """
    try:
        logger.info(f"Baixando arquivo: {url}")
        # A URL do fallback (sisweb) costuma dar 405 se tentar GET normal dependendo dos headers,
        # mas aceita GET bem formado ou redireciona.
        # Vamos seguir os redirecionamentos.
        response = requests.get(url, headers=HEADERS, timeout=timeout, stream=True)
        response.raise_for_status()

        with open(dest_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)

        logger.info(f"Arquivo salvo em: {dest_path}")
        return dest_path
    except Exception as e:
        logger.error(f"Erro ao baixar arquivo {url}: {e}")
        raise
