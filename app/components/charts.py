"""Shared Plotly chart helpers. Owner: Jerish."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def sensor_trend(history: pd.DataFrame, sensors: list[str], window: int = 10) -> go.Figure:
    """Raw readings (thin) and the 10-cycle rolling average (thick) for each sensor, one panel each."""
    long = []
    for s in sensors:
        part = history[["cycle", s] + ([f"{s}_mean_w{window}"] if f"{s}_mean_w{window}" in history else [])].copy()
        part = part.rename(columns={s: "reading", f"{s}_mean_w{window}": f"{window}-cycle average"})
        part["sensor"] = s
        long.append(part)
    df = pd.concat(long).melt(id_vars=["cycle", "sensor"], var_name="series", value_name="value")
    fig = px.line(df, x="cycle", y="value", color="series", facet_row="sensor", height=220 * len(sensors),
                  labels={"cycle": "Cycle (observed)", "value": ""})
    fig.update_yaxes(matches=None)
    fig.for_each_annotation(lambda a: a.update(text=a.text.split("=")[-1]))
    fig.update_layout(legend_title_text="Observed", margin=dict(t=30, b=10))
    return fig


def risk_bar(preds: pd.DataFrame, top: int = 20) -> go.Figure:
    """Highest-risk engines as horizontal bars, coloured by risk band."""
    d = preds.sort_values("risk_prob", ascending=False).head(top).iloc[::-1]
    fig = px.bar(d, x="risk_prob", y="unit_id", color="risk_band", orientation="h",
                 color_discrete_map={"High": "#d62728", "Medium": "#ff7f0e", "Low": "#2ca02c"},
                 labels={"risk_prob": "Predicted probability of failure within 30 cycles", "unit_id": ""},
                 hover_data=["pred_rul", "action"], height=28 * len(d) + 120)
    fig.update_layout(legend_title_text="Risk band (predicted)", margin=dict(t=30, b=10))
    return fig


def threshold_tradeoff(curve: pd.DataFrame, current: float | None = None) -> go.Figure:
    """Recall vs precision vs alert rate as the alert threshold moves."""
    d = curve.melt(id_vars="threshold", value_vars=["recall", "precision", "alert_rate"], var_name="metric")
    fig = px.line(d, x="threshold", y="value", color="metric", markers=True,
                  labels={"threshold": "Alert threshold (risk probability)", "value": "Rate"})
    if current is not None:
        fig.add_vline(x=current, line_dash="dash", annotation_text="current")
    return fig
