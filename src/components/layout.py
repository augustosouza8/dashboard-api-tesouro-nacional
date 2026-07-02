from typing import Any

import streamlit as st


def setup_page() -> None:
    """Configurações iniciais da página Streamlit."""
    st.set_page_config(
        page_title="Radar Federativo MG",
        page_icon="🧭",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # CSS Customizado mínimo para manter o visual limpo
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        h1, h2, h3 {
            color: #1e3d59;
        }
        </style>
    """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> dict[str, Any]:
    """Renderiza a barra lateral e retorna as opções selecionadas."""
    with st.sidebar:
        st.image(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/f/f4/Brasão_de_Minas_Gerais.svg/800px-Brasão_de_Minas_Gerais.svg.png",
            width=100,
        )
        st.title("Radar Federativo")

        menu = st.radio(
            "Navegação",
            [
                "Radar RTN Brasil",
                "Qualidade do Gasto da União",
                "Radar Federativo MG",
                "Metodologia e Fontes",
            ],
        )

        st.divider()

        # Filtros Globais
        st.subheader("Filtros Globais")
        metrica = st.selectbox(
            "Visão dos Dados", ["Valores Nominais", "Valores Reais (Deflacionados IPCA)"]
        )

        acumulado = st.checkbox("Visão Acumulada 12 Meses", value=False)

        st.divider()
        st.caption("Inteligência Fiscal SEF/MG")

        return {
            "menu": menu,
            "is_real": metrica == "Valores Reais (Deflacionados IPCA)",
            "acumulado_12m": acumulado,
        }
