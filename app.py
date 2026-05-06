"""
Dashboard interactivo · Stock de IED recibido por la UE-27
==========================================================
Uso:  streamlit run app.py

Lee data/instock.parquet (generado por prepare_data.py).
Si el parquet no existe, intenta parsear las plantillas xlsx en
data/procesed_instock/.
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# ────────────────────────────────────────────────────────────────────────────
# Configuración de página
# ────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="IED UE-27 · Stock recibido",
    page_icon="🇪🇺",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ────────────────────────────────────────────────────────────────────────────
# Estilo (CSS) – tipografía, espaciados, tarjetas
# ────────────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Tipografía global */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"], [class*="st-"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    /* Ocultar branding Streamlit */
    #MainMenu, footer, [data-testid="stHeader"] { visibility: hidden; }
    /* Espaciado superior */
    .block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1400px; }
    /* Sidebar */
    [data-testid="stSidebar"] {
        background: #f8fafc;
        border-right: 1px solid #e2e8f0;
    }
    [data-testid="stSidebar"] .block-container { padding-top: 1.5rem; }
    /* Headings */
    h1 {
        color: #0f172a; font-weight: 700; letter-spacing: -0.025em;
        margin-bottom: 0.25rem;
    }
    h2, h3, h4 { color: #1e293b; font-weight: 600; letter-spacing: -0.01em; }
    /* Tabs elegantes */
    [data-baseweb="tab-list"] {
        gap: 6px; border-bottom: 1px solid #e2e8f0; padding-bottom: 0;
    }
    [data-baseweb="tab"] {
        background: transparent; border: none; border-radius: 8px 8px 0 0;
        padding: 10px 18px; color: #64748b; font-weight: 500;
        transition: all 0.15s ease;
    }
    [data-baseweb="tab"]:hover { background: #f1f5f9; color: #0f172a; }
    [aria-selected="true"][data-baseweb="tab"] {
        background: #ffffff; color: #2563eb;
        border-bottom: 2px solid #2563eb;
        font-weight: 600;
    }
    [data-baseweb="tab-highlight"] { display: none; }
    /* Tarjetas KPI propias */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.1rem 1.25rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
        height: 100%;
    }
    .kpi-label {
        color: #64748b; font-size: 0.82rem; font-weight: 500;
        text-transform: uppercase; letter-spacing: 0.05em;
        margin-bottom: 0.4rem;
    }
    .kpi-value {
        color: #0f172a; font-size: 1.85rem; font-weight: 700;
        line-height: 1.1; letter-spacing: -0.025em;
    }
    .kpi-sub {
        color: #64748b; font-size: 0.85rem; font-weight: 400;
        margin-top: 0.35rem;
    }
    .kpi-pos { color: #059669; font-weight: 600; }
    .kpi-neg { color: #dc2626; font-weight: 600; }
    /* Banners */
    .banner {
        padding: 1rem 1.25rem; border-radius: 10px; margin: 1rem 0;
        font-size: 0.92rem;
    }
    .banner-warn {
        background: #fef3c7; border-left: 4px solid #f59e0b; color: #78350f;
    }
    .banner-info {
        background: #dbeafe; border-left: 4px solid #2563eb; color: #1e3a8a;
    }
    /* Subtítulo bajo título */
    .subtitle {
        color: #64748b; font-size: 1rem; font-weight: 400;
        margin-top: -0.5rem; margin-bottom: 1.5rem;
    }
    .subtitle .accent {
        color: #2563eb; font-weight: 600;
    }
    /* Caption Streamlit ajuste */
    [data-testid="stCaptionContainer"] { color: #94a3b8; }
    /* Selectbox más limpio */
    [data-baseweb="select"] > div { border-color: #e2e8f0; }
    /* Tabla sin bordes excesivos */
    [data-testid="stDataFrame"] { border-radius: 8px; overflow: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ────────────────────────────────────────────────────────────────────────────
# Tema Plotly
# ────────────────────────────────────────────────────────────────────────────
PALETTE = {
    "blue":   "#2563eb",
    "sky":    "#0ea5e9",
    "amber":  "#f59e0b",
    "green":  "#10b981",
    "purple": "#8b5cf6",
    "pink":   "#ec4899",
    "slate":  "#64748b",
    "navy":   "#0f172a",
}
REGION_COLOR = {
    "Europe":                          PALETTE["blue"],
    "Asia":                            PALETTE["green"],
    "North America":                   PALETTE["sky"],
    "Latin America and the Caribbean": PALETTE["purple"],
    "Africa":                          PALETTE["amber"],
    "Unspecified":                     PALETTE["slate"],
}

pio.templates["judith"] = go.layout.Template(
    layout=dict(
        font=dict(family="Inter, sans-serif", size=12, color="#1e293b"),
        plot_bgcolor="white",
        paper_bgcolor="white",
        colorway=[PALETTE["blue"], PALETTE["sky"], PALETTE["amber"],
                  PALETTE["green"], PALETTE["purple"], PALETTE["pink"]],
        xaxis=dict(showgrid=False, linecolor="#e2e8f0", ticks="",
                   title=dict(font=dict(size=12, color="#64748b"))),
        yaxis=dict(gridcolor="#f1f5f9", linecolor="#e2e8f0", ticks="",
                   title=dict(font=dict(size=12, color="#64748b"))),
        hoverlabel=dict(bgcolor="white", bordercolor="#e2e8f0",
                        font=dict(size=12, family="Inter, sans-serif")),
        margin=dict(l=10, r=10, t=40, b=10),
        legend=dict(font=dict(size=11), bgcolor="rgba(0,0,0,0)"),
    )
)
pio.templates.default = "judith"

# ────────────────────────────────────────────────────────────────────────────
# Datos
# ────────────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).parent
PARQUET = ROOT / "data" / "instock.parquet"

COUNTRIES_NO_2024 = {
    "Croatia", "Cyprus", "Czechia", "Denmark", "Germany", "Ireland",
    "Italy", "Malta", "Netherlands", "Romania", "Slovakia", "Sweden",
}

EU27 = [
    "Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia",
    "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
    "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg",
    "Malta", "Netherlands", "Poland", "Portugal", "Romania", "Slovakia",
    "Slovenia", "Spain", "Sweden",
]


@st.cache_data(show_spinner="Cargando datos…")
def load_data() -> pd.DataFrame:
    if PARQUET.exists():
        return pd.read_parquet(PARQUET)
    st.error(
        f"No encuentro {PARQUET.relative_to(ROOT)}. "
        "Ejecuta primero `python prepare_data.py`."
    )
    st.stop()


def fmt_musd(x, decimals=0):
    """Formatea un valor en millones USD con separador de miles."""
    if x is None or pd.isna(x):
        return "—"
    if abs(x) >= 1e6:
        return f"{x/1e6:,.{decimals}f} bn"
    return f"{x:,.{decimals}f}"


df_all = load_data()

# ────────────────────────────────────────────────────────────────────────────
# Sidebar – filtros
# ────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Filtros")

    countries_avail = sorted(df_all["country"].unique())
    if "UE 27" in countries_avail:
        countries_avail = ["UE 27"] + [c for c in countries_avail if c != "UE 27"]

    country_sel = st.selectbox(
        "País destino",
        countries_avail,
        index=0,
        help="Receptor de la inversión extranjera directa.",
    )

    years_avail = sorted(df_all["year"].unique())
    default_year = 2022 if 2022 in years_avail else years_avail[-1]
    year_sel = st.selectbox(
        "Año",
        years_avail,
        index=years_avail.index(default_year),
        help="Año de referencia del stock.",
    )

    st.divider()

    st.markdown(
        """
        <div style='color:#64748b; font-size:0.85rem; line-height:1.5;'>
        <strong>Stock</strong> = saldo acumulado de IED recibido a fin de año,
        en millones de dólares.<br><br>
        <strong>Fuente:</strong> UNCTAD WIR · plantillas instock procesadas.
        </div>
        """,
        unsafe_allow_html=True,
    )

# ────────────────────────────────────────────────────────────────────────────
# Cabecera y banner de calibración
# ────────────────────────────────────────────────────────────────────────────
st.markdown("# Stock de IED recibido")
st.markdown(
    f"<div class='subtitle'>Destino: <span class='accent'>{country_sel}</span> "
    f"&nbsp;·&nbsp; Año de referencia: <span class='accent'>{year_sel}</span></div>",
    unsafe_allow_html=True,
)

if year_sel == 2024:
    if country_sel == "UE 27":
        st.markdown(
            "<div class='banner banner-warn'>"
            "<strong>Aviso de comparabilidad — 2024.</strong> "
            "12 de los 27 estados miembros aún no han publicado datos para 2024 "
            "(entre ellos Alemania, Países Bajos e Irlanda). El agregado UE-27 "
            "para este año está fuertemente subestimado y no es comparable con "
            "la serie histórica."
            "</div>",
            unsafe_allow_html=True,
        )
    elif country_sel in COUNTRIES_NO_2024:
        st.markdown(
            f"<div class='banner banner-warn'>"
            f"<strong>{country_sel} sin datos 2024.</strong> "
            f"La fila <em>World</em> de la fuente está a cero. Considera el año "
            f"2022 como referencia más reciente con cobertura completa."
            "</div>",
            unsafe_allow_html=True,
        )

# ────────────────────────────────────────────────────────────────────────────
# Filtros y métricas globales
# ────────────────────────────────────────────────────────────────────────────
df_country = df_all[df_all["country"] == country_sel].copy()
df_year = df_country[df_country["year"] == year_sel].copy()


def get_value(name: str, year: int) -> float:
    s = df_country.loc[
        (df_country["economy"] == name) & (df_country["year"] == year),
        "value",
    ]
    return float(s.iloc[0]) if len(s) else float("nan")


total_now = get_value("World", year_sel)
total_2010 = get_value("World", 2010)
eu_now = get_value("European Union", year_sel)

# Top origin (excluyendo agregados)
leaves_year = df_year[~df_year["is_aggregate"]].sort_values("value", ascending=False)
top_origin_row = leaves_year.iloc[0] if len(leaves_year) else None

# % UE
pct_eu = (eu_now / total_now * 100) if (total_now and total_now > 0) else None

# KPIs como tarjetas custom
def kpi_card(label, value, sub=None, color_class=""):
    sub_html = f"<div class='kpi-sub {color_class}'>{sub}</div>" if sub else ""
    return f"""
        <div class='kpi-card'>
            <div class='kpi-label'>{label}</div>
            <div class='kpi-value'>{value}</div>
            {sub_html}
        </div>
    """


k1, k2, k3, k4 = st.columns(4)

with k1:
    if pd.isna(total_now) or total_now == 0:
        st.markdown(kpi_card("Stock total", "—", "Sin dato publicado"),
                    unsafe_allow_html=True)
    else:
        st.markdown(
            kpi_card("Stock total recibido",
                     f"{total_now:,.0f}",
                     "millones USD"),
            unsafe_allow_html=True,
        )

with k2:
    if pd.notna(total_now) and pd.notna(total_2010) and total_2010 > 0 and total_now > 0:
        change = (total_now - total_2010) / total_2010 * 100
        cls = "kpi-pos" if change >= 0 else "kpi-neg"
        sign = "+" if change >= 0 else ""
        st.markdown(
            kpi_card(f"Variación 2010 → {year_sel}",
                     f"{sign}{change:.0f}%",
                     f"{total_2010:,.0f} → {total_now:,.0f} M USD",
                     cls),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(kpi_card(f"Variación 2010 → {year_sel}", "—"),
                    unsafe_allow_html=True)

with k3:
    if pct_eu is not None:
        st.markdown(
            kpi_card("Origen UE",
                     f"{pct_eu:.0f}%",
                     f"{eu_now:,.0f} M USD"),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(kpi_card("Origen UE", "—"), unsafe_allow_html=True)

with k4:
    if top_origin_row is not None and top_origin_row["value"] > 0:
        st.markdown(
            kpi_card("Mayor país origen",
                     top_origin_row["economy"],
                     f"{top_origin_row['value']:,.0f} M USD"),
            unsafe_allow_html=True,
        )
    else:
        st.markdown(kpi_card("Mayor país origen", "—"), unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ────────────────────────────────────────────────────────────────────────────
# Tabs principales
# ────────────────────────────────────────────────────────────────────────────
tab_pais, tab_comp, tab_calidad, tab_datos = st.tabs(
    ["Vista por país", "Comparativa entre países",
     "Calidad de datos", "Tabla de datos"]
)

# ============================================================================
# TAB 1 — VISTA POR PAÍS
# ============================================================================
with tab_pais:
    col_l, col_r = st.columns([5, 4])

    # ────────── Evolución temporal ──────────
    with col_l:
        st.markdown("##### Evolución del stock total recibido")

        df_world = (
            df_country[df_country["economy"] == "World"]
            .sort_values("year")
            [["year", "value"]]
        )

        if df_world.empty or df_world["value"].sum() == 0:
            st.info("Sin datos para representar la evolución.")
        else:
            df_plot = df_world[df_world["value"] > 0]

            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=df_plot["year"], y=df_plot["value"],
                mode="lines+markers",
                line=dict(color=PALETTE["blue"], width=2.5),
                marker=dict(size=8, color=PALETTE["blue"],
                            line=dict(color="white", width=2)),
                fill="tozeroy",
                fillcolor="rgba(37, 99, 235, 0.08)",
                hovertemplate="<b>%{x}</b><br>%{y:,.0f} M USD<extra></extra>",
                name="Stock",
            ))
            # marcador del año seleccionado
            sel_val = df_plot[df_plot["year"] == year_sel]
            if not sel_val.empty:
                fig.add_trace(go.Scatter(
                    x=sel_val["year"], y=sel_val["value"],
                    mode="markers",
                    marker=dict(size=14, color=PALETTE["amber"],
                                line=dict(color="white", width=2.5)),
                    hovertemplate="<b>Año seleccionado</b><br>%{x}: %{y:,.0f} M USD"
                                  "<extra></extra>",
                    showlegend=False,
                ))

            fig.update_layout(
                height=320,
                yaxis_title="Millones USD",
                xaxis_title=None,
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True)

    # ────────── Composición regional ──────────
    with col_r:
        st.markdown("##### Composición por región de origen")

        # Agregar valor por región (nivel 2)
        regions = (
            df_year[df_year["level"] == 2]
            .groupby("economy", as_index=False)["value"].sum()
            .rename(columns={"economy": "region"})
        )
        regions = regions[regions["value"] > 0].sort_values("value", ascending=False)

        if regions.empty:
            st.info("Sin datos regionales.")
        else:
            fig = go.Figure(go.Pie(
                labels=regions["region"], values=regions["value"],
                hole=0.55, sort=False,
                marker=dict(
                    colors=[REGION_COLOR.get(r, PALETTE["slate"])
                            for r in regions["region"]],
                    line=dict(color="white", width=2),
                ),
                textinfo="percent",
                textfont=dict(color="white", size=12, family="Inter"),
                hovertemplate="<b>%{label}</b><br>%{value:,.0f} M USD"
                              "<br>%{percent}<extra></extra>",
            ))
            fig.update_layout(
                height=320,
                showlegend=True,
                legend=dict(orientation="v", yanchor="middle", y=0.5,
                            xanchor="left", x=1.05, font=dict(size=11)),
                margin=dict(l=0, r=0, t=20, b=0),
            )
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ────────── Top economías de origen ──────────
    st.markdown("##### Principales economías de origen")

    leaves = df_year[~df_year["is_aggregate"] & (df_year["value"] > 0)]
    top_n = leaves.nlargest(15, "value")

    if top_n.empty:
        st.info("Sin datos de economías de origen para este año.")
    else:
        # Color por región
        colors = [REGION_COLOR.get(r, PALETTE["slate"]) for r in top_n["region"]]
        # ordenar de menor a mayor para barras horizontales (lectura natural)
        top_n_sorted = top_n.sort_values("value")

        fig = go.Figure(go.Bar(
            x=top_n_sorted["value"],
            y=top_n_sorted["economy"],
            orientation="h",
            marker=dict(
                color=[REGION_COLOR.get(r, PALETTE["slate"])
                       for r in top_n_sorted["region"]],
                line=dict(color="rgba(0,0,0,0)", width=0),
            ),
            text=[f"{v:,.0f}" for v in top_n_sorted["value"]],
            textposition="outside",
            textfont=dict(size=11, color="#475569"),
            hovertemplate="<b>%{y}</b><br>"
                          "%{x:,.0f} M USD<br>"
                          "<extra></extra>",
        ))
        fig.update_layout(
            height=max(380, 26 * len(top_n_sorted) + 60),
            xaxis_title="Stock recibido (M USD)",
            yaxis_title=None,
            margin=dict(l=10, r=80, t=10, b=40),
            showlegend=False,
        )
        st.plotly_chart(fig, use_container_width=True)

        # Leyenda de regiones manual y discreta
        regions_in_view = top_n_sorted["region"].dropna().unique()
        if len(regions_in_view):
            chips = " &nbsp; ".join(
                f"<span style='display:inline-block; width:10px; height:10px; "
                f"background:{REGION_COLOR.get(r, PALETTE['slate'])}; "
                f"border-radius:2px; margin-right:6px;'></span>{r}"
                for r in regions_in_view
            )
            st.markdown(
                f"<div style='color:#64748b; font-size:0.85rem; "
                f"margin-top:-1rem;'>{chips}</div>",
                unsafe_allow_html=True,
            )

# ============================================================================
# TAB 2 — COMPARATIVA
# ============================================================================
with tab_comp:
    col_top1, col_top2 = st.columns([2, 3])

    with col_top1:
        default_comp = ["Germany", "France", "Spain", "Italy", "Netherlands"]
        countries_for_comp = [c for c in countries_avail if c != "UE 27"]
        sel_comp = st.multiselect(
            "Países a comparar",
            countries_for_comp,
            default=[c for c in default_comp if c in countries_for_comp],
            help="Selecciona 2-8 países para comparar.",
        )

    with col_top2:
        st.markdown("&nbsp;", unsafe_allow_html=True)
        if year_sel == 2024 and any(c in COUNTRIES_NO_2024 for c in sel_comp):
            missing = [c for c in sel_comp if c in COUNTRIES_NO_2024]
            st.markdown(
                f"<div class='banner banner-warn' style='margin-top:0;'>"
                f"En 2024 sin dato: <strong>{', '.join(missing)}</strong>"
                f"</div>",
                unsafe_allow_html=True,
            )

    if not sel_comp:
        st.info("Selecciona al menos un país para comparar.")
    else:
        df_comp = df_all[
            df_all["country"].isin(sel_comp)
            & (df_all["economy"] == "World")
        ].copy()

        col_a, col_b = st.columns(2)

        # ────────── Evolución comparada ──────────
        with col_a:
            st.markdown("##### Evolución del stock total recibido")

            df_evol = df_comp[df_comp["value"] > 0].sort_values(["country", "year"])

            fig = px.line(
                df_evol,
                x="year", y="value", color="country",
                markers=True,
            )
            fig.update_traces(
                line=dict(width=2.2),
                marker=dict(size=7, line=dict(color="white", width=1.5)),
                hovertemplate="<b>%{fullData.name}</b><br>"
                              "%{x}: %{y:,.0f} M USD<extra></extra>",
            )
            fig.update_layout(
                height=380,
                yaxis_title="M USD",
                xaxis_title=None,
                legend=dict(orientation="h", yanchor="bottom", y=-0.25,
                            xanchor="center", x=0.5, title=None),
            )
            st.plotly_chart(fig, use_container_width=True)

        # ────────── Ranking en el año seleccionado ──────────
        with col_b:
            st.markdown(f"##### Ranking en {year_sel}")
            df_rank = (
                df_comp[df_comp["year"] == year_sel]
                .sort_values("value", ascending=True)
            )

            if df_rank.empty or df_rank["value"].sum() == 0:
                st.info("Sin datos para el año seleccionado.")
            else:
                fig = go.Figure(go.Bar(
                    x=df_rank["value"], y=df_rank["country"],
                    orientation="h",
                    marker=dict(color=PALETTE["blue"]),
                    text=[f"{v:,.0f}" for v in df_rank["value"]],
                    textposition="outside",
                    textfont=dict(size=11, color="#475569"),
                    hovertemplate="<b>%{y}</b><br>%{x:,.0f} M USD"
                                  "<extra></extra>",
                ))
                fig.update_layout(
                    height=380,
                    xaxis_title="M USD",
                    yaxis_title=None,
                    margin=dict(l=10, r=80, t=10, b=40),
                    showlegend=False,
                )
                st.plotly_chart(fig, use_container_width=True)

        # ────────── Composición regional comparada ──────────
        st.markdown("##### Composición regional del stock por país (%)")

        df_reg = df_all[
            df_all["country"].isin(sel_comp)
            & (df_all["level"] == 2)
            & (df_all["year"] == year_sel)
        ].copy()

        if df_reg.empty or df_reg["value"].sum() == 0:
            st.info("Sin datos regionales para el año seleccionado.")
        else:
            # Total por país para normalizar
            totals = df_reg.groupby("country")["value"].sum().to_dict()
            df_reg["pct"] = df_reg.apply(
                lambda r: r["value"] / totals[r["country"]] * 100
                if totals.get(r["country"], 0) > 0 else 0,
                axis=1,
            )

            # Pivot
            df_pivot = df_reg.pivot_table(
                index="country", columns="economy", values="pct", fill_value=0,
            )
            # Orden columnas por color/tamaño
            region_order = [r for r in
                            ["Europe", "Asia", "North America",
                             "Latin America and the Caribbean", "Africa"]
                            if r in df_pivot.columns]
            df_pivot = df_pivot[region_order]

            fig = go.Figure()
            for region in region_order:
                fig.add_trace(go.Bar(
                    name=region,
                    y=df_pivot.index,
                    x=df_pivot[region],
                    orientation="h",
                    marker=dict(color=REGION_COLOR.get(region, PALETTE["slate"])),
                    hovertemplate=("<b>%{y}</b><br>"
                                   f"{region}: %{{x:.1f}}%"
                                   "<extra></extra>"),
                ))
            fig.update_layout(
                barmode="stack",
                height=max(220, 38 * len(df_pivot) + 80),
                xaxis=dict(title="% del stock total", ticksuffix="%",
                           range=[0, 100]),
                yaxis_title=None,
                legend=dict(orientation="h", yanchor="bottom", y=-0.2,
                            xanchor="center", x=0.5, title=None),
                margin=dict(l=10, r=10, t=10, b=40),
            )
            st.plotly_chart(fig, use_container_width=True)


# ============================================================================
# TAB 3 — CALIDAD DE DATOS
# ============================================================================
with tab_calidad:
    st.markdown("##### Cobertura por país y año (fila *World*)")
    st.markdown(
        "<div style='color:#64748b; font-size:0.9rem; margin-top:-0.5rem;'>"
        "Verde = dato publicado &nbsp;·&nbsp; Rojo = cero o vacío"
        "</div>",
        unsafe_allow_html=True,
    )

    df_world_all = (
        df_all[(df_all["economy"] == "World") & (df_all["country"] != "UE 27")]
        .pivot_table(index="country", columns="year",
                     values="value", fill_value=0)
    )
    df_world_all = df_world_all.reindex(
        sorted(df_world_all.index), axis=0
    )

    # Construir matriz binaria
    mat = (df_world_all > 0).astype(int).values
    countries = df_world_all.index.tolist()
    years_sorted = sorted(df_world_all.columns.tolist())

    # Texto con valores
    text_mat = [
        [f"{df_world_all.loc[c, y]:,.0f}" if df_world_all.loc[c, y] > 0
         else "—" for y in years_sorted]
        for c in countries
    ]

    fig = go.Figure(go.Heatmap(
        z=mat,
        x=[str(y) for y in years_sorted],
        y=countries,
        text=text_mat,
        texttemplate="%{text}",
        textfont={"size": 10, "color": "#1e293b"},
        colorscale=[[0, "#fee2e2"], [1, "#d1fae5"]],
        showscale=False,
        hovertemplate="<b>%{y}</b> · %{x}<br>"
                      "Stock = %{text} M USD<extra></extra>",
        xgap=2, ygap=2,
    ))
    fig.update_layout(
        height=max(420, 22 * len(countries) + 60),
        xaxis=dict(side="top"),
        yaxis=dict(autorange="reversed"),
        margin=dict(l=10, r=10, t=40, b=10),
    )
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("##### Países sin dato 2024")
    n_missing = len(COUNTRIES_NO_2024)

    bars = pd.DataFrame({
        "country": list(COUNTRIES_NO_2024),
        "value_2022": [
            df_all[(df_all["country"] == c) & (df_all["year"] == 2022)
                   & (df_all["economy"] == "World")]["value"].sum()
            for c in COUNTRIES_NO_2024
        ],
    }).sort_values("value_2022", ascending=True)

    col_l, col_r = st.columns([3, 2])

    with col_l:
        fig = go.Figure(go.Bar(
            x=bars["value_2022"], y=bars["country"], orientation="h",
            marker=dict(color=PALETTE["amber"]),
            text=[f"{v:,.0f}" for v in bars["value_2022"]],
            textposition="outside", textfont=dict(size=11, color="#475569"),
            hovertemplate="<b>%{y}</b><br>2022: %{x:,.0f} M USD"
                          "<extra></extra>",
        ))
        fig.update_layout(
            height=max(320, 28 * n_missing + 40),
            xaxis_title="Stock 2022 (M USD)",
            yaxis_title=None,
            margin=dict(l=10, r=80, t=10, b=40),
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_r:
        total_missing_2022 = bars["value_2022"].sum()
        total_eu_2022 = df_all[
            (df_all["country"] == "UE 27") & (df_all["year"] == 2022)
            & (df_all["economy"] == "World")
        ]["value"].sum()
        share = total_missing_2022 / total_eu_2022 * 100 if total_eu_2022 else 0

        st.markdown(
            f"""
            <div class='banner banner-info'>
            <strong>{n_missing} de 27 países</strong> aún no han publicado
            datos de stock para 2024. En conjunto, representaban
            <strong>{share:.0f}%</strong> del stock UE-27 en 2022.<br><br>
            Las economías ausentes incluyen los principales hubs
            financieros (Países Bajos, Irlanda, Luxemburgo aparte) y
            grandes receptores (Alemania, Italia, Suecia), así que
            cualquier comparación con la serie histórica está fuertemente
            sesgada a la baja.
            </div>
            """,
            unsafe_allow_html=True,
        )

# ============================================================================
# TAB 4 — TABLA DE DATOS
# ============================================================================
with tab_datos:
    st.markdown("##### Datos detallados")

    col_f1, col_f2, col_f3 = st.columns(3)
    with col_f1:
        ver_agregados = st.checkbox(
            "Incluir agregados (World, Europe, …)", value=False
        )
    with col_f2:
        solo_no_cero = st.checkbox("Excluir ceros", value=True)
    with col_f3:
        ordenar_por = st.selectbox(
            "Ordenar por",
            ["Valor descendente", "Valor ascendente",
             "Economía (A-Z)", "Año"],
            index=0,
        )

    df_show = df_year.copy()
    if not ver_agregados:
        df_show = df_show[~df_show["is_aggregate"]]
    if solo_no_cero:
        df_show = df_show[df_show["value"] != 0]

    if ordenar_por == "Valor descendente":
        df_show = df_show.sort_values("value", ascending=False)
    elif ordenar_por == "Valor ascendente":
        df_show = df_show.sort_values("value", ascending=True)
    elif ordenar_por == "Economía (A-Z)":
        df_show = df_show.sort_values("economy")
    else:
        df_show = df_show.sort_values(["year", "economy"])

    df_show = df_show[
        ["economy", "region", "value", "year", "is_aggregate"]
    ].rename(columns={
        "economy": "Economía origen",
        "region": "Región",
        "value": "Stock (M USD)",
        "year": "Año",
        "is_aggregate": "Agregado",
    })

    st.dataframe(
        df_show,
        use_container_width=True, hide_index=True,
        column_config={
            "Stock (M USD)": st.column_config.NumberColumn(format="%.0f"),
            "Agregado": st.column_config.CheckboxColumn(),
        },
        height=520,
    )

    # Descarga
    csv = df_show.to_csv(index=False).encode("utf-8")
    st.download_button(
        f"⬇  Descargar {country_sel}_{year_sel}.csv",
        csv,
        file_name=f"{country_sel.replace(' ', '_')}_{year_sel}_instock.csv",
        mime="text/csv",
    )

    csv_full = (
        df_country.drop(columns=["country"])
        .to_csv(index=False).encode("utf-8")
    )
    st.download_button(
        f"⬇  Descargar {country_sel} todos los años.csv",
        csv_full,
        file_name=f"{country_sel.replace(' ', '_')}_instock_completo.csv",
        mime="text/csv",
    )
