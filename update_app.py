import re

with open("app.py") as f:
    content = f.read()

# Fix imports in app.py to include new API functions and charts
content = content.replace(
    "from src.api import (",
    "from src.api.rtn import get_despesas_detalhes, get_investimentos, get_custeio_maquina, get_arrecadacao_tributos\nfrom src.api import (",
)

content = content.replace(
    "plot_linha_temporal,", "plot_linha_temporal,\n    plot_area_empilhada,\n    plot_dispersao,"
)

# Insert the "Qualidade do Gasto da União" block before "Radar Federativo MG"
qualidade_gasto_block = """
elif menu == "Qualidade do Gasto da União":
    st.title("Qualidade do Gasto da União")
    st.subheader("Análise Detalhada das Despesas, Investimentos e Custeio Federal")

    tab1, tab2, tab3 = st.tabs(["Composição da Despesa", "Investimentos (Tema 13)", "Máquina Pública (Tema 20)"])

    with tab1:
        st.markdown("#### 1. Rigidez Orçamentária e Despesas Obrigatórias")
        with st.spinner("Carregando detalhes de despesas..."):
            df_desp = get_despesas_detalhes(is_real)

        if not df_desp.empty:
            df_desp_plot = df_desp[df_desp["data"].dt.year >= datetime.datetime.now().year - 4]
            fig_area = plot_area_empilhada(
                df_desp_plot, "data", "valor", "Serie",
                "Evolução das Principais Despesas Federais" + (" (Reais)" if is_real else " (Nominais)")
            )
            st.plotly_chart(fig_area, use_container_width=True)

            # Pizza do último mês
            ultimo_mes = df_desp["data"].max()
            df_pizza = df_desp[df_desp["data"] == ultimo_mes]
            fig_pizza = plot_composicao_pie(df_pizza, "Serie", "valor", f"Composição no último mês apurado ({ultimo_mes.strftime('%m/%Y')})")
            st.plotly_chart(fig_pizza, use_container_width=True)
        else:
            st.warning("Dados de detalhamento de despesas não disponíveis.")

    with tab2:
        st.markdown("#### 2. Investimentos do Governo Federal (GND 4)")
        with st.spinner("Carregando investimentos por função..."):
            df_inv = get_investimentos(is_real)

        if not df_inv.empty:
            df_inv_plot = df_inv[df_inv["data"].dt.year >= datetime.datetime.now().year - 4]

            # Filtro por função
            funcoes = df_inv_plot["Serie"].unique()
            funcao_sel = st.selectbox("Selecione a Função Orçamentária:", funcoes, index=0 if "Transporte" not in funcoes else list(funcoes).index("Transporte"))

            df_inv_filtrado = df_inv_plot[df_inv_plot["Serie"] == funcao_sel]
            fig_inv = plot_linha_temporal(
                df_inv_filtrado, "data", "valor", f"Investimentos em {funcao_sel}", color="Serie"
            )
            st.plotly_chart(fig_inv, use_container_width=True)

            # Top 5 Investimentos no ano atual
            ano_atual_inv = df_inv_plot["data"].dt.year.max()
            df_inv_ano = df_inv_plot[df_inv_plot["data"].dt.year == ano_atual_inv]
            df_top_inv = df_inv_ano.groupby("Serie")["valor"].sum().reset_index().sort_values("valor", ascending=False).head(5)
            fig_top_inv = plot_barras_agrupadas(df_top_inv, "Serie", "valor", "Serie", f"Top 5 Áreas de Investimento em {ano_atual_inv}")
            st.plotly_chart(fig_top_inv, use_container_width=True)
        else:
            st.warning("Dados de investimentos não disponíveis.")

    with tab3:
        st.markdown("#### 3. Custeio da Máquina Pública (Tema 20)")
        with st.spinner("Carregando custeio da máquina..."):
            df_custeio = get_custeio_maquina(is_real)

        if not df_custeio.empty:
            df_cust_plot = df_custeio[df_custeio["data"].dt.year >= datetime.datetime.now().year - 4]

            # Multiselect para itens de custeio
            itens = df_cust_plot["Serie"].unique()
            itens_sel = st.multiselect("Selecione os itens de custeio:", itens, default=list(itens)[:3])

            if itens_sel:
                df_cust_filtrado = df_cust_plot[df_cust_plot["Serie"].isin(itens_sel)]
                fig_cust = plot_linha_temporal(
                    df_cust_filtrado, "data", "valor", "Evolução do Custeio Administrativo", color="Serie"
                )
                st.plotly_chart(fig_cust, use_container_width=True)
        else:
            st.warning("Dados de custeio não disponíveis.")
"""

content = content.replace(
    'elif menu == "Radar Federativo MG":',
    qualidade_gasto_block + '\nelif menu == "Radar Federativo MG":',
)

# Add the scatter plot code inside the Radar Federativo MG block
scatter_block = """
        # Correlação: Arrecadação Federal x Transferências
        st.divider()
        st.subheader("Sensibilidade Federativa: Arrecadação União vs Repasses MG")
        st.caption("Correlação entre a arrecadação nacional dos principais tributos e as transferências para Minas Gerais.")

        with st.spinner("Carregando arrecadação federal..."):
            df_arrec = get_arrecadacao_tributos(is_real)

        if not df_arrec.empty and not df_transf_mg.empty:
            # Pegar a arrecadação de IPI e IR do governo federal
            df_arrec_sum = df_arrec[df_arrec["Serie"].isin(["Imposto de Renda", "IPI"])].groupby("data")["valor"].sum().reset_index()
            df_arrec_sum.rename(columns={"valor": "Arrecadação IR + IPI (BR)"}, inplace=True)

            # Converter transferências do SICONFI (bimestral) para mensal/bimestral e cruzar
            # Como SICONFI tem 'ano' e 'bimestre', vamos agregar arrecadação por ano para simplificar cruzamento
            df_arrec_sum["ano"] = df_arrec_sum["data"].dt.year
            df_arrec_ano = df_arrec_sum.groupby("ano")["Arrecadação IR + IPI (BR)"].sum().reset_index()

            df_transf_ano = df_transf_mg.groupby("ano")["valor"].sum().reset_index()
            df_transf_ano.rename(columns={"valor": "Transferências Recebidas (MG)"}, inplace=True)

            df_cruzamento = pd.merge(df_arrec_ano, df_transf_ano, on="ano", how="inner")

            if len(df_cruzamento) >= 2:
                fig_scatter = plot_dispersao(
                    df_cruzamento,
                    x="Arrecadação IR + IPI (BR)",
                    y="Transferências Recebidas (MG)",
                    title="Correlação: Arrecadação (IR/IPI) x Transferências MG por Ano"
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
            else:
                st.info("Série temporal insuficiente para calcular correlação ano a ano.")
"""

content = content.replace(
    'st.dataframe(\n            df_transf_mg[["ano", "bimestre", "conta", "valor"]]',
    'st.dataframe(\n            df_transf_mg[["ano", "bimestre", "conta", "valor"]]',
)

# We will just append the scatter block after the dataframe in MG
content = re.sub(
    r"(st\.dataframe\([\s\S]*?width=True,\n        \))", r"\1\n" + scatter_block, content
)

with open("app.py", "w") as f:
    f.write(content)
