"""
TowerIQ — Shared Plotly Chart Helpers
Consistent chart styling used across all dashboard pages.
"""

from typing import List, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.utils.config import COLORS, PLOTLY_TEMPLATE

NAVY   = COLORS["primary"]
BLUE   = COLORS["secondary"]
ACCENT = COLORS["accent"]
GREEN  = COLORS["success"]
AMBER  = COLORS["warning"]
RED    = COLORS["danger"]


def _base_layout(title: str = "", height: int = 380) -> dict:
    return dict(
        title=dict(text=title, font=dict(size=14, color=NAVY, family="Helvetica"), x=0.02),
        template=PLOTLY_TEMPLATE,
        height=height,
        margin=dict(l=50, r=20, t=50, b=50),
        font=dict(family="Helvetica, Arial", size=11),
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend=dict(bgcolor="rgba(0,0,0,0)", borderwidth=0),
    )


def line_chart(
    df: pd.DataFrame,
    x: str, y: str,
    title: str = "",
    y_label: str = "",
    color: str = BLUE,
    height: int = 380,
    rolling_avg: bool = False,
) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y], mode="lines",
        line=dict(color=color, width=2),
        name=y_label or y, hovertemplate=f"%{{x}}<br>{y_label or y}: %{{y:,.1f}}<extra></extra>",
    ))
    if rolling_avg and len(df) >= 7:
        rolled = df[y].rolling(7, min_periods=1).mean()
        fig.add_trace(go.Scatter(
            x=df[x], y=rolled, mode="lines",
            line=dict(color=AMBER, width=1.5, dash="dash"),
            name="7-day avg", opacity=0.8,
        ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(title_text=y_label, gridcolor="#f1f5f9")
    fig.update_xaxes(gridcolor="#f1f5f9")
    return fig


def bar_chart(
    df: pd.DataFrame,
    x: str, y: str,
    title: str = "",
    y_label: str = "",
    color: str = BLUE,
    height: int = 380,
) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y], marker_color=color,
        hovertemplate=f"%{{x}}<br>{y_label or y}: %{{y:,.1f}}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(title_text=y_label, gridcolor="#f1f5f9")
    fig.update_xaxes(gridcolor="#f1f5f9")
    return fig


def dual_line_chart(
    df: pd.DataFrame,
    x: str, y1: str, y2: str,
    name1: str = "", name2: str = "",
    title: str = "",
    color1: str = BLUE, color2: str = AMBER,
    height: int = 400,
) -> go.Figure:
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y1], mode="lines",
        line=dict(color=color1, width=2), name=name1 or y1,
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y2], mode="lines",
        line=dict(color=color2, width=2, dash="dash"), name=name2 or y2,
    ), secondary_y=True)
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(gridcolor="#f1f5f9")
    return fig


def scatter_chart(
    df: pd.DataFrame,
    x: str, y: str,
    title: str = "",
    x_label: str = "", y_label: str = "",
    color: str = BLUE,
    height: int = 380,
) -> go.Figure:
    fig = go.Figure(go.Scatter(
        x=df[x], y=df[y], mode="markers",
        marker=dict(color=color, size=5, opacity=0.6),
        hovertemplate=f"{x_label or x}: %{{x:.1f}}<br>{y_label or y}: %{{y:.1f}}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_xaxes(title_text=x_label, gridcolor="#f1f5f9")
    fig.update_yaxes(title_text=y_label, gridcolor="#f1f5f9")
    return fig


def actual_vs_predicted(
    timestamps: pd.Series,
    actual: pd.Series,
    predicted: pd.Series,
    title: str = "Actual vs Predicted",
    unit: str = "kWh",
    height: int = 380,
) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=timestamps, y=actual, mode="lines",
        line=dict(color=NAVY, width=2), name="Actual",
    ))
    fig.add_trace(go.Scatter(
        x=timestamps, y=predicted, mode="lines",
        line=dict(color=AMBER, width=2, dash="dash"), name="Predicted",
    ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(title_text=unit, gridcolor="#f1f5f9")
    return fig


def anomaly_timeline(
    df: pd.DataFrame,
    title: str = "Anomaly Timeline",
    height: int = 380,
) -> go.Figure:
    normal   = df[df["anomaly_flag"] == 0]
    anomalous = df[df["anomaly_flag"] == 1]

    severity_colors = {"Critical": RED, "High": AMBER, "Medium": "#f59e0b", "Low": "#6b7280"}

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=normal["timestamp"], y=normal.get("electricity_kwh", pd.Series()),
        mode="lines", line=dict(color="#94a3b8", width=1.5), name="Normal",
    ))

    for sev, col in severity_colors.items():
        sub = anomalous[anomalous.get("anomaly_severity", pd.Series()) == sev]
        if len(sub) == 0:
            continue
        fig.add_trace(go.Scatter(
            x=sub["timestamp"],
            y=sub.get("electricity_kwh", pd.Series()),
            mode="markers",
            marker=dict(color=col, size=10, symbol="x", line=dict(width=1.5, color=col)),
            name=f"{sev} Anomaly",
            hovertemplate="<b>%{x}</b><br>%{y:.0f} kWh<extra></extra>",
        ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(title_text="Electricity (kWh)", gridcolor="#f1f5f9")
    return fig


def gauge_chart(
    value: float,
    title: str = "Score",
    color: str = BLUE,
    height: int = 250,
) -> go.Figure:
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": title, "font": {"size": 14, "color": NAVY}},
        number={"font": {"size": 36, "color": color}, "suffix": ""},
        gauge={
            "axis": {"range": [0, 100], "tickwidth": 1, "tickcolor": "#94a3b8"},
            "bar":  {"color": color, "thickness": 0.3},
            "bgcolor": "white",
            "borderwidth": 1,
            "bordercolor": "#e2e8f0",
            "steps": [
                {"range": [0, 40],  "color": "#fef2f2"},
                {"range": [40, 60], "color": "#fffbeb"},
                {"range": [60, 75], "color": "#fefce8"},
                {"range": [75, 90], "color": "#f0fdf4"},
                {"range": [90, 100],"color": "#dcfce7"},
            ],
            "threshold": {
                "line": {"color": NAVY, "width": 2},
                "thickness": 0.75,
                "value": value,
            },
        },
    ))
    fig.update_layout(height=height, margin=dict(l=20, r=20, t=40, b=10),
                       paper_bgcolor="white", font=dict(family="Helvetica"))
    return fig


def pie_chart(
    labels: list, values: list,
    title: str = "",
    height: int = 350,
) -> go.Figure:
    palette = [BLUE, ACCENT, NAVY, GREEN, AMBER, RED, "#8b5cf6", "#ec4899"]
    fig = go.Figure(go.Pie(
        labels=labels, values=values,
        hole=0.4,
        marker=dict(colors=palette[:len(labels)], line=dict(color="white", width=2)),
        textinfo="label+percent",
        hovertemplate="%{label}: %{value:,.1f} (%{percent})<extra></extra>",
    ))
    fig.update_layout(**_base_layout(title, height))
    return fig


def monthly_bar(
    df: pd.DataFrame,
    x: str, y: str,
    title: str = "",
    y_label: str = "",
    height: int = 380,
) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=df[x], y=df[y],
        marker=dict(
            color=df[y],
            colorscale=[[0, "#dbeafe"], [0.5, BLUE], [1, NAVY]],
            showscale=False,
        ),
        hovertemplate="%{x}<br>" + (y_label or y) + ": %{y:,.1f}<extra></extra>",
    ))
    fig.update_layout(**_base_layout(title, height))
    fig.update_yaxes(title_text=y_label, gridcolor="#f1f5f9")
    return fig
