# crimen_app.py
# ============================================================
#  DASHBOARD — Crimen en Los Ángeles: ¿dónde, cuándo y qué ocurre?
#  Examen final · Hito 2 · versión 3.0.0
#  Felipe Farías · Benjamín Godoy — Visualización de la Información, UDD
#  Ejecutar:  streamlit run crimen_app.py
#
#  Misma estructura que tips_app.py: el script se ejecuta de ARRIBA
#  A ABAJO cada vez que el usuario mueve un filtro.
# ============================================================

import pandas as pd
import plotly.express as px
import streamlit as st

# ── 1. CONFIGURACIÓN DE LA PÁGINA ────────────────────────────
st.set_page_config(
    page_title="Crimen en Los Ángeles",
    layout="wide",
)

# ── 2. PALETA DE COLORES Y ESTILO COMPARTIDO ─────────────────
# La misma categoría tiene siempre el mismo color en todos los gráficos.
COLOR_GRAVEDAD = {"Grave": "#B9544A", "Otros": "#3A3E48"}
COLOR_SEXO     = {"Mujer": "#D4877A", "Hombre": "#3A3E48", "Desconocido": "#E8C79A"}
COLOR_ARMA     = {"Con arma": "#B9544A", "Sin arma": "#E8C79A"}
COLOR_ARRESTO  = {"Sí": "#B9544A", "No": "#3A3E48"}
COLORES        = {"Gravedad": COLOR_GRAVEDAD, "Sexo": COLOR_SEXO, "Arma": COLOR_ARMA, "Arresto": COLOR_ARRESTO}
ESCALA         = "YlOrRd"                       # escala continua de todo el dashboard
ORDEN_DIAS     = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
CENTRO         = {"lat": 34.05, "lon": -118.35}   # vista inicial del mapa

LAYOUT = dict(
    plot_bgcolor="white", paper_bgcolor="white",
    font=dict(family="Inter,Arial,sans-serif", size=12),
    margin=dict(t=50, b=40, l=50, r=20),
    legend=dict(orientation="h", y=-0.2),
    hoverlabel=dict(bgcolor="white", font_size=12),
)

# ── 3. CARGAR Y PREPARAR LOS DATOS ───────────────────────────
# @st.cache_data: lee el CSV UNA sola vez y guarda el resultado.
# Sin esta línea se volvería a leer en cada clic de un filtro.
@st.cache_data
def cargar_datos():
    # Datos limpios del Certamen 2 (muestra de 200.000 delitos, random_state=42)
    df = pd.read_csv("data/crimen_la_limpio.csv", parse_dates=["Fecha"])

    # Columnas de fecha y etiquetas en español (pandas puro)
    df["Año"] = df["Fecha"].dt.year
    df["Mes"] = df["Fecha"].dt.to_period("M").dt.to_timestamp()
    df["Día"] = df["Fecha"].dt.dayofweek.map(dict(enumerate(ORDEN_DIAS)))
    df["Gravedad"] = df["Gravedad"].map({1: "Grave", 2: "Otros"})
    df["Sexo"] = df["Sexo"].map({"F": "Mujer", "M": "Hombre"}).fillna("Desconocido")
    df["Arma"] = df["Arma"].map({1: "Con arma", 0: "Sin arma"})
    df["Arresto"] = df["Arresto"].map({1: "Sí", 0: "No"})

    # Delitos agrupados: los 8 más frecuentes y el resto como "OTROS" (para el sunburst)
    top8 = df["Delito"].value_counts().head(8).index
    df["Delito (top 8)"] = df["Delito"].where(df["Delito"].isin(top8), "OTROS")
    return df

df = cargar_datos()

# ── 4. SIDEBAR — FILTROS GLOBALES ────────────────────────────
with st.sidebar:
    st.title("Crimen en LA")
    st.caption("Filtros globales — afectan todos los KPIs y gráficos")

    # slider de rango → tupla (año mínimo, año máximo)
    año_min, año_max = st.slider(
        "Años",
        min_value=int(df["Año"].min()),
        max_value=int(df["Año"].max()),
        value=(int(df["Año"].min()), int(df["Año"].max())),
    )

    # multiselect → varias zonas a la vez
    zonas_todas = sorted(df["Zona"].unique())
    zonas = st.multiselect("Zona policial", options=zonas_todas, default=zonas_todas)

    # radio → una sola opción
    gravedad = st.radio("Gravedad del delito", options=["Todos", "Grave", "Otros"])

    st.divider()
    st.caption(f"Dataset: {len(df):,} delitos (muestra 2016–2019, random_state=42)")
    st.caption("Versión 3.0.0")

# ── 5. APLICAR LOS FILTROS (pandas puro) ─────────────────────
mask = df["Año"].between(año_min, año_max) & df["Zona"].isin(zonas)
if gravedad != "Todos":
    mask &= df["Gravedad"] == gravedad

dff = df[mask]  # dff = "dataframe filtrado"

# ── 6. ENCABEZADO Y PREGUNTA DEL DASHBOARD ───────────────────
st.title("Crimen en Los Ángeles: ¿dónde, cuándo y qué ocurre?")
st.markdown("**Pregunta:** ¿en qué zonas, en qué momentos y qué tipos de delito concentran la actividad criminal "
            "en Los Ángeles entre 2016 y 2019? Pensado para quienes planifican el patrullaje y la prevención.")
st.caption(f"Mostrando {len(dff):,} de {len(df):,} delitos con los filtros aplicados")

# Si el filtro deja la tabla vacía, avisamos y detenemos la app
if dff.empty:
    st.warning("No hay delitos para los filtros seleccionados. Ajusta el panel lateral.")
    st.stop()

# ── 7. KPIs (TARJETAS DE MÉTRICAS) ───────────────────────────
k1, k2, k3, k4 = st.columns(4)

pct_arma       = (dff["Arma"] == "Con arma").mean() * 100
pct_arresto    = (dff["Arresto"] == "Sí").mean() * 100
arresto_global = (df["Arresto"] == "Sí").mean() * 100   # referencia SIN filtros

k1.metric("Delitos", f"{len(dff):,}", delta=f"{len(dff) / len(df) * 100:.0f}% del total", delta_color="off")
k2.metric("Edad mediana de la víctima", f"{dff['Edad'].median():.0f} años")
k3.metric("Delitos con arma", f"{pct_arma:.1f}%")
k4.metric("Delitos con arresto", f"{pct_arresto:.1f}%",
          delta=f"{pct_arresto - arresto_global:+.1f} pts vs total")

st.divider()

# ── 8. PESTAÑAS ──────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs(["Dónde", "Cuándo", "Qué y a quiénes", "Perfiles"])

# ---------- 8.1 DÓNDE: MAPAS ----------
with tab1:
    df_mapa = dff.dropna(subset=["LAT", "LON"])
    st.caption(f"Se excluyen {len(dff) - len(df_mapa):,} delitos con coordenadas inválidas "
               "(0, 0 o fuera de Los Ángeles). Mapas con una muestra de hasta 20.000 puntos (random_state=42).")
    muestra = df_mapa.sample(min(20000, len(df_mapa)), random_state=42)

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Mapa de puntos")
        # CONTROL LOCAL: este selectbox solo afecta a este mapa
        color_por = st.selectbox("Colorear por", ["Gravedad", "Arma", "Arresto", "Sexo"], key="sel_color")
        fig = px.scatter_map(
            muestra, lat="LAT", lon="LON", color=color_por, color_discrete_map=COLORES[color_por],
            hover_name="Delito",
            hover_data={"Zona": True, "Fecha": "|%d-%m-%Y", "Hora": True, "Edad": True,
                        "Arma": True, "Arresto": True, "LAT": False, "LON": False},
            center=CENTRO, zoom=9, opacity=0.5, height=520,
        )
        fig.update_layout(**LAYOUT, map_style="open-street-map")
        st.plotly_chart(fig, width="stretch")
        st.markdown("**Lectura:** los puntos cubren casi toda la ciudad, pero se apiñan en el centro (Downtown) y el sur "
                    "(77th Street, Southwest). Hay pocos en los cerros del norte y en el borde oeste. "
                    "Al colorear por *Arma* o *Arresto* se ve que los delitos con arma también se concentran en el sur.")

    with col2:
        st.subheader("Mapa de densidad")
        fig = px.density_map(
            muestra, lat="LAT", lon="LON", radius=2, center=CENTRO, zoom=9, height=575,
            color_continuous_scale=ESCALA, hover_data={"Zona": True},
            labels={"Zona": "Zona policial"},
        )
        fig.update_layout(**LAYOUT, map_style="open-street-map", coloraxis_colorbar_title="Densidad")
        st.plotly_chart(fig, width="stretch")
        st.markdown("**Lectura:** el foco más intenso está en el eje centro–sur (Central, 77th Street, Southwest) y hay focos "
                    "secundarios en Hollywood y el Valle. El Valle de San Fernando y Harbor tienen menor densidad. "
                    "**Implica** priorizar el patrullaje en el eje centro–sur.")

# ---------- 8.2 CUÁNDO ----------
with tab2:
    col3, col4 = st.columns(2)

    with col3:
        st.subheader("Delitos por mes")
        r_mes = dff.groupby(["Mes", "Gravedad"]).size().reset_index(name="Delitos")
        r_mes["% del mes"] = (r_mes["Delitos"] / r_mes.groupby("Mes")["Delitos"].transform("sum") * 100).round(1)
        fig = px.line(r_mes, x="Mes", y="Delitos", color="Gravedad", markers=True,
                      color_discrete_map=COLOR_GRAVEDAD,
                      hover_name="Gravedad", hover_data={"Mes": "|%B %Y", "Delitos": ":,", "% del mes": True, "Gravedad": False},
                      labels={"Delitos": "Cantidad de delitos", "Mes": "Mes"})
        fig.update_layout(**LAYOUT)
        st.plotly_chart(fig, width="stretch")

    with col4:
        st.subheader("Día de la semana × hora")
        fig = px.density_heatmap(dff, x="Hora", y="Día", nbinsx=24, color_continuous_scale=ESCALA,
                                 category_orders={"Día": ORDEN_DIAS},
                                 labels={"Hora": "Hora del día (0-23 h)", "Día": "Día de la semana"})
        fig.update_traces(hovertemplate="<b>%{y}</b> a las %{x}:00 h<br>Delitos: %{z:,}<extra></extra>")
        fig.update_layout(**LAYOUT, coloraxis_colorbar_title="Delitos")
        st.plotly_chart(fig, width="stretch")

# ---------- 8.3 QUÉ Y A QUIÉNES ----------
with tab3:
    col5, col6 = st.columns([3, 2])

    with col5:
        st.subheader("Top 10 tipos de delito")
        r_top = dff["Delito"].value_counts().head(10).reset_index()
        r_top.columns = ["Delito", "Delitos"]
        r_top["% del total"] = (r_top["Delitos"] / len(dff) * 100).round(1)
        fig = px.bar(r_top, x="Delitos", y="Delito", orientation="h",
                     hover_name="Delito", hover_data={"Delito": False, "Delitos": ":,", "% del total": True},
                     color_discrete_sequence=["#B9544A"],
                     labels={"Delitos": "Cantidad de delitos", "Delito": "Tipo de delito"})
        fig.update_layout(**LAYOUT, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig, width="stretch")

    with col6:
        st.subheader("Arresto con y sin arma")
        r_arma = dff.groupby("Arma").agg(Delitos=("Arresto", "size"),
                                         Arrestos=("Arresto", lambda s: (s == "Sí").sum())).reset_index()
        r_arma["% arresto"] = (r_arma["Arrestos"] / r_arma["Delitos"] * 100).round(1)
        fig = px.bar(r_arma, x="Arma", y="% arresto", color="Arma", text="% arresto",
                     color_discrete_map=COLOR_ARMA,
                     hover_name="Arma", hover_data={"Arma": False, "Delitos": ":,", "Arrestos": ":,", "% arresto": True},
                     labels={"Arma": "Uso de arma", "% arresto": "Delitos con arresto (%)"})
        fig.update_layout(**LAYOUT, showlegend=False)
        st.plotly_chart(fig, width="stretch")

    st.subheader("Edad de las víctimas")
    fig = px.histogram(dff[dff["Sexo"] != "Desconocido"], x="Edad", color="Sexo", nbins=40, opacity=0.7,
                       barmode="overlay", color_discrete_map=COLOR_SEXO,
                       labels={"Edad": "Edad de la víctima (años)"})
    fig.update_traces(hovertemplate="<b>%{fullData.name}</b><br>Edad: %{x} años<br>Víctimas: %{y:,}<extra></extra>")
    fig.update_layout(**LAYOUT, yaxis_title="Cantidad de víctimas")
    st.plotly_chart(fig, width="stretch")

# ---------- 8.4 PERFILES: JERÁRQUICO, MULTIDIMENSIONAL Y POLAR ----------
with tab4:
    col7, col8 = st.columns(2)

    with col7:
        st.subheader("¿Qué delitos hay dentro de cada tipo? (sunburst)")
        # path = niveles de la jerarquía (del centro hacia afuera); values = tamaño de cada sector
        r_sun = dff.groupby(["Gravedad", "Arma", "Delito (top 8)"]).agg(
            Delitos=("Delito", "size"),
            Arresto=("Arresto", lambda s: round((s == "Sí").mean() * 100, 1)),
            Edad=("Edad", "median"),
        ).reset_index()
        fig = px.sunburst(r_sun, path=["Gravedad", "Arma", "Delito (top 8)"], values="Delitos",
                          color="Gravedad", color_discrete_map={**COLOR_GRAVEDAD, "(?)": "#E8C79A"},
                          hover_data={"Arresto": True, "Edad": True},
                          labels={"Arresto": "% arresto", "Edad": "Edad mediana (años)"},
                          height=520)
        fig.update_traces(insidetextorientation="radial")
        fig.update_layout(**LAYOUT)
        st.plotly_chart(fig, width="stretch")
        st.caption("Centro: gravedad → anillo medio: uso de arma → anillo externo: tipo de delito. Haz clic en un sector para ampliarlo.")

    with col8:
        st.subheader("¿Cómo se combinan las características? (categorías paralelas)")
        df_par = dff.dropna(subset=["Edad"])
        df_par = df_par[df_par["Sexo"] != "Desconocido"].sample(min(15000, len(df_par)), random_state=42)
        fig = px.parallel_categories(df_par, dimensions=["Gravedad", "Arma", "Sexo", "Arresto"],
                                     color="Edad", color_continuous_scale=ESCALA,
                                     labels={"Edad": "Edad (años)"}, height=520)
        fig.update_traces(hoveron="color", hoverinfo="count+probability",
                          line={"colorbar": {"title": "Edad (años)"}})
        fig.update_layout(**LAYOUT)
        st.plotly_chart(fig, width="stretch")
        st.caption("Cada banda es un grupo de delitos con la misma combinación; el color continuo es la edad de la víctima. "
                   "Muestra de 15.000 delitos (random_state=42).")

    st.subheader("Perfil de las zonas (radar)")
    # CONTROL LOCAL: solo afecta al radar
    top_zonas = dff["Zona"].value_counts().head(3).index.tolist()
    zonas_radar = st.multiselect("Zonas a comparar", options=sorted(dff["Zona"].unique()),
                                 default=top_zonas, key="radar_zonas")
    if zonas_radar:
        d = dff[dff["Zona"].isin(zonas_radar)]
        perfil = d.groupby("Zona").agg(**{
            "% grave": ("Gravedad", lambda s: (s == "Grave").mean() * 100),
            "% con arma": ("Arma", lambda s: (s == "Con arma").mean() * 100),
            "% con arresto": ("Arresto", lambda s: (s == "Sí").mean() * 100),
            "% de noche (20-5 h)": ("Hora", lambda s: ((s >= 20) | (s < 6)).mean() * 100),
            "% víctima mujer": ("Sexo", lambda s: (s == "Mujer").mean() * 100),
        }).round(1).reset_index()
        radar = perfil.melt(id_vars="Zona", var_name="Indicador", value_name="Porcentaje")
        fig = px.line_polar(radar, r="Porcentaje", theta="Indicador", color="Zona", line_close=True,
                            color_discrete_sequence=["#B9544A", "#3A3E48", "#E8A33D", "#5B8DB8", "#7A9E6B"],
                            markers=True, hover_name="Zona", hover_data={"Zona": False, "Porcentaje": ":.1f"},
                            labels={"Porcentaje": "% de los delitos de la zona"}, height=480)
        fig.update_traces(fill="toself", opacity=0.55)
        tope = min(100, radar["Porcentaje"].max() * 1.15)
        fig.update_layout(**LAYOUT, polar=dict(radialaxis=dict(ticksuffix="%", range=[0, tope], angle=90, tickangle=90)))
        st.plotly_chart(fig, width="stretch")
        st.caption("Cada eje es un porcentaje calculado dentro de la zona (de 0 a 100 %), así todas las zonas se comparan en la misma escala.")
    else:
        st.info("Elige al menos una zona para ver su perfil.")

# ── 9. HALLAZGOS PRINCIPALES (coherentes con el Certamen 2) ──
st.divider()
st.subheader("Hallazgos principales")
st.markdown("""
1. **Dónde:** el eje centro–sur concentra más delitos (77th Street, Southwest y Central); el Valle y Harbor, menos.
2. **Cuándo:** el viernes de 17 a 20 h es el momento más crítico; la madrugada, el más tranquilo.
3. **Qué y a quiénes:** predominan la agresión simple y los robos ligados a vehículos; la mitad de las víctimas tiene entre 27 y 50 años.
4. **Arma y arresto:** los delitos con arma terminan en arresto cerca de 3 veces más que los sin arma.
""")

# ── 10. TABLA DE DATOS (DESPLEGABLE) ─────────────────────────
with st.expander("Ver datos filtrados"):
    columnas = ["Fecha", "Hora", "Zona", "Delito", "Gravedad", "Edad", "Sexo", "Arma", "Arresto"]
    st.dataframe(dff[columnas], width="stretch", hide_index=True)
