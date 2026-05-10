import os
import dash
from dash import dcc, html, Input, Output, dash_table
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

from data import (
    daily, monthly, by_product, by_cat,
    promo_impact, inventory, sales_df,
    TOTAL_REVENUE, TOTAL_UNITS, TOTAL_TRANS, AVG_TICKET,
    BEST_MONTH, BEST_MONTH_REV, GROWTH_30D,
    product_df,
)

# ── Colour palette ────────────────────────────────────────────────────────────
C = dict(
    bg       = "#07080F",
    surface  = "#0F1117",
    card     = "#141720",
    border   = "#1E2235",
    blue     = "#4D9FFF",
    green    = "#34D399",
    orange   = "#FBBF24",
    red      = "#F87171",
    purple   = "#A78BFA",
    teal     = "#2DD4BF",
    text     = "#E8ECF4",
    muted    = "#8891A8",
    grid     = "#1E2235",
)

FONT_FAMILY = "'Syne', 'DM Sans', sans-serif"

PLOTLY_TEMPLATE = dict(
    layout=dict(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor ="rgba(0,0,0,0)",
        font=dict(family=FONT_FAMILY, color=C["text"], size=12),
        colorway=[C["blue"], C["green"], C["orange"], C["purple"], C["teal"], C["red"]],
        xaxis=dict(gridcolor=C["grid"], linecolor=C["border"], zerolinecolor=C["border"]),
        yaxis=dict(gridcolor=C["grid"], linecolor=C["border"], zerolinecolor=C["border"]),
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(color=C["muted"])),
        hoverlabel=dict(bgcolor=C["card"], font_color=C["text"], bordercolor=C["border"]),
        margin=dict(t=30, b=30, l=10, r=10),
    )
)

# ── Helpers ───────────────────────────────────────────────────────────────────

def fmt_money(v):
    if v >= 1_000_000:
        return f"${v/1_000_000:.1f}M"
    if v >= 1_000:
        return f"${v/1_000:.1f}K"
    return f"${v:,.0f}"

def card(children, style=None):
    base = dict(
        background=C["card"],
        border=f"1px solid {C['border']}",
        borderRadius="14px",
        padding="20px",
        marginBottom="16px",
    )
    if style:
        base.update(style)
    return html.Div(children, style=base)

def kpi_card(label, value, delta=None, color=C["blue"], icon=""):
    delta_el = html.Div(style={"height": "4px"})
    if delta is not None:
        sign  = "▲" if delta >= 0 else "▼"
        col   = C["green"] if delta >= 0 else C["red"]
        delta_el = html.Div(
            f"{sign} {abs(delta):.1f}% vs mes anterior",
            style={"color": col, "fontSize": "12px", "marginTop": "6px", "fontFamily": FONT_FAMILY},
        )
    return html.Div([
        html.Div(style={"height": "3px", "background": color,
                        "borderRadius": "3px 3px 0 0", "marginBottom": "16px"}),
        html.Div(icon, style={"fontSize": "22px", "marginBottom": "6px"}),
        html.Div(label, style={"color": C["muted"], "fontSize": "12px",
                               "fontFamily": FONT_FAMILY, "letterSpacing": "0.08em",
                               "textTransform": "uppercase"}),
        html.Div(value, style={"color": C["text"], "fontSize": "26px",
                               "fontWeight": "700", "fontFamily": "'Syne', sans-serif",
                               "marginTop": "4px"}),
        delta_el,
    ], style={
        "background": C["card"],
        "border": f"1px solid {C['border']}",
        "borderRadius": "14px",
        "padding": "20px",
        "flex": "1",
        "minWidth": "160px",
    })

def section_title(txt):
    return html.H3(txt, style={
        "color": C["text"], "fontFamily": "'Syne', sans-serif",
        "fontSize": "16px", "fontWeight": "600",
        "marginBottom": "12px", "marginTop": "0",
        "letterSpacing": "0.04em",
    })

# ── Figures (built once, optionally rebuilt on filter) ────────────────────────

def fig_daily_revenue(df=daily):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["fecha"], y=df["ingreso"],
        mode="lines",
        name="Ingreso diario",
        line=dict(color=C["blue"], width=1.5),
        fill="tozeroy",
        fillcolor="rgba(77,159,255,0.08)",
        hovertemplate="<b>%{x|%d %b %Y}</b><br>$%{y:,.0f}<extra></extra>",
    ))
    # 7-day MA
    df2 = df.copy()
    df2["ma7"] = df2["ingreso"].rolling(7).mean()
    fig.add_trace(go.Scatter(
        x=df2["fecha"], y=df2["ma7"],
        mode="lines", name="Media 7 días",
        line=dict(color=C["orange"], width=2, dash="dot"),
        hovertemplate="<b>%{x|%d %b %Y}</b><br>Media: $%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"])
    fig.update_layout(height=260, showlegend=True,
                      legend=dict(orientation="h", yanchor="bottom", y=1, xanchor="right", x=1))
    return fig

def fig_monthly_bars(df=monthly):
    colors = [C["blue"] if i < len(df)-1 else C["green"] for i in range(len(df))]
    fig = go.Figure(go.Bar(
        x=df["mes_str"], y=df["ingreso"],
        marker_color=colors,
        hovertemplate="<b>%{x}</b><br>$%{y:,.0f}<extra></extra>",
        name="Ingresos",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=260,
                      xaxis_tickangle=-45)
    return fig

def fig_top_products(n=10):
    top = by_product.head(n)
    cat_colors = {
        "Protección": C["blue"],
        "Carga":      C["orange"],
        "Audio":      C["purple"],
        "Accesorios": C["teal"],
    }
    colors = [cat_colors.get(c, C["green"]) for c in top["categoria"]]
    fig = go.Figure(go.Bar(
        x=top["ingreso"][::-1],
        y=top["producto"][::-1],
        orientation="h",
        marker_color=colors[::-1],
        hovertemplate="<b>%{y}</b><br>$%{x:,.0f}<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=360)
    return fig

def fig_category_donut():
    fig = go.Figure(go.Pie(
        labels=by_cat["categoria"],
        values=by_cat["ingreso"],
        hole=0.62,
        marker_colors=[C["blue"], C["orange"], C["purple"], C["teal"]],
        textinfo="label+percent",
        textfont=dict(color=C["text"], size=12, family=FONT_FAMILY),
        hovertemplate="<b>%{label}</b><br>$%{value:,.0f}<br>%{percent}<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=300,
                      showlegend=False,
                      annotations=[dict(text="Categorías", x=0.5, y=0.5,
                                        font=dict(size=13, color=C["muted"], family=FONT_FAMILY),
                                        showarrow=False)])
    return fig

def fig_promo_impact():
    df = promo_impact.copy()
    df = df[df["promocion"] != "Sin promoción"].sort_values("ingreso_por_dia", ascending=True)
    fig = go.Figure(go.Bar(
        x=df["ingreso_por_dia"],
        y=df["promocion"],
        orientation="h",
        marker=dict(
            color=df["ingreso_por_dia"],
            colorscale=[[0, C["purple"]], [0.5, C["blue"]], [1, C["green"]]],
            showscale=False,
        ),
        hovertemplate="<b>%{y}</b><br>$%{x:,.0f}/día<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=420,
                      xaxis_title="Ingreso promedio por día ($)")
    return fig

def fig_promo_vs_normal():
    sin  = promo_impact[promo_impact["promocion"] == "Sin promoción"]["ingreso_por_dia"].values[0]
    con  = promo_impact[promo_impact["promocion"] != "Sin promoción"]["ingreso_por_dia"].mean()
    fig = go.Figure(go.Bar(
        x=["Sin promoción", "Con promoción"],
        y=[sin, con],
        marker_color=[C["muted"], C["green"]],
        text=[f"${sin:,.0f}", f"${con:,.0f}"],
        textposition="outside",
        textfont=dict(color=C["text"], family=FONT_FAMILY),
        hovertemplate="<b>%{x}</b><br>$%{y:,.0f}/día<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=280,
                      yaxis_title="Ingreso promedio por día ($)",
                      showlegend=False)
    return fig

def fig_inventory_coverage():
    inv = inventory.sort_values("dias_cobertura")
    estado_color = {"Crítico": C["red"], "Bajo": C["orange"],
                    "Normal": C["blue"], "Alto": C["teal"]}
    colors = [estado_color.get(e, C["muted"]) for e in inv["estado"]]
    fig = go.Figure(go.Bar(
        x=inv["dias_cobertura"],
        y=inv["producto"],
        orientation="h",
        marker_color=colors,
        hovertemplate="<b>%{y}</b><br>Cobertura: %{x:.1f} días<extra></extra>",
    ))
    fig.add_vline(x=7,  line=dict(color=C["red"],    dash="dash", width=1.5),
                  annotation_text="Crítico (7d)", annotation_font_color=C["red"])
    fig.add_vline(x=14, line=dict(color=C["orange"], dash="dash", width=1.5),
                  annotation_text="Bajo (14d)", annotation_font_color=C["orange"])
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=480)
    return fig

def fig_units_trend():
    df = monthly.copy()
    fig = go.Figure(go.Scatter(
        x=df["mes_str"], y=df["unidades"],
        mode="lines+markers",
        line=dict(color=C["teal"], width=2),
        marker=dict(color=C["teal"], size=6),
        fill="tozeroy",
        fillcolor="rgba(45,212,191,0.08)",
        hovertemplate="<b>%{x}</b><br>%{y:,} unidades<extra></extra>",
    ))
    fig.update_layout(**PLOTLY_TEMPLATE["layout"], height=260,
                      xaxis_tickangle=-45)
    return fig

# ── App layout ─────────────────────────────────────────────────────────────────

app = dash.Dash(
    __name__,
    title="MOBO Cancún Mall · Dashboard",
    suppress_callback_exceptions=True,
    external_stylesheets=[
        "https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500&display=swap"
    ],
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
server = app.server  # Expose Flask server for gunicorn

TABS = ["Resumen", "Ventas", "Productos", "Promociones", "Inventario"]

app.layout = html.Div([
    # ── Google Fonts fallback ──────────────────────────────────────────────
    html.Link(rel="preconnect", href="https://fonts.googleapis.com"),

    # ── HEADER ────────────────────────────────────────────────────────────
    html.Div([
        html.Div([
            html.Div([
                html.Span("M", style={"color": C["blue"]}),
                html.Span("OBO", style={"color": C["text"]}),
            ], style={"fontFamily": "'Syne', sans-serif", "fontSize": "22px",
                      "fontWeight": "800", "letterSpacing": "0.06em"}),
            html.Div("Cancún Mall · Dashboard Comercial",
                     style={"color": C["muted"], "fontSize": "12px",
                            "fontFamily": FONT_FAMILY, "marginTop": "2px"}),
        ]),
        html.Div([
            html.Div("Datos al", style={"color": C["muted"], "fontSize": "11px",
                                         "fontFamily": FONT_FAMILY}),
            html.Div("08 Mayo 2026", style={"color": C["text"], "fontSize": "14px",
                                             "fontWeight": "600",
                                             "fontFamily": "'Syne', sans-serif"}),
        ], style={"textAlign": "right"}),
    ], style={
        "display": "flex", "justifyContent": "space-between", "alignItems": "center",
        "background": C["surface"], "borderBottom": f"1px solid {C['border']}",
        "padding": "16px 32px",
        "position": "sticky", "top": "0", "zIndex": "100",
    }),

    # ── TAB NAV ───────────────────────────────────────────────────────────
    html.Div([
        dcc.Tabs(
            id="tabs",
            value="Resumen",
            children=[dcc.Tab(label=t, value=t) for t in TABS],
            style={"border": "none"},
            colors={"border": C["border"], "primary": C["blue"],
                    "background": "transparent"},
        ),
    ], style={
        "background": C["surface"],
        "borderBottom": f"1px solid {C['border']}",
        "padding": "0 32px",
    }),

    # ── CONTENT ───────────────────────────────────────────────────────────
    html.Div(id="tab-content", style={
        "maxWidth": "1400px", "margin": "0 auto",
        "padding": "24px 24px",
    }),

    # ── FOOTER ────────────────────────────────────────────────────────────
    html.Div([
        html.Span("MOBO Shop Cancún Mall · Dashboard Analítico de Ventas · Karla Guerrero · Universidad Tecmilenio",
                  style={"color": C["muted"], "fontSize": "11px", "fontFamily": FONT_FAMILY}),
        html.Span("Python · Dash · Plotly",
                  style={"color": C["blue"], "fontSize": "11px", "fontFamily": FONT_FAMILY}),
    ], style={
        "display": "flex", "justifyContent": "space-between",
        "padding": "14px 32px",
        "borderTop": f"1px solid {C['border']}",
        "background": C["surface"],
        "marginTop": "32px",
    }),

], style={
    "background": C["bg"],
    "minHeight": "100vh",
    "fontFamily": FONT_FAMILY,
})

# ── CSS injection ──────────────────────────────────────────────────────────────
app.index_string = '''
<!DOCTYPE html>
<html>
<head>
  {%metas%}
  <title>{%title%}</title>
  {%favicon%}
  {%css%}
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { background: ''' + C["bg"] + '''; }
    /* Scrollbar */
    ::-webkit-scrollbar { width: 6px; height: 6px; }
    ::-webkit-scrollbar-track { background: ''' + C["surface"] + '''; }
    ::-webkit-scrollbar-thumb { background: ''' + C["border"] + '''; border-radius: 3px; }
    /* Tab styles */
    .dash-tab { 
      background: transparent !important; 
      border: none !important;
      color: ''' + C["muted"] + ''' !important;
      font-family: 'DM Sans', sans-serif !important;
      font-size: 13px !important;
      padding: 12px 20px !important;
      border-bottom: 2px solid transparent !important;
      transition: color 0.2s;
    }
    .dash-tab--selected {
      color: ''' + C["text"] + ''' !important;
      border-bottom: 2px solid ''' + C["blue"] + ''' !important;
      font-weight: 600 !important;
    }
    .dash-tabs { border-bottom: none !important; }
    .dash-tab-content { border: none !important; }
    /* DataTable */
    .dash-table-container .dash-spreadsheet-container .dash-spreadsheet-inner td,
    .dash-table-container .dash-spreadsheet-container .dash-spreadsheet-inner th {
      background-color: ''' + C["card"] + ''' !important;
      color: ''' + C["text"] + ''' !important;
      border-color: ''' + C["border"] + ''' !important;
      font-family: 'DM Sans', sans-serif !important;
      font-size: 12px !important;
    }
    .dash-table-container .dash-spreadsheet-container .dash-spreadsheet-inner th {
      font-weight: 600 !important;
      color: ''' + C["muted"] + ''' !important;
      text-transform: uppercase;
      letter-spacing: 0.06em;
    }
    .previous-page, .next-page, .last-page, .first-page { color: ''' + C["muted"] + ''' !important; }
  </style>
</head>
<body>
  {%app_entry%}
  <footer>
    {%config%}
    {%scripts%}
    {%renderer%}
  </footer>
</body>
</html>
'''

# ── Callbacks ─────────────────────────────────────────────────────────────────

@app.callback(Output("tab-content", "children"), Input("tabs", "value"))
def render_tab(tab):

    # ── RESUMEN ─────────────────────────────────────────────────────────
    if tab == "Resumen":
        return html.Div([
            # KPIs row
            html.Div([
                kpi_card("Ingresos totales",  fmt_money(TOTAL_REVENUE),
                         delta=GROWTH_30D, color=C["blue"], icon="💰"),
                kpi_card("Unidades vendidas", f"{TOTAL_UNITS:,}",
                         color=C["green"], icon="📦"),
                kpi_card("Ticket promedio",   f"${AVG_TICKET:,.0f}",
                         color=C["orange"], icon="🧾"),
                kpi_card("Mejor mes",         BEST_MONTH,
                         color=C["purple"], icon="🏆"),
                kpi_card("Variación 30d",     f"{'+' if GROWTH_30D>=0 else ''}{GROWTH_30D}%",
                         delta=GROWTH_30D, color=C["teal"], icon="📈"),
            ], style={"display": "flex", "gap": "14px", "flexWrap": "wrap",
                      "marginBottom": "16px"}),

            # Daily revenue + monthly bars
            html.Div([
                html.Div([
                    card([section_title("Ingresos diarios"),
                          dcc.Graph(figure=fig_daily_revenue(), config={"displayModeBar": False})]),
                ], style={"flex": "2", "minWidth": "0"}),
                html.Div([
                    card([section_title("Ingresos por mes"),
                          dcc.Graph(figure=fig_monthly_bars(), config={"displayModeBar": False})]),
                ], style={"flex": "1", "minWidth": "0"}),
            ], style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),

            # Category donut + top 5 products
            html.Div([
                html.Div([
                    card([section_title("Distribución por categoría"),
                          dcc.Graph(figure=fig_category_donut(), config={"displayModeBar": False})]),
                ], style={"flex": "1", "minWidth": "260px"}),
                html.Div([
                    card([section_title("Top 5 productos por ingreso"),
                          dcc.Graph(figure=fig_top_products(5), config={"displayModeBar": False})]),
                ], style={"flex": "2", "minWidth": "0"}),
            ], style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),
        ])

    # ── VENTAS ──────────────────────────────────────────────────────────
    elif tab == "Ventas":
        return html.Div([
            # Filters
            card([
                html.Div([
                    html.Div([
                        html.Label("Categoría", style={"color": C["muted"], "fontSize": "12px",
                                                        "fontFamily": FONT_FAMILY, "marginBottom": "6px"}),
                        dcc.Dropdown(
                            id="cat-filter",
                            options=[{"label": "Todas", "value": "Todas"}] +
                                    [{"label": c, "value": c} for c in sales_df["categoria"].unique()],
                            value="Todas",
                            style={"background": C["surface"], "color": C["text"],
                                   "border": f"1px solid {C['border']}", "borderRadius": "8px"},
                            className="dark-dropdown",
                        ),
                    ], style={"flex": "1"}),
                    html.Div([
                        html.Label("Rango de fechas", style={"color": C["muted"], "fontSize": "12px",
                                                              "fontFamily": FONT_FAMILY, "marginBottom": "6px"}),
                        dcc.DatePickerRange(
                            id="date-range",
                            start_date="2025-01-01",
                            end_date="2026-05-08",
                            display_format="DD/MM/YYYY",
                            style={"fontFamily": FONT_FAMILY},
                        ),
                    ], style={"flex": "2"}),
                ], style={"display": "flex", "gap": "24px", "alignItems": "flex-end", "flexWrap": "wrap"}),
            ]),

            html.Div([
                html.Div([
                    card([section_title("Ingreso diario filtrado"),
                          dcc.Graph(id="filtered-daily", config={"displayModeBar": False})]),
                    card([section_title("Unidades vendidas por mes"),
                          dcc.Graph(id="filtered-units", config={"displayModeBar": False})]),
                ], style={"flex": "2", "minWidth": "0"}),
                html.Div([
                    card([section_title("Ingresos por categoría"),
                          dcc.Graph(id="filtered-cat", config={"displayModeBar": False})]),
                ], style={"flex": "1", "minWidth": "240px"}),
            ], style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),
        ])

    # ── PRODUCTOS ───────────────────────────────────────────────────────
    elif tab == "Productos":
        return html.Div([
            html.Div([
                html.Div([
                    card([section_title("Top 10 productos · Ingresos totales"),
                          dcc.Graph(figure=fig_top_products(10),
                                    config={"displayModeBar": False})]),
                ], style={"flex": "1", "minWidth": "0"}),
                html.Div([
                    card([section_title("Distribución por categoría"),
                          dcc.Graph(figure=fig_category_donut(),
                                    config={"displayModeBar": False})]),
                    card([section_title("Unidades mensuales"),
                          dcc.Graph(figure=fig_units_trend(),
                                    config={"displayModeBar": False})]),
                ], style={"flex": "1", "minWidth": "280px"}),
            ], style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),

            card([
                section_title("Detalle de productos"),
                dash_table.DataTable(
                    data=by_product.assign(
                        ingreso=by_product["ingreso"].map(lambda x: f"${x:,.0f}"),
                        unidades=by_product["unidades"].map(lambda x: f"{x:,}"),
                    ).to_dict("records"),
                    columns=[
                        {"name": "Producto",   "id": "producto"},
                        {"name": "Categoría",  "id": "categoria"},
                        {"name": "Ingresos",   "id": "ingreso"},
                        {"name": "Unidades",   "id": "unidades"},
                    ],
                    page_size=10,
                    sort_action="native",
                    style_as_list_view=True,
                    style_cell={"textAlign": "left", "padding": "10px 14px"},
                    style_header={"fontWeight": "600"},
                ),
            ]),
        ])

    # ── PROMOCIONES ─────────────────────────────────────────────────────
    elif tab == "Promociones":
        sin_val = promo_impact[promo_impact["promocion"] == "Sin promoción"]["ingreso_por_dia"].values
        sin_val = sin_val[0] if len(sin_val) else 0
        con_val = promo_impact[promo_impact["promocion"] != "Sin promoción"]["ingreso_por_dia"].mean()
        uplift  = round((con_val - sin_val) / sin_val * 100, 1) if sin_val else 0

        return html.Div([
            html.Div([
                kpi_card("Ingreso/día sin promo",  f"${sin_val:,.0f}", color=C["muted"],   icon="📅"),
                kpi_card("Ingreso/día con promo",  f"${con_val:,.0f}", color=C["green"],   icon="🎯"),
                kpi_card("Uplift promedio",         f"+{uplift}%",      color=C["orange"],  icon="🚀"),
                kpi_card("Promociones realizadas",
                          str(len(promo_impact[promo_impact["promocion"] != "Sin promoción"])),
                          color=C["purple"], icon="🏷️"),
            ], style={"display": "flex", "gap": "14px", "flexWrap": "wrap", "marginBottom": "16px"}),

            html.Div([
                html.Div([
                    card([section_title("Ingreso promedio/día por promoción"),
                          dcc.Graph(figure=fig_promo_impact(), config={"displayModeBar": False})]),
                ], style={"flex": "2", "minWidth": "0"}),
                html.Div([
                    card([section_title("Promedio: con vs sin promoción"),
                          dcc.Graph(figure=fig_promo_vs_normal(), config={"displayModeBar": False})]),
                ], style={"flex": "1", "minWidth": "260px"}),
            ], style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),

            card([
                section_title("Historial de promociones"),
                dash_table.DataTable(
                    data=promo_impact[promo_impact["promocion"] != "Sin promoción"]
                    .assign(
                        ingreso=lambda d: d["ingreso"].map(lambda x: f"${x:,.0f}"),
                        ingreso_por_dia=lambda d: d["ingreso_por_dia"].map(lambda x: f"${x:,.0f}"),
                        unidades=lambda d: d["unidades"].map(lambda x: f"{x:,}"),
                    )
                    .sort_values("ingreso", ascending=False)
                    .to_dict("records"),
                    columns=[
                        {"name": "Promoción",       "id": "promocion"},
                        {"name": "Ingreso total",   "id": "ingreso"},
                        {"name": "Ingreso/día",     "id": "ingreso_por_dia"},
                        {"name": "Unidades",        "id": "unidades"},
                        {"name": "Días activa",     "id": "dias"},
                    ],
                    page_size=10,
                    sort_action="native",
                    style_as_list_view=True,
                    style_cell={"textAlign": "left", "padding": "10px 14px"},
                ),
            ]),
        ])

    # ── INVENTARIO ──────────────────────────────────────────────────────
    elif tab == "Inventario":
        crit  = len(inventory[inventory["estado"] == "Crítico"])
        bajo  = len(inventory[inventory["estado"] == "Bajo"])
        norm  = len(inventory[inventory["estado"] == "Normal"])
        alto  = len(inventory[inventory["estado"] == "Alto"])

        return html.Div([
            html.Div([
                kpi_card("Estado Crítico",  str(crit), color=C["red"],    icon="🔴"),
                kpi_card("Stock Bajo",      str(bajo), color=C["orange"], icon="🟡"),
                kpi_card("Stock Normal",    str(norm), color=C["blue"],   icon="🔵"),
                kpi_card("Stock Alto",      str(alto), color=C["teal"],   icon="🟢"),
            ], style={"display": "flex", "gap": "14px", "flexWrap": "wrap", "marginBottom": "16px"}),

            html.Div([
                html.Div([
                    card([section_title("Cobertura de inventario (días)"),
                          html.Div("Línea roja = crítico (7d) · Línea naranja = bajo (14d)",
                                   style={"color": C["muted"], "fontSize": "11px",
                                          "marginBottom": "8px", "fontFamily": FONT_FAMILY}),
                          dcc.Graph(figure=fig_inventory_coverage(),
                                    config={"displayModeBar": False})]),
                ], style={"flex": "3", "minWidth": "0"}),
                html.Div([
                    card([
                        section_title("Resumen por categoría"),
                        *[html.Div([
                            html.Div(cat, style={"color": C["text"], "fontSize": "13px",
                                                  "fontFamily": FONT_FAMILY}),
                            html.Div(f"{int(g['stock_actual'].sum()):,} uds · {g['estado'].value_counts().to_dict()}",
                                     style={"color": C["muted"], "fontSize": "11px",
                                            "fontFamily": FONT_FAMILY, "marginTop": "2px"}),
                            html.Hr(style={"border": f"1px solid {C['border']}", "margin": "10px 0"}),
                        ]) for cat, g in inventory.groupby("categoria")]
                    ]),
                ], style={"flex": "1", "minWidth": "220px"}),
            ], style={"display": "flex", "gap": "16px", "flexWrap": "wrap"}),

            card([
                section_title("Detalle de inventario"),
                dash_table.DataTable(
                    data=inventory[[
                        "producto", "categoria", "stock_actual", "velocidad_diaria",
                        "dias_cobertura", "estado", "rotacion_pct"
                    ]].assign(
                        velocidad_diaria=inventory["velocidad_diaria"].map(lambda x: f"{x:.1f}"),
                        rotacion_pct=inventory["rotacion_pct"].map(lambda x: f"{x:.1f}%"),
                    ).to_dict("records"),
                    columns=[
                        {"name": "Producto",           "id": "producto"},
                        {"name": "Categoría",          "id": "categoria"},
                        {"name": "Stock actual",       "id": "stock_actual"},
                        {"name": "Vel. diaria (uds)",  "id": "velocidad_diaria"},
                        {"name": "Cobertura (días)",   "id": "dias_cobertura"},
                        {"name": "Estado",             "id": "estado"},
                        {"name": "% Rotación",         "id": "rotacion_pct"},
                    ],
                    page_size=20,
                    sort_action="native",
                    style_as_list_view=True,
                    style_cell={"textAlign": "left", "padding": "10px 14px"},
                    style_data_conditional=[
                        {"if": {"filter_query": '{estado} = "Crítico"'},
                         "color": C["red"], "fontWeight": "600"},
                        {"if": {"filter_query": '{estado} = "Bajo"'},
                         "color": C["orange"]},
                        {"if": {"filter_query": '{estado} = "Alto"'},
                         "color": C["teal"]},
                    ],
                ),
            ]),
        ])

# ── Ventas callbacks ────────────────────────────────────────────────────────────

@app.callback(
    Output("filtered-daily", "figure"),
    Output("filtered-units", "figure"),
    Output("filtered-cat",   "figure"),
    Input("cat-filter",  "value"),
    Input("date-range",  "start_date"),
    Input("date-range",  "end_date"),
)
def update_ventas(cat, start, end):
    df = sales_df.copy()
    if start:
        df = df[df["fecha"] >= pd.Timestamp(start)]
    if end:
        df = df[df["fecha"] <= pd.Timestamp(end)]
    if cat and cat != "Todas":
        df = df[df["categoria"] == cat]

    # Daily
    d = df.groupby("fecha").agg(ingreso=("ingreso", "sum")).reset_index()
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(
        x=d["fecha"], y=d["ingreso"], mode="lines",
        line=dict(color=C["blue"], width=1.5),
        fill="tozeroy", fillcolor="rgba(77,159,255,0.08)",
        hovertemplate="<b>%{x|%d %b %Y}</b><br>$%{y:,.0f}<extra></extra>",
    ))
    fig1.update_layout(**PLOTLY_TEMPLATE["layout"], height=240)

    # Monthly units
    m = (df.assign(mes=df["fecha"].dt.to_period("M"))
           .groupby("mes").agg(unidades=("unidades","sum")).reset_index())
    m["mes_str"] = m["mes"].astype(str)
    fig2 = go.Figure(go.Bar(
        x=m["mes_str"], y=m["unidades"],
        marker_color=C["teal"],
        hovertemplate="<b>%{x}</b><br>%{y:,} uds<extra></extra>",
    ))
    fig2.update_layout(**PLOTLY_TEMPLATE["layout"], height=240, xaxis_tickangle=-45)

    # Category pie
    c = df.groupby("categoria").agg(ingreso=("ingreso","sum")).reset_index()
    fig3 = go.Figure(go.Pie(
        labels=c["categoria"], values=c["ingreso"], hole=0.6,
        marker_colors=[C["blue"], C["orange"], C["purple"], C["teal"]],
        textinfo="label+percent",
        textfont=dict(color=C["text"], size=11, family=FONT_FAMILY),
        hovertemplate="<b>%{label}</b><br>$%{value:,.0f}<extra></extra>",
    ))
    fig3.update_layout(**PLOTLY_TEMPLATE["layout"], height=300, showlegend=False)

    return fig1, fig2, fig3


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8050))
    app.run(host="0.0.0.0", port=port, debug=False)
