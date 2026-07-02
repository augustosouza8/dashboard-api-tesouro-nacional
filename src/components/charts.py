import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def plot_linha_temporal(
    df: pd.DataFrame, x: str, y: str, title: str, color: str | None = None, is_currency: bool = True
) -> go.Figure:
    """Gráfico de linha padrão para séries temporais."""
    fig = px.line(df, x=x, y=y, color=color, title=title, markers=True)

    # Formatação do eixo Y
    if is_currency:
        fig.update_layout(yaxis_tickformat="$,.2f")

    fig.update_layout(
        hovermode="x unified",
        template="plotly_white",
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def plot_barras_agrupadas(
    df: pd.DataFrame, x: str, y: str, color: str, title: str, barmode: str = "group"
) -> go.Figure:
    """Gráfico de barras para comparar métricas (ex: Receita vs Despesa)."""
    fig = px.bar(df, x=x, y=y, color=color, title=title, barmode=barmode)
    fig.update_layout(
        template="plotly_white",
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def plot_area_empilhada(df: pd.DataFrame, x: str, y: str, color: str, title: str) -> go.Figure:
    """Gráfico de área empilhada para mostrar composição de despesas ao longo do tempo."""
    fig = px.area(df, x=x, y=y, color=color, title=title)

    fig.update_layout(
        hovermode="x unified",
        template="plotly_white",
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis_tickformat="$,.2f",
    )
    return fig


def plot_dispersao(
    df: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    title: str = "",
    trendline: str = "ols",
) -> go.Figure:
    """Gráfico de dispersão (scatter plot) para correlação."""
    fig = px.scatter(df, x=x, y=y, color=color, title=title, trendline=trendline)

    fig.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=40, b=20))
    return fig


def plot_composicao_pie(df: pd.DataFrame, names: str, values: str, title: str) -> go.Figure:
    """Gráfico de pizza para mostrar composição no último período."""
    fig = px.pie(df, names=names, values=values, title=title, hole=0.4)
    fig.update_traces(textposition="inside", textinfo="percent+label")
    fig.update_layout(
        template="plotly_white", margin=dict(l=20, r=20, t=40, b=20), showlegend=False
    )
    return fig


def plot_cascata_resultado(
    receita: float, despesa: float, juros: float, is_real: bool
) -> go.Figure:
    """Gráfico em cascata para explicar o Resultado Nominal."""
    fig = go.Figure(
        go.Waterfall(
            name="Contas da União",
            orientation="v",
            measure=["relative", "relative", "total", "relative", "total"],
            x=[
                "Receita Líquida",
                "Despesa Total",
                "Resultado Primário",
                "Juros Nominais",
                "Resultado Nominal",
            ],
            textposition="outside",
            text=[
                f"{receita / 1000:,.1f}",
                f"{-despesa / 1000:,.1f}",
                f"{(receita - despesa) / 1000:,.1f}",
                f"{-juros / 1000:,.1f}",
                f"{(receita - despesa - juros) / 1000:,.1f}",
            ],
            y=[receita, -despesa, 0, -juros, 0],
            connector={"line": {"color": "rgb(63, 63, 63)"}},
        )
    )

    fig.update_layout(
        title="Formação do Resultado Nominal - Acumulado 12 Meses"
        + (" (Reais)" if is_real else " (Nominais)"),
        showlegend=False,
        template="plotly_white",
        yaxis_tickformat="$,.2f",
        margin=dict(l=20, r=20, t=40, b=20),
    )
    return fig


def plot_heatmap_temporal(df: pd.DataFrame, x: str, y: str, color: str, title: str) -> go.Figure:
    """Mapa de calor temporal para ver frustração/excesso de repasses."""
    # Para o heatmap o df precisa ser formatado em pivot
    df_pivot = df.pivot(index=y, columns=x, values=color)

    # Formatando as datas de colunas para Ano-Mes
    df_pivot.columns = [
        d.strftime("%Y-%m") if isinstance(d, pd.Timestamp) else d for d in df_pivot.columns
    ]

    fig = px.imshow(
        df_pivot,
        labels=dict(x="Período", y="Tipo de Transferência", color="Valor"),
        x=df_pivot.columns,
        y=df_pivot.index,
        color_continuous_scale="RdBu",  # Vermelho pra baixo, Azul pra alto
        aspect="auto",
        title=title,
    )
    fig.update_layout(template="plotly_white", margin=dict(l=20, r=20, t=40, b=20))
    return fig
