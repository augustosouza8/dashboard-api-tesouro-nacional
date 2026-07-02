from typing import Literal

import streamlit as st

from src.utils.config import COLOR_GRAY, COLOR_GREEN, COLOR_RED, COLOR_YELLOW


def metric_card(
    title: str,
    value: str,
    delta: str | None = None,
    delta_color: Literal["normal", "inverse", "off"] = "normal",
    help_text: str | None = None,
) -> None:
    """Renderiza um card de métrica padrão Streamlit."""
    st.metric(label=title, value=value, delta=delta, delta_color=delta_color, help=help_text)


def status_indicator(status_dict: dict[str, str], title: str = "Status") -> None:
    """
    Renderiza um semáforo visual baseado na cor.
    A cor pode ser: 'verde', 'amarelo', 'vermelho', ou 'cinza'
    """
    cor = status_dict.get("cor", "cinza").lower()
    motivo = status_dict.get("motivo", "")

    color_map = {
        "verde": COLOR_GREEN,
        "amarelo": COLOR_YELLOW,
        "vermelho": COLOR_RED,
        "cinza": COLOR_GRAY,
    }

    hex_color = color_map.get(cor, COLOR_GRAY)
    icon_map = {"verde": "🟢", "amarelo": "🟡", "vermelho": "🔴", "cinza": "⚪"}
    icon = icon_map.get(cor, "⚪")

    html = f"""
    <div style="
        border-radius: 8px;
        padding: 15px;
        margin-bottom: 20px;
        background-color: {hex_color}20;
        border-left: 5px solid {hex_color};
    ">
        <h4 style="margin-top: 0; color: {hex_color}; display: flex; align-items: center; gap: 8px;">
            {icon} {title}
        </h4>
        <p style="margin-bottom: 0;">{motivo}</p>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)
