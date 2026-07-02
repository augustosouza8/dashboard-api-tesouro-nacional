import os

import pandas as pd
import streamlit as st

# Diretório base de cache local
CACHE_DIR = os.path.join("data", "cache")


def ensure_cache_dir() -> None:
    """Garante que o diretório de cache exista."""
    if not os.path.exists(CACHE_DIR):
        os.makedirs(CACHE_DIR)


def get_cache_path(filename: str) -> str:
    """Retorna o caminho completo para um arquivo de cache."""
    ensure_cache_dir()
    return os.path.join(CACHE_DIR, filename)


def save_cache_parquet(df: pd.DataFrame, filename: str) -> None:
    """Salva um DataFrame no cache local em formato Parquet."""
    try:
        path = get_cache_path(filename)
        df.to_parquet(path, index=False)
    except Exception as e:
        st.warning(f"Não foi possível salvar cache local para {filename}: {e}")


def load_cache_parquet(filename: str) -> pd.DataFrame | None:
    """Carrega um DataFrame do cache local, se existir."""
    path = get_cache_path(filename)
    if os.path.exists(path):
        try:
            return pd.read_parquet(path)
        except Exception as e:
            st.warning(f"Erro ao ler cache de {filename}: {e}")
            return None
    return None


def clear_local_cache() -> None:
    """Limpa os arquivos do diretório de cache."""
    if os.path.exists(CACHE_DIR):
        for file in os.listdir(CACHE_DIR):
            if file.endswith(".parquet") or file.endswith(".csv"):
                try:
                    os.remove(os.path.join(CACHE_DIR, file))
                except Exception:
                    pass
