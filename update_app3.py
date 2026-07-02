import re

with open("app.py") as f:
    content = f.read()

# Add get_resultado_nominal, get_subsidios_agro, get_repasses_especificos to the api imports
content = content.replace(
    "from src.api.rtn import get_despesas_detalhes, get_investimentos, get_custeio_maquina, get_arrecadacao_tributos",
    "from src.api.rtn import get_despesas_detalhes, get_investimentos, get_custeio_maquina, get_arrecadacao_tributos, get_resultado_nominal, get_subsidios_agro, get_repasses_especificos",
)

# Add plot_cascata_resultado, plot_heatmap_temporal to the components imports
content = content.replace(
    "    plot_composicao_pie,",
    "    plot_composicao_pie,\n    plot_cascata_resultado,\n    plot_heatmap_temporal,",
)


# Add Cenário 1, 2, 3 and 4 code inside Radar RTN Brasil section
# We will inject this before "st.divider()" inside Radar RTN Brasil
cenarios_rtn = """
        st.divider()
        st.subheader("Cenários Fiscais de Risco Federativo")

        tab_pacto, tab_agro, tab_nominal, tab_repasses = st.tabs([
            "A Tesoura do Pacto Federativo",
            "Subsídios e Agronegócio",
            "O Verdadeiro Rombo (Nominal)",
            "Repasses Estratégicos (Além do FPE)"
        ])

        with tab_pacto:
            st.markdown("#### Arrecadação: Impostos Partilhados vs Contribuições Retidas")
            st.caption("Quando a União arrecada via COFINS/CSLL, não divide com MG. Quando arrecada IR/IPI, divide via FPE.")
            with st.spinner("Analisando arrecadação federal..."):
                df_arrec = get_arrecadacao_tributos(is_real)
            if not df_arrec.empty:
                # Criar índice base 100
                df_arrec_plot = df_arrec[df_arrec["data"].dt.year >= ano_corte].copy()

                # Agrupar: IR+IPI (Partilhado) vs COFINS+CSLL (Retido)
                partilhado = ["Imposto de Renda", "IPI"]
                retido = ["Cofins", "CSLL"]

                df_arrec_plot["Tipo"] = df_arrec_plot["Serie"].apply(lambda x: "Impostos Partilhados (IR/IPI)" if x in partilhado else "Contribuições da União (COFINS/CSLL)")
                df_grp = df_arrec_plot.groupby(["data", "Tipo"])["valor"].sum().reset_index()

                # Calcular Base 100
                primeiro_mes = df_grp["data"].min()
                baselines = df_grp[df_grp["data"] == primeiro_mes].set_index("Tipo")["valor"].to_dict()

                df_grp["Indice (Base 100)"] = df_grp.apply(lambda row: (row["valor"] / baselines.get(row["Tipo"], 1)) * 100, axis=1)

                fig_pacto = plot_linha_temporal(df_grp, "data", "Indice (Base 100)", "Evolução da Arrecadação Federal (Índice Base=100)", color="Tipo", is_currency=False)
                st.plotly_chart(fig_pacto, use_container_width=True)

        with tab_agro:
            st.markdown("#### Subsídios Federais ao Agronegócio e Economia")
            st.caption("Aperto no crédito rural federal pode impactar o crescimento do PIB mineiro no próximo semestre.")
            with st.spinner("Analisando subsídios..."):
                df_agro = get_subsidios_agro(is_real)
            if not df_agro.empty:
                df_agro_plot = df_agro[df_agro["data"].dt.year >= ano_corte].copy()

                # Vamos agrupar por ano
                df_agro_ano = df_agro_plot.copy()
                df_agro_ano["ano"] = df_agro_ano["data"].dt.year
                df_agro_ano_sum = df_agro_ano.groupby(["ano", "Serie"])["valor"].sum().reset_index()

                fig_agro = plot_barras_agrupadas(df_agro_ano_sum, "ano", "valor", "Serie", "Injeção de Subsídios Federais por Ano")
                st.plotly_chart(fig_agro, use_container_width=True)

        with tab_nominal:
            st.markdown("#### O Custo da Dívida e o Resultado Nominal")
            st.caption("O déficit primário não conta a história toda. Os juros da dívida em ambiente de Selic alta devoram o caixa da União.")
            with st.spinner("Analisando resultado nominal..."):
                df_nom = get_resultado_nominal(is_real)
            if not df_nom.empty:
                df_nom_plot = df_nom[df_nom["data"].dt.year >= ano_corte].copy()

                # Pegar o último ano completo (últimos 12 meses)
                df_ult_12m = df_nom_plot.groupby("Serie").tail(12).groupby("Serie")["valor"].sum().to_dict()

                # Precisamos de receita liquida e despesa total dos últimos 12 meses para montar a cascata completa
                rec_12m = df_rtn_plot[df_rtn_plot["Serie"] == "Receita Líquida"].tail(12)["valor"].sum()
                des_12m = df_rtn_plot[df_rtn_plot["Serie"] == "Despesa Total"].tail(12)["valor"].sum()
                juros_12m = df_ult_12m.get("Juros Nominais", 0)

                fig_cascata = plot_cascata_resultado(rec_12m, des_12m, juros_12m, is_real)
                st.plotly_chart(fig_cascata, use_container_width=True)

        with tab_repasses:
            st.markdown("#### Monitoramento de Repasses Específicos (Naturais e Educação)")
            st.caption("Visão termográfica da entrada de recursos vinculados e Royalties federais (R$ Milhões).")
            with st.spinner("Mapeando repasses..."):
                df_repasses = get_repasses_especificos(is_real)
            if not df_repasses.empty:
                df_rep_plot = df_repasses[df_repasses["data"].dt.year >= ano_corte].copy()
                fig_heat = plot_heatmap_temporal(df_rep_plot, "data", "Serie", "valor", "Volume de Repasses Específicos")
                st.plotly_chart(fig_heat, use_container_width=True)

"""

content = re.sub(r"(        st\.divider\(\)\n\n        # Gráficos)", cenarios_rtn + r"\1", content)

with open("app.py", "w") as f:
    f.write(content)
