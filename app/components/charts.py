"""Shared Plotly chart helpers in the app's palette. Owner: Jerish."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from components.labels import sensor_label
from components.ui import INK, JADE, LINE, MAUVE, MUTED, NAVY, RISK_COLORS


def _style(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(template="simple_white", height=height, font=dict(family="sans-serif", size=13, color=INK),
                      margin=dict(t=20, b=10, l=10, r=10), legend=dict(orientation="h", y=-0.22, title_text=""),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(showgrid=False, linecolor=LINE, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=LINE, linecolor=LINE, tickfont=dict(color=MUTED))
    return fig


def sensor_panel(history: pd.DataFrame, sensor: str, healthy: tuple[float, float] | None, window: int = 10) -> go.Figure:
    """One sensor over the engine's life: readings (light), 10-cycle average (bold), healthy range (band)."""
    fig = go.Figure()
    if healthy:
        m, sd = healthy
        fig.add_hrect(y0=m - 2 * sd, y1=m + 2 * sd, fillcolor=JADE, opacity=0.09, line_width=0)
        fig.add_hline(y=m, line=dict(color=JADE, width=1, dash="dot"))
    fig.add_trace(go.Scatter(x=history["cycle"], y=history[sensor], mode="lines", name="Reading each cycle",
                             line=dict(color="rgba(36,49,94,0.25)", width=1)))
    avg = f"{sensor}_mean_w{window}"
    if avg in history:
        fig.add_trace(go.Scatter(x=history["cycle"], y=history[avg], mode="lines", name=f"{window}-cycle average",
                                 line=dict(color=NAVY, width=2.5)))
    if healthy:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="Healthy range",
                                 marker=dict(size=10, color=JADE, opacity=0.35, symbol="square")))
    fig = _style(fig, 280)
    fig.update_layout(title=dict(text=sensor_label(sensor), font=dict(size=14, color=INK), x=0, y=0.97),
                      margin=dict(t=40, b=70, l=10, r=10), legend=dict(orientation="h", y=-0.38), height=320)
    fig.update_xaxes(title_text="Cycles flown")
    return fig


def risk_bar(preds: pd.DataFrame, top: int = 15) -> go.Figure:
    d = preds.sort_values("risk_prob", ascending=False).head(top).iloc[::-1]
    fig = px.bar(d, x="risk_prob", y="unit_id", color="risk_band", orientation="h", color_discrete_map=RISK_COLORS,
                 labels={"risk_prob": "Chance of failing within 30 cycles", "unit_id": "", "risk_band": "Risk"},
                 hover_data={"pred_rul": ":.0f", "action": True}, range_x=[0, 1])
    fig = _style(fig, 28 * len(d) + 110)
    fig.update_xaxes(tickformat=".0%")
    return fig


def rul_histogram(preds: pd.DataFrame) -> go.Figure:
    fig = px.histogram(preds, x="pred_rul", color="risk_band", color_discrete_map=RISK_COLORS, nbins=25,
                       labels={"pred_rul": "Predicted cycles left", "risk_band": "Risk"})
    fig = _style(fig, 320)
    fig.update_layout(yaxis_title="Engines", bargap=0.08)
    return fig


def threshold_tradeoff(curve: pd.DataFrame, current: float | None = None) -> go.Figure:
    names = {"recall": "Failures caught", "precision": "Alerts that were right", "alert_rate": "Readings flagged"}
    colors = {"Failures caught": NAVY, "Alerts that were right": JADE, "Readings flagged": MAUVE}
    d = curve.rename(columns=names).melt(id_vars="threshold", value_vars=list(names.values()), var_name="metric")
    fig = px.line(d, x="threshold", y="value", color="metric", markers=True, color_discrete_map=colors,
                  labels={"threshold": "Alert threshold (how sure the model must be)", "value": ""})
    if current is not None:
        fig.add_vline(x=current, line=dict(color=MUTED, dash="dash", width=1),
                      annotation_text=f"current setting {current}", annotation_font_color=MUTED)
    fig = _style(fig, 340)
    fig.update_yaxes(tickformat=".0%")
    return fig


def cost_bars(table: pd.DataFrame) -> go.Figure:
    colors = [MUTED, MAUVE, NAVY]
    fig = go.Figure(go.Bar(x=table["Strategy"], y=table["Cost ($k)"], marker_color=colors,
                           text=[f"${v:,.0f}k" for v in table["Cost ($k)"]], textposition="outside"))
    fig = _style(fig, 340)
    fig.update_yaxes(title_text="Simulated yearly cost ($k)")
    return fig
