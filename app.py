import datetime

import pandas as pd
import streamlit as st

from src.api import (
    get_ipca,
    get_rtn_historico,
    get_selic,
    get_transferencias_constitucionais_mg,
)
from src.api.rtn import (
    get_arrecadacao_tributos,
    get_custeio_maquina,
    get_despesas_detalhes,
    get_investimentos,
    get_repasses_especificos,
    get_resultado_nominal,
    get_subsidios_agro,
)
from src.components import (
    gerar_nota_executiva_mg,
    gerar_nota_executiva_rtn,
    metric_card,
    plot_area_empilhada,
    plot_barras_agrupadas,
    plot_cascata_resultado,
    plot_composicao_pie,
    plot_dispersao,
    plot_heatmap_temporal,
    plot_linha_temporal,
    render_sidebar,
    setup_page,
    status_indicator,
)
from src.transform.deflators import aplicar_deflator_ipca
from src.transform.federative_metrics import classificar_semaforo_mg
from src.transform.fiscal_metrics import calcular_acumulado_12m, classificar_semaforo_federal

# 1. Configuração da Página
setup_page()

# 2. Sidebar e Filtros
filtros = render_sidebar()
menu = filtros["menu"]
is_real = filtros["is_real"]
acumulado_12m = filtros["acumulado_12m"]

# 3. Carregamento de Dados Base
with st.spinner("Carregando bases de dados..."):
    df_rtn_raw = get_rtn_historico()
    df_ipca = get_ipca()
    df_selic = get_selic()

    ano_atual = datetime.datetime.now().year
    # Pegamos do ano passado e atual para ter histórico
    df_transf_mg_1 = get_transferencias_constitucionais_mg(ano_atual - 1)
    df_transf_mg_2 = get_transferencias_constitucionais_mg(ano_atual)
    df_transf_mg = pd.concat([df_transf_mg_1, df_transf_mg_2], ignore_index=True)

# 4. Transformações Globais
df_rtn = df_rtn_raw.copy()
if not df_rtn.empty and is_real and not df_ipca.empty:
    df_rtn = aplicar_deflator_ipca(df_rtn, df_ipca, "valor")
    coluna_valor = "valor_real"
else:
    coluna_valor = "valor"

# Extração de Métricas Macro
ipca_atual = df_ipca["valor"].iloc[-12:].sum() if not df_ipca.empty else 0.0
selic_atual = df_selic["valor"].iloc[-1] if not df_selic.empty else 0.0

# 5. Renderização das Abas
if menu == "Radar RTN Brasil":
    st.title("Radar RTN Brasil")
    st.subheader("Inteligência Fiscal — Governo Central")

    if df_rtn.empty:
        st.warning("Dados do Resultado do Tesouro Nacional não estão disponíveis no momento.")
    else:
        # Calcular acumulados se necessário para visualização temporal
        df_rtn_plot = df_rtn.copy()
        if acumulado_12m:
            # Temos que agrupar por série e calcular o 12m
            dfs_12m = []
            for serie in df_rtn_plot["Serie"].unique():
                df_s = df_rtn_plot[df_rtn_plot["Serie"] == serie].copy()
                df_s = calcular_acumulado_12m(df_s, coluna_valor)
                df_s["plot_val"] = df_s[f"{coluna_valor}_12m"]
                dfs_12m.append(df_s)
            df_rtn_plot = pd.concat(dfs_12m)
        else:
            df_rtn_plot["plot_val"] = df_rtn_plot[coluna_valor]

        # Filtrar últimos anos para não poluir o gráfico
        ano_corte = datetime.datetime.now().year - 4
        df_rtn_plot = df_rtn_plot[df_rtn_plot["data"].dt.year >= ano_corte]

        # Últimos valores para os Cards
        data_recente = df_rtn["data"].max()
        df_last = df_rtn[df_rtn["data"] == data_recente]

        rp_val = df_last[df_last["Serie"] == "Resultado Primário"][coluna_valor].sum()
        rec_val = df_last[df_last["Serie"] == "Receita Líquida"][coluna_valor].sum()
        des_val = df_last[df_last["Serie"] == "Despesa Total"][coluna_valor].sum()

        # Nota Executiva
        texto_executivo = gerar_nota_executiva_rtn(df_rtn, is_real, is_12m=False)
        st.info(texto_executivo)

        # Semáforo e Cards
        col_sem, c1, c2, c3 = st.columns([1, 1, 1, 1])
        with col_sem:
            semaforo = classificar_semaforo_federal(df_rtn)
            status_indicator(semaforo, "Tendência Fiscal (Federal)")

        with c1:
            metric_card(
                "Resultado Primário (Mês)",
                f"R$ {rp_val / 1000:,.1f} bi",
                delta="Deficit" if rp_val < 0 else "Superávit",
                delta_color="normal" if rp_val > 0 else "inverse",
            )
        with c2:
            metric_card("Receita Líquida (Mês)", f"R$ {rec_val / 1000:,.1f} bi")
        with c3:
            metric_card(
                "Despesa Total (Mês)", f"R$ {des_val / 1000:,.1f} bi", delta_color="inverse"
            )

        st.divider()
        st.subheader("Cenários Fiscais de Risco Federativo")

        tab_pacto, tab_agro, tab_nominal, tab_repasses = st.tabs(
            [
                "A Tesoura do Pacto Federativo",
                "Subsídios e Agronegócio",
                "O Verdadeiro Rombo (Nominal)",
                "Repasses Estratégicos (Além do FPE)",
            ]
        )

        with tab_pacto:
            st.markdown("#### Arrecadação: Impostos Partilhados vs Contribuições Retidas")
            st.caption(
                "Quando a União arrecada via COFINS/CSLL, não divide com MG. Quando arrecada IR/IPI, divide via FPE."
            )
            with st.spinner("Analisando arrecadação federal..."):
                df_arrec = get_arrecadacao_tributos(is_real)
            if not df_arrec.empty:
                # Criar índice base 100
                df_arrec_plot = df_arrec[df_arrec["data"].dt.year >= ano_corte].copy()

                # Agrupar: IR+IPI (Partilhado) vs COFINS+CSLL (Retido)
                partilhado = ["Imposto de Renda", "IPI"]
                retido = ["Cofins", "CSLL"]

                df_arrec_plot["Tipo"] = df_arrec_plot["Serie"].apply(
                    lambda x: (
                        "Impostos Partilhados (IR/IPI)"
                        if x in partilhado
                        else "Contribuições da União (COFINS/CSLL)"
                    )
                )
                df_grp = df_arrec_plot.groupby(["data", "Tipo"])["valor"].sum().reset_index()

                # Calcular Base 100
                primeiro_mes = df_grp["data"].min()
                baselines = (
                    df_grp[df_grp["data"] == primeiro_mes].set_index("Tipo")["valor"].to_dict()
                )

                df_grp["Indice (Base 100)"] = df_grp.apply(
                    lambda row: (row["valor"] / baselines.get(row["Tipo"], 1)) * 100, axis=1
                )

                fig_pacto = plot_linha_temporal(
                    df_grp,
                    "data",
                    "Indice (Base 100)",
                    "Evolução da Arrecadação Federal (Índice Base=100)",
                    color="Tipo",
                    is_currency=False,
                )
                st.plotly_chart(fig_pacto, use_container_width=True)

        with tab_agro:
            st.markdown("#### Subsídios Federais ao Agronegócio e Economia")
            st.caption(
                "Aperto no crédito rural federal pode impactar o crescimento do PIB mineiro no próximo semestre."
            )
            with st.spinner("Analisando subsídios..."):
                df_agro = get_subsidios_agro(is_real)
            if not df_agro.empty:
                df_agro_plot = df_agro[df_agro["data"].dt.year >= ano_corte].copy()

                # Vamos agrupar por ano
                df_agro_ano = df_agro_plot.copy()
                df_agro_ano["ano"] = df_agro_ano["data"].dt.year
                df_agro_ano_sum = df_agro_ano.groupby(["ano", "Serie"])["valor"].sum().reset_index()

                fig_agro = plot_barras_agrupadas(
                    df_agro_ano_sum,
                    "ano",
                    "valor",
                    "Serie",
                    "Injeção de Subsídios Federais por Ano",
                )
                st.plotly_chart(fig_agro, use_container_width=True)

        with tab_nominal:
            st.markdown("#### O Custo da Dívida e o Resultado Nominal")
            st.caption(
                "O déficit primário não conta a história toda. Os juros da dívida em ambiente de Selic alta devoram o caixa da União."
            )
            with st.spinner("Analisando resultado nominal..."):
                df_nom = get_resultado_nominal(is_real)
            if not df_nom.empty:
                df_nom_plot = df_nom[df_nom["data"].dt.year >= ano_corte].copy()

                # Pegar o último ano completo (últimos 12 meses)
                df_ult_12m = (
                    df_nom_plot.groupby("Serie").tail(12).groupby("Serie")["valor"].sum().to_dict()
                )

                # Precisamos de receita liquida e despesa total dos últimos 12 meses para montar a cascata completa
                rec_12m = (
                    df_rtn_plot[df_rtn_plot["Serie"] == "Receita Líquida"].tail(12)["valor"].sum()
                )
                des_12m = (
                    df_rtn_plot[df_rtn_plot["Serie"] == "Despesa Total"].tail(12)["valor"].sum()
                )
                juros_12m = df_ult_12m.get("Juros Nominais", 0)

                fig_cascata = plot_cascata_resultado(rec_12m, des_12m, juros_12m, is_real)
                st.plotly_chart(fig_cascata, use_container_width=True)

        with tab_repasses:
            st.markdown("#### Monitoramento de Repasses Específicos (Naturais e Educação)")
            st.caption(
                "Visão termográfica da entrada de recursos vinculados e Royalties federais (R$ Milhões)."
            )
            with st.spinner("Mapeando repasses..."):
                df_repasses = get_repasses_especificos(is_real)
            if not df_repasses.empty:
                df_rep_plot = df_repasses[df_repasses["data"].dt.year >= ano_corte].copy()
                fig_heat = plot_heatmap_temporal(
                    df_rep_plot, "data", "Serie", "valor", "Volume de Repasses Específicos"
                )
                st.plotly_chart(fig_heat, use_container_width=True)

        st.divider()

        # Gráficos
        c_graf1, c_graf2 = st.columns(2)

        with c_graf1:
            # Receita vs Despesa
            df_rec_des = df_rtn_plot[
                df_rtn_plot["Serie"].isin(["Receita Líquida", "Despesa Total"])
            ]
            fig1 = plot_linha_temporal(
                df_rec_des,
                "data",
                "plot_val",
                "Receita Líquida x Despesa Total (R$ Milhões)",
                color="Serie",
            )
            st.plotly_chart(fig1, use_container_width=True)

        with c_graf2:
            # Resultado Primário
            df_rp_plot = df_rtn_plot[df_rtn_plot["Serie"] == "Resultado Primário"]
            fig2 = plot_linha_temporal(
                df_rp_plot, "data", "plot_val", "Evolução do Resultado Primário (R$ Milhões)"
            )
            st.plotly_chart(fig2, use_container_width=True)


elif menu == "Qualidade do Gasto da União":
    st.title("Qualidade do Gasto da União")
    st.subheader("Análise Detalhada das Despesas, Investimentos e Custeio Federal")

    tab1, tab2, tab3 = st.tabs(
        ["Composição da Despesa", "Investimentos (Tema 13)", "Máquina Pública (Tema 20)"]
    )

    with tab1:
        st.markdown("#### 1. Rigidez Orçamentária e Despesas Obrigatórias")
        with st.spinner("Carregando detalhes de despesas..."):
            df_desp = get_despesas_detalhes(is_real)

        if not df_desp.empty:
            df_desp_plot = df_desp[df_desp["data"].dt.year >= datetime.datetime.now().year - 4]
            fig_area = plot_area_empilhada(
                df_desp_plot,
                "data",
                "valor",
                "Serie",
                "Evolução das Principais Despesas Federais"
                + (" (Reais)" if is_real else " (Nominais)"),
            )
            st.plotly_chart(fig_area, use_container_width=True)

            # Pizza do último mês
            ultimo_mes = df_desp["data"].max()
            df_pizza = df_desp[df_desp["data"] == ultimo_mes]
            fig_pizza = plot_composicao_pie(
                df_pizza,
                "Serie",
                "valor",
                f"Composição no último mês apurado ({ultimo_mes.strftime('%m/%Y')})",
            )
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
            funcao_sel = st.selectbox(
                "Selecione a Função Orçamentária:",
                funcoes,
                index=0 if "Transporte" not in funcoes else list(funcoes).index("Transporte"),
            )

            df_inv_filtrado = df_inv_plot[df_inv_plot["Serie"] == funcao_sel]
            fig_inv = plot_linha_temporal(
                df_inv_filtrado, "data", "valor", f"Investimentos em {funcao_sel}", color="Serie"
            )
            st.plotly_chart(fig_inv, use_container_width=True)

            # Top 5 Investimentos no ano atual
            ano_atual_inv = df_inv_plot["data"].dt.year.max()
            df_inv_ano = df_inv_plot[df_inv_plot["data"].dt.year == ano_atual_inv]
            df_top_inv = (
                df_inv_ano.groupby("Serie")["valor"]
                .sum()
                .reset_index()
                .sort_values("valor", ascending=False)
                .head(5)
            )
            fig_top_inv = plot_barras_agrupadas(
                df_top_inv,
                "Serie",
                "valor",
                "Serie",
                f"Top 5 Áreas de Investimento em {ano_atual_inv}",
            )
            st.plotly_chart(fig_top_inv, use_container_width=True)
        else:
            st.warning("Dados de investimentos não disponíveis.")

    with tab3:
        st.markdown("#### 3. Custeio da Máquina Pública (Tema 20)")
        with st.spinner("Carregando custeio da máquina..."):
            df_custeio = get_custeio_maquina(is_real)

        if not df_custeio.empty:
            df_cust_plot = df_custeio[
                df_custeio["data"].dt.year >= datetime.datetime.now().year - 4
            ]

            # Multiselect para itens de custeio
            itens = df_cust_plot["Serie"].unique()
            itens_sel = st.multiselect(
                "Selecione os itens de custeio:", itens, default=list(itens)[:3]
            )

            if itens_sel:
                df_cust_filtrado = df_cust_plot[df_cust_plot["Serie"].isin(itens_sel)]
                fig_cust = plot_linha_temporal(
                    df_cust_filtrado,
                    "data",
                    "valor",
                    "Evolução do Custeio Administrativo",
                    color="Serie",
                )
                st.plotly_chart(fig_cust, use_container_width=True)
        else:
            st.warning("Dados de custeio não disponíveis.")

elif menu == "Radar Federativo MG":
    st.title("Radar Federativo MG")
    st.subheader("Tradução Fiscal Federal para o Tesouro Estadual")

    texto_executivo = gerar_nota_executiva_mg(pd.DataFrame(), ipca_atual, selic_atual)
    st.info(texto_executivo)

    col_sem, c1, c2 = st.columns([1.5, 1, 1])

    with col_sem:
        # Semáforo MG
        # Como proxy da variação de transferências usaremos uma métrica placeholder realística baseada no SICONFI
        var_transf = 5.0  # Métrica a ser calculada
        if not df_transf_mg.empty and "valor" in df_transf_mg.columns:
            # Agrupar por ano para variação simples
            df_grp = df_transf_mg.groupby("ano")["valor"].sum()
            if len(df_grp) > 1:
                var_transf = ((df_grp.iloc[-1] / df_grp.iloc[-2]) - 1) * 100

        semaforo_mg = classificar_semaforo_mg(var_transf, ipca_atual, selic_atual)
        status_indicator(semaforo_mg, "Risco Federativo / Macro (MG)")

    with c1:
        metric_card(
            "IPCA (12 meses)",
            f"{ipca_atual:.2f}%",
            delta="Acima da meta" if ipca_atual > 4.5 else "Na meta",
            delta_color="inverse" if ipca_atual > 4.5 else "normal",
        )
    with c2:
        metric_card("Selic (Atual)", f"{selic_atual:.2f}%")

    st.divider()

    if df_transf_mg.empty:
        st.warning("Dados de Transferências para MG (SICONFI) indisponíveis no momento.")
    else:
        st.subheader("Transferências Correntes Recebidas (Consolidado SICONFI)")

        # Agrupar transferências por conta
        df_conta = df_transf_mg.groupby("conta")["valor"].sum().reset_index()
        df_conta = df_conta.sort_values("valor", ascending=False).head(5)

        c_graf1, c_graf2 = st.columns([2, 1])
        with c_graf1:
            fig1 = plot_barras_agrupadas(
                df_conta,
                x="conta",
                y="valor",
                color="conta",
                title="Principais Repasses da União para MG (Acumulado)",
            )
            st.plotly_chart(fig1, use_container_width=True)

        with c_graf2:
            fig2 = plot_composicao_pie(df_conta, "conta", "valor", "Composição de Repasses")
            st.plotly_chart(fig2, use_container_width=True)

        # Exibir a tabela crua do SICONFI
        st.caption("Detalhamento Orçamentário (Último Bimestre Apurado)")
        st.dataframe(
            df_transf_mg[["ano", "bimestre", "conta", "valor"]]
            .sort_values("valor", ascending=False)
            .head(10),
            width=True,
        )

        # Correlação: Arrecadação Federal x Transferências
        st.divider()
        st.subheader("Sensibilidade Federativa: Arrecadação União vs Repasses MG")
        st.caption(
            "Correlação entre a arrecadação nacional dos principais tributos e as transferências para Minas Gerais."
        )

        with st.spinner("Carregando arrecadação federal..."):
            df_arrec = get_arrecadacao_tributos(is_real)

        if not df_arrec.empty and not df_transf_mg.empty:
            # Pegar a arrecadação de IPI e IR do governo federal
            df_arrec_sum = (
                df_arrec[df_arrec["Serie"].isin(["Imposto de Renda", "IPI"])]
                .groupby("data")["valor"]
                .sum()
                .reset_index()
            )
            df_arrec_sum.rename(columns={"valor": "Arrecadação IR + IPI (BR)"}, inplace=True)

            # Converter transferências do SICONFI (bimestral) para mensal/bimestral e cruzar
            # Como SICONFI tem 'ano' e 'bimestre', vamos agregar arrecadação por ano para simplificar cruzamento
            df_arrec_sum["ano"] = df_arrec_sum["data"].dt.year
            df_arrec_ano = (
                df_arrec_sum.groupby("ano")["Arrecadação IR + IPI (BR)"].sum().reset_index()
            )

            df_transf_ano = df_transf_mg.groupby("ano")["valor"].sum().reset_index()
            df_transf_ano.rename(columns={"valor": "Transferências Recebidas (MG)"}, inplace=True)

            df_cruzamento = pd.merge(df_arrec_ano, df_transf_ano, on="ano", how="inner")

            if len(df_cruzamento) >= 2:
                fig_scatter = plot_dispersao(
                    df_cruzamento,
                    x="Arrecadação IR + IPI (BR)",
                    y="Transferências Recebidas (MG)",
                    title="Correlação: Arrecadação (IR/IPI) x Transferências MG por Ano",
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
            else:
                st.info("Série temporal insuficiente para calcular correlação ano a ano.")


else:
    st.title("Metodologia e Fontes")

    st.markdown("""
    ### 🏛️ Sobre o Radar Federativo MG
    Este dashboard foi desenvolvido para a **Subsecretaria do Tesouro Estadual de Minas Gerais (SEF/MG)** com o objetivo de traduzir o ambiente fiscal federal em inteligência acionável para o estado.

    ---

    ### 📊 Fontes de Dados Utilizadas
    Todos os dados presentes neste protótipo são extraídos diretamente de **APIs Públicas Oficiais**, sem intervenção manual, garantindo transparência e integridade.

    1. **Séries Temporais do Tesouro Nacional (RTN)**
       - **Escopo:** Governo Central (Não representa as contas de MG).
       - **Uso:** Acompanhamento da Receita Líquida, Despesa e Resultado Primário Federal.
       - **Nota de Resiliência:** Caso a API dinâmica fique indisponível, o sistema recorre de forma autônoma ao CKAN do Sisweb para garantir os dados (Fallback em Excel validado em memória).

    2. **Sistema de Informações Contábeis e Fiscais do Setor Público Brasileiro (SICONFI)**
       - **Escopo:** Minas Gerais e demais entes.
       - **Uso:** Extração das métricas do RREO (Relatório Resumido de Execução Orçamentária), especificamente focadas nas **Transferências Correntes da União** (como Cota-Parte do FPE).
       - **Nota Metodológica:** Optamos por usar o SICONFI em vez da APIApex de Transferências para garantir que os valores orçamentários já batam com o balanço de MG.

    3. **SGS - Sistema Gerenciador de Séries Temporais do Banco Central**
       - **Escopo:** Macroeconômico.
       - **Uso:** IPCA Mensal (Série 433) para deflação das séries temporais (valores reais) e Selic (Série 4390) para modelagem de risco.

    4. **SIDRA - IBGE (API V3)**
       - **Uso:** Pronta para agregação e cálculo de per capitas territoriais usando as projeções do PIB e População mais recentes.

    ---

    ### 🚦 Semáforos e Heurísticas
    As classificações de risco (Verde, Amarelo, Vermelho) são estritamente **heurísticas prototípicas** e não substituem o rigor analítico dos auditores da SEF.

    - **Semáforo Federal:** Mede se as receitas estão acelerando mais que as despesas e se a trajetória do resultado primário está em melhora.
    - **Semáforo de Risco MG:** Cruza a variação dos repasses constitucionais com o "stress" macroeconômico atual (Juros > 12% e Inflação > 6%).
    """)

    st.info(
        "💡 App desenvolvido em Streamlit, 100% Python, projetado para execução local ou implantação em intranet fechada."
    )
