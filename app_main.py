"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   app_main.py
Tipo:     Aplicación — Portfolio Unificado ASFIES
Función:  Entry point único que integra los 4 proyectos
          del portfolio en una sola interfaz navegable.
          Soporta enrutamiento por query param ?project=
          para embed directo desde WordPress via iFrame.
Entrada:  Query param: ?project=dashboard|report|erp|fx
Salida:   Dashboard web unificado en Render
Decisión: Un solo servicio Render Starter ($7/mes) elimina
          cold start y presenta identidad ASFIES coherente.
          iFrame-compatible via st.markdown con meta header.
============================================================
"""

import streamlit as st
from streamlit import query_params

# ── CONFIGURACIÓN GLOBAL ───────────────────────────────────
st.set_page_config(
    page_title="ASFIES | Analytics Portfolio",
    page_icon="🔷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── IFRAME COMPATIBILITY ───────────────────────────────────
# Permite que la app sea embebida en iFrame desde WordPress
st.markdown("""
    <style>
        /* Elimina padding superior en modo iframe */
        .block-container { padding-top: 1rem !important; }
        /* Header ASFIES */
        .asfies-header {
            background: linear-gradient(135deg, #1a252f 0%, #2c3e50 100%);
            padding: 12px 24px;
            border-radius: 8px;
            margin-bottom: 16px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .asfies-brand {
            color: #3498db;
            font-size: 18px;
            font-weight: 700;
            letter-spacing: 1px;
        }
        .asfies-tagline {
            color: #95a5a6;
            font-size: 12px;
        }
        /* Ocultar hamburger menu en iframe */
        #MainMenu { visibility: hidden; }
        footer    { visibility: hidden; }
    </style>
""", unsafe_allow_html=True)

# ── ROUTING POR QUERY PARAM ────────────────────────────────
# ?project=dashboard | report | erp | fx
PROYECTOS = {
    "dashboard": "📊 Executive Dashboard",
    "report":    "📄 Financial Report",
    "erp":       "🏢 ERP System",
    "fx":        "💱 USD/MXN FX Analysis",
}

# Leer query param — default: dashboard
param = query_params.get("project", "dashboard").lower()
if param not in PROYECTOS:
    param = "dashboard"

# ── SIDEBAR ────────────────────────────────────────────────
st.sidebar.markdown("""
    <div style='text-align:center;padding:12px 0 8px'>
        <span style='color:#3498db;font-size:20px;font-weight:700'>🔷 ASFIES</span><br>
        <span style='color:#7f8c8d;font-size:11px'>Analytics Portfolio</span>
    </div>
""", unsafe_allow_html=True)
st.sidebar.markdown("---")

# Navegación
modulo_labels = list(PROYECTOS.values())
modulo_keys   = list(PROYECTOS.keys())

# Si viene por query param, preseleccionar
default_idx = modulo_keys.index(param) if param in modulo_keys else 0
seleccion   = st.sidebar.radio(
    "Navigate to:",
    modulo_labels,
    index=default_idx,
)
modulo_activo = modulo_keys[modulo_labels.index(seleccion)]

st.sidebar.markdown("---")
st.sidebar.caption(
    "ASFIES Consulting  \n"
    "Data · Systems · Automation  \n"
    "[asfies.com](https://asfies.com)"
)

# ── HEADER GLOBAL ──────────────────────────────────────────
st.markdown(f"""
    <div class="asfies-header">
        <div>
            <span class="asfies-brand">🔷 ASFIES</span>
            <span class="asfies-tagline"> · Analytics Portfolio Demo</span>
        </div>
        <div class="asfies-tagline">
            {PROYECTOS[modulo_activo]}
        </div>
    </div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════
# ROUTING — cargar módulo activo
# ══════════════════════════════════════════════════════════

# ── P1: EXECUTIVE DASHBOARD ───────────────────────────────
if modulo_activo == "dashboard":

    import pandas as pd
    from pathlib import Path

    DATA_PATH   = Path(__file__).parent / "dataset.csv"
    MESES_ORDEN = ["October 2024", "November 2024", "December 2024"]

    @st.cache_data
    def cargar_dashboard():
        return pd.read_csv(DATA_PATH, parse_dates=["fecha"])

    df_raw = cargar_dashboard()

    # Sidebar filters
    st.sidebar.markdown("**Filters**")
    fecha_min  = df_raw["fecha"].min().date()
    fecha_max  = df_raw["fecha"].max().date()
    rango      = st.sidebar.date_input("Date range:",
                     value=(fecha_min, fecha_max),
                     min_value=fecha_min, max_value=fecha_max)
    todas_suc  = sorted(df_raw["sucursal"].unique().tolist())
    suc_filtro = st.sidebar.multiselect("Branches:", todas_suc, default=todas_suc)
    todos_prod = sorted(df_raw["producto"].unique().tolist())
    prod_filtro= st.sidebar.multiselect("Products:", todos_prod, default=todos_prod)
    if st.sidebar.button("↺ Reset filters"): st.rerun()

    f_ini, f_fin = (rango[0], rango[1]) if len(rango)==2 else (fecha_min, fecha_max)
    df = df_raw[
        (df_raw["fecha"].dt.date >= f_ini) & (df_raw["fecha"].dt.date <= f_fin) &
        (df_raw["sucursal"].isin(suc_filtro or todas_suc)) &
        (df_raw["producto"].isin(prod_filtro or todos_prod))
    ].copy()

    if df.empty:
        st.warning("⚠️ No data for selected filters.")
        st.stop()

    filtros_txt = []
    if f_ini != fecha_min or f_fin != fecha_max: filtros_txt.append(f"📅 {f_ini} → {f_fin}")
    if len(suc_filtro) < len(todas_suc): filtros_txt.append(f"🏢 {', '.join(suc_filtro)}")
    if len(prod_filtro) < len(todos_prod): filtros_txt.append(f"📦 {len(prod_filtro)} products")
    if filtros_txt: st.info("Active filters: " + "  |  ".join(filtros_txt))

    meses_present = [m for m in MESES_ORDEN if m in df["mes"].unique()]

    vista = st.radio("View:", ["📈 Executive Summary","🏢 By Branch","📦 By Product","💡 Insights"],
                     horizontal=True)
    st.markdown("---")

    def cat(m): return "🔴 Low" if m<20 else ("🟡 Medium" if m<35 else "🟢 High")

    if vista == "📈 Executive Summary":
        c1,c2,c3,c4 = st.columns(4)
        c1.metric("💰 Total Revenue",  f"${df['ventas'].sum():,.0f}")
        c2.metric("📦 Total Cost",     f"${df['costo'].sum():,.0f}")
        c3.metric("✅ Total Profit",   f"${df['utilidad'].sum():,.0f}")
        c4.metric("📊 Avg. Margin",    f"{df['margen'].mean():.1f}%")
        st.markdown("---")
        st.subheader("📅 Monthly Trend")
        tend = df.groupby("mes")[["ventas","utilidad"]].sum().reindex(meses_present).rename(columns={"ventas":"Revenue","utilidad":"Profit"})
        st.line_chart(tend, height=280)
        st.markdown("---")
        st.subheader("🏢 Branch Performance")
        rs = df.groupby("sucursal").agg(Ventas=("ventas","sum"),Utilidad=("utilidad","sum"),Margen=("margen","mean")).sort_values("Ventas",ascending=False).reset_index()
        mg = rs["Margen"].mean()
        for _,row in rs.iterrows():
            d=row["Margen"]-mg; s="🟢" if d>=0.5 else("🔴" if d<=-0.5 else "🟡")
            ca,cb,cc,cd=st.columns([2,2,2,1])
            ca.write(f"**{row['sucursal']}**"); cb.write(f"Revenue: ${row['Ventas']:,.0f}")
            cc.write(f"Profit: ${row['Utilidad']:,.0f}"); cd.write(f"{s} {row['Margen']:.1f}%")

    elif vista == "🏢 By Branch":
        suc_disp=sorted(df["sucursal"].unique().tolist())
        sel=st.selectbox("Select branch:",["All"]+suc_disp)
        dfs=df if sel=="All" else df[df["sucursal"]==sel]
        c1,c2,c3=st.columns(3)
        c1.metric("💰 Revenue",f"${dfs['ventas'].sum():,.0f}")
        c2.metric("✅ Profit",f"${dfs['utilidad'].sum():,.0f}")
        c3.metric("📊 Margin",f"{dfs['margen'].mean():.1f}%")
        st.markdown("---")
        st.subheader("📊 Revenue vs. Profit by Branch")
        st.bar_chart(df.groupby("sucursal").agg(Revenue=("ventas","sum"),Profit=("utilidad","sum")).sort_values("Revenue",ascending=False),height=300)
        st.markdown("---")
        st.subheader("📅 Monthly Trend by Branch")
        evol=df.groupby(["mes","sucursal"])["ventas"].sum().reset_index().pivot(index="mes",columns="sucursal",values="ventas").reindex(meses_present)
        st.line_chart(evol,height=280)

    elif vista == "📦 By Product":
        rp=df.groupby("producto").agg(Ventas=("ventas","sum"),Utilidad=("utilidad","sum"),Costo=("costo","sum"),Margen=("margen","mean")).reset_index().sort_values("Margen",ascending=False)
        rp["Category"]=rp["Margen"].apply(cat)
        c1,c2,c3=st.columns(3)
        c1.metric("🟢 Most profitable",rp.iloc[0]["producto"],f"{rp.iloc[0]['Margen']:.1f}% margin")
        c2.metric("🔴 Least profitable",rp.iloc[-1]["producto"],f"{rp.iloc[-1]['Margen']:.1f}% margin")
        c3.metric("⚠️ On alert",f"{(rp['Margen']<20).sum()} products","Margin < 20%")
        st.markdown("---")
        st.bar_chart(rp.set_index("producto")["Margen"].sort_values().rename("Margin (%)"),height=320)
        st.markdown("---")
        ct,cb=st.columns(2)
        with ct:
            st.subheader("🏆 Top 3 most profitable")
            for _,row in rp.head(3).iterrows(): st.success(f"**{row['producto']}** · {row['Margen']:.1f}% · ${row['Utilidad']:,.0f}")
        with cb:
            st.subheader("⚠️ Bottom 3 least profitable")
            for _,row in rp.tail(3).iterrows(): st.error(f"**{row['producto']}** · {row['Margen']:.1f}% · ${row['Utilidad']:,.0f}")

    elif vista == "💡 Insights":
        prod_res=df.groupby("producto").agg(Ventas=("ventas","sum"),Utilidad=("utilidad","sum"),Margen=("margen","mean")).reset_index()
        suc_res=df.groupby("sucursal").agg(Ventas=("ventas","sum"),Utilidad=("utilidad","sum"),Margen=("margen","mean")).reset_index()
        suc_mes=df.groupby(["sucursal","mes"]).agg(Ventas=("ventas","sum"),Margen=("margen","mean")).reset_index()
        mg=df["margen"].mean(); insights=[]
        for _,r in prod_res[prod_res["Margen"]<20].iterrows():
            insights.append({"nivel":"🔴 Critical","titulo":f"Critical margin: {r['producto']}","detalle":f"Running at {r['Margen']:.1f}% margin on ${r['Ventas']:,.0f} in revenue.","recomendacion":"Review cost structure or consider a price adjustment."})
        for suc in df["sucursal"].unique():
            s=suc_mes[suc_mes["sucursal"]==suc].set_index("mes").reindex(meses_present)
            if len(s.dropna())>=2:
                v0,v1=s["Ventas"].iloc[0],s["Ventas"].iloc[-1]
                m0,m1=s["Margen"].iloc[0],s["Margen"].iloc[-1]
                if v1>v0 and m1<m0:
                    insights.append({"nivel":"🟡 Attention","titulo":f"Non-profitable growth: {suc}","detalle":f"Revenue grew +{(v1/v0-1)*100:.1f}% but margin dropped {m0:.1f}% → {m1:.1f}%.","recomendacion":"Analyze which products or decisions are pressuring the margin downward."})
        top=prod_res.loc[prod_res["Utilidad"].idxmax()]
        insights.append({"nivel":"🟢 Opportunity","titulo":f"Profit engine: {top['producto']}","detalle":f"Generates ${top['Utilidad']:,.0f} in total profit with a {top['Margen']:.1f}% margin.","recomendacion":"Prioritize availability and promotion of this product."})
        ca,cb,cc=st.columns(3)
        ca.metric("🔴 Critical alerts",sum(1 for i in insights if "Critical" in i["nivel"]))
        cb.metric("🟡 Attention points",sum(1 for i in insights if "Attention" in i["nivel"]))
        cc.metric("🟢 Opportunities",sum(1 for i in insights if "Opportunity" in i["nivel"]))
        st.markdown("---")
        for ins in insights:
            msg=f"**{ins['nivel']} — {ins['titulo']}**  \n{ins['detalle']}  \n*💼 ASFIES Recommendation: {ins['recomendacion']}*"
            if "Critical" in ins["nivel"]: st.error(msg)
            elif "Attention" in ins["nivel"]: st.warning(msg)
            else: st.success(msg)


# ── P2: FINANCIAL REPORT ──────────────────────────────────
elif modulo_activo == "report":

    from processor       import (cargar_datos, filtrar_periodo, kpis_globales,
                                  resumen_por_categoria, resumen_por_area,
                                  comparar_periodos, generar_insights)
    from report_generator import generar_reporte_html
    import streamlit.components.v1 as components
    import pandas as pd

    MESES = ["October 2024", "November 2024", "December 2024"]

    @st.cache_data
    def cargar_reporte():
        return cargar_datos()

    df_raw = cargar_reporte()

    st.sidebar.markdown("**Settings**")
    mes_actual   = st.sidebar.selectbox("Reporting period:", MESES, index=1)
    activar_comp = st.sidebar.checkbox("Compare with previous period", value=True)
    meses_comp   = [m for m in MESES if m != mes_actual]
    mes_comp     = st.sidebar.selectbox("Comparison period:", meses_comp, disabled=not activar_comp)
    st.sidebar.markdown("---")

    df_mes = filtrar_periodo(df_raw, mes_actual)
    kpis   = kpis_globales(df_mes)
    r_cat  = resumen_por_categoria(df_mes)
    r_area = resumen_por_area(df_mes)
    ins    = generar_insights(df_mes, kpis, r_cat, lang="en")
    comp   = comparar_periodos(df_raw, mes_comp, mes_actual) if activar_comp else None

    st.title("📄 Automated Financial Report System")
    st.caption(f"Selected period: **{mes_actual}** · Generated by ASFIES Analytics Engine")
    st.markdown("---")

    c1,c2,c3,c4=st.columns(4)
    c1.metric("💰 Total Revenue",  f"${kpis['ingreso_total']:,.0f}")
    c2.metric("📦 Total Expenses", f"${kpis['gasto_total']:,.0f}")
    c3.metric("✅ Net Profit",     f"${kpis['utilidad_total']:,.0f}")
    c4.metric("📊 Avg. Margin",    f"{kpis['margen_promedio']:.1f}%")
    st.markdown("---")

    col_cat,col_area=st.columns(2)
    with col_cat:
        st.subheader("📋 By Category")
        tb=r_cat.copy()
        tb["Ingreso"]  = tb["Ingreso"].apply(lambda x: f"${x:,.0f}" if x>0 else "—")
        tb["Utilidad"] = tb.apply(lambda r: f"${r['Utilidad']:,.0f}" if r["Ingreso"]!="—" else f"-${abs(r['Utilidad']):,.0f}",axis=1)
        tb["Margen"]   = tb.apply(lambda r: f"{r['Margen']:.1f}%" if r["Ingreso"]!="—" else "—",axis=1)
        tb["Costo"]    = tb["Costo"].map("${:,.0f}".format)
        tb["Gasto"]    = tb["Gasto"].map("${:,.0f}".format)
        tb=tb.rename(columns={"categoria":"Category","Ingreso":"Revenue","Costo":"Cost","Gasto":"Expenses","Utilidad":"Profit","Margen":"Margin"})
        st.dataframe(tb[["Category","Revenue","Cost","Expenses","Profit","Margin"]],use_container_width=True,hide_index=True)
    with col_area:
        st.subheader("🏢 By Area")
        ta=r_area.copy()
        ta["Ingreso"]  = ta["Ingreso"].map("${:,.0f}".format)
        ta["Costo"]    = ta["Costo"].map("${:,.0f}".format)
        ta["Gasto"]    = ta["Gasto"].map("${:,.0f}".format)
        ta["Utilidad"] = ta["Utilidad"].map("${:,.0f}".format)
        ta["Margen"]   = ta["Margen"].map("{:.1f}%".format)
        ta=ta.rename(columns={"area":"Area","Ingreso":"Revenue","Costo":"Cost","Gasto":"Expenses","Utilidad":"Profit","Margen":"Margin"})
        st.dataframe(ta[["Area","Revenue","Cost","Expenses","Profit","Margin"]],use_container_width=True,hide_index=True)

    st.markdown("---")
    if activar_comp and comp is not None:
        st.subheader(f"📊 Comparison: {mes_comp} vs {mes_actual}")
        p1,p2=mes_comp[:3],mes_actual[:3]
        tc=comp.copy()
        for col in [f"Ingreso_{p1}",f"Ingreso_{p2}",f"Utilidad_{p1}",f"Utilidad_{p2}"]:
            tc[col]=tc[col].map("${:,.0f}".format)
        def fmt(v): return f"▲ +{v:.1f}%" if v>0 else(f"▼ {v:.1f}%" if v<0 else "— 0.0%")
        tc["Δ Ingreso %"]=comp["Δ Ingreso %"].apply(fmt)
        tc["Δ Utilidad %"]=comp["Δ Utilidad %"].apply(fmt)
        tc=tc.rename(columns={"categoria":"Category"})
        st.dataframe(tc[["Category",f"Ingreso_{p1}",f"Ingreso_{p2}","Δ Ingreso %",f"Utilidad_{p1}",f"Utilidad_{p2}","Δ Utilidad %"]],use_container_width=True,hide_index=True)
        st.markdown("---")

    st.subheader("💡 Period Insights")
    colores={"🔴 Critical":"error","🟡 Attention":"warning","🟢 Opportunity":"success"}
    for item in ins:
        msg=f"**{item['nivel']} — {item['titulo']}**  \n{item['detalle']}  \n*💼 ASFIES Recommendation: {item['recomendacion']}*"
        getattr(st,colores.get(item["nivel"],"info"))(msg)
    st.markdown("---")
    st.subheader("📥 Generate Report")
    if st.button("⚡ Generate Report Now",type="primary",use_container_width=True):
        with st.spinner("Generating report..."):
            html=generar_reporte_html(mes_actual,kpis,r_cat,r_area,ins,
                                       comparacion=comp,periodo_comp=mes_comp if activar_comp else None,
                                       lang="en")
        st.success(f"✅ Report generated — {mes_actual}")
        st.markdown("---")
        components.html(html,height=780,scrolling=True)
        st.markdown("---")
        st.download_button(f"📄 Download report_{mes_actual.replace(' ','_')}.html",
                           data=html.encode("utf-8"),
                           file_name=f"report_{mes_actual.replace(' ','_')}.html",
                           mime="text/html")


# ── P3: ERP SYSTEM ────────────────────────────────────────
elif modulo_activo == "erp":

    from pathlib import Path
    from generate_db  import generar_db
    from erp_engine   import (kpis_globales as erp_kpis, resumen_clientes,
                               historial_cliente, resumen_productos,
                               resumen_ventas, ventas_por_mes,
                               flujo_por_segmento, top_clientes,
                               top_productos, generar_insights as erp_insights)
    import pandas as pd

    DB_PATH = Path(__file__).parent / "erp.db"
    if not DB_PATH.exists(): generar_db()

    kpis = erp_kpis()
    k1,k2,k3,k4=st.columns(4)
    k1.metric("💰 Total Billed",       f"${kpis['total_facturado']:,.0f}")
    k2.metric("✅ Total Profit",        f"${kpis['utilidad_total']:,.0f}")
    k3.metric("📋 Pending Receivables", f"${kpis['cartera_pendiente']:,.0f}",
              f"{kpis['pct_cartera']}% of total")
    k4.metric("🤝 Active Clients",      str(kpis['n_clientes_activos']))
    st.markdown("---")

    erp_vista=st.radio("Module:",["📊 Operational Flow","👥 Who buys from us?","📦 What do we sell?","🧾 What was sold?","💡 Insights"],horizontal=True)
    st.markdown("---")

    meses_orden=["October 2024","November 2024","December 2024"]

    if erp_vista=="📊 Operational Flow":
        st.subheader("📅 Sales Trend")
        vm=ventas_por_mes()
        st.bar_chart(vm.set_index("mes")[["pagado","pendiente"]].rename(columns={"pagado":"Paid","pendiente":"Pending"}),height=260)
        c1,c2=st.columns(2)
        with c1:
            st.subheader("🏆 Top 5 Clients")
            tc=top_clientes(); tc["total"]=tc["total"].map("${:,.0f}".format); tc["utilidad"]=tc["utilidad"].map("${:,.0f}".format)
            tc=tc.rename(columns={"nombre":"Client","segmento":"Segment","total":"Billed","utilidad":"Profit"})
            st.dataframe(tc,use_container_width=True,hide_index=True)
        with c2:
            st.subheader("📦 Top 5 Products")
            tp=top_productos(); tp["ingresos"]=tp["ingresos"].map("${:,.0f}".format); tp["margen"]=tp["margen"].map("{:.1f}%".format)
            tp=tp.rename(columns={"nombre":"Product","categoria":"Category","uds":"Units","ingresos":"Revenue","margen":"Margin"})
            st.dataframe(tp,use_container_width=True,hide_index=True)
        st.markdown("---")
        st.subheader("🏷️ Flow by Client Segment")
        for _,row in flujo_por_segmento().iterrows():
            ca,cb,cc,cd,ce=st.columns([2,2,2,2,1])
            ca.write(f"**{row['segmento']}**"); cb.write(f"Billed: ${row['facturado']:,.0f}")
            cc.write(f"Pending: ${row['pendiente']:,.0f}"); cd.write(f"Profit: ${row['utilidad']:,.0f}"); ce.write(f"**{row['margen']:.1f}%**")

    elif erp_vista=="👥 Who buys from us?":
        st.subheader("📋 All Clients")
        rc=resumen_clientes()
        tb=rc.copy()
        tb["total_comprado"]=tb["total_comprado"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) and x else "—")
        tb["pendiente"]=tb["pendiente"].apply(lambda x: f"${x:,.0f}" if pd.notna(x) and x else "—")
        tb=tb.rename(columns={"nombre":"Client","segmento":"Segment","ciudad":"City","n_ventas":"Sales","total_comprado":"Total Purchased","pendiente":"Pending","ultima_compra":"Last Purchase"})
        st.dataframe(tb[["Client","Segment","City","Sales","Total Purchased","Pending","Last Purchase"]],use_container_width=True,hide_index=True)
        st.markdown("---")
        st.subheader("🔍 Client Profile")
        sel=st.selectbox("Select client:",rc["nombre"].tolist())
        id_sel=int(rc[rc["nombre"]==sel]["id_cliente"].iloc[0])
        datos=rc[rc["id_cliente"]==id_sel].iloc[0]
        ca,cb,cc=st.columns(3)
        ca.metric("Segment",datos["segmento"])
        cb.metric("Total Purchased",f"${datos['total_comprado']:,.0f}" if datos["total_comprado"] else "—")
        cc.metric("Outstanding Balance",f"${datos['pendiente']:,.0f}" if datos["pendiente"] else "—")
        hist=historial_cliente(id_sel)
        if not hist.empty:
            hist["total"]=hist["total"].map("${:,.0f}".format)
            hist=hist.rename(columns={"id_venta":"# Sale","fecha":"Date","estado":"Status","total":"Total","productos":"Products"})
            st.dataframe(hist,use_container_width=True,hide_index=True)

    elif erp_vista=="📦 What do we sell?":
        prods=resumen_productos()
        agotados=prods[prods["stock_actual"]==0]
        if len(agotados): st.error(f"⚠️ {len(agotados)} products out of stock: "+", ".join(agotados["nombre"].tolist()[:3]))
        st.subheader("📊 Margin by Product")
        st.bar_chart(prods.set_index("nombre")["margen"].sort_values().rename("Margin (%)"),height=300)
        st.markdown("---")
        def badge(r): return "🔴 Out of Stock" if r["stock_actual"]==0 else("🟡 Low" if r["stock_actual"]<r["stock_inicial"]*0.2 else "🟢 OK")
        tb2=prods.copy(); tb2["Stock Status"]=tb2.apply(badge,axis=1)
        tb2["precio_unitario"]=tb2["precio_unitario"].map("${:,.0f}".format)
        tb2["ingresos"]=tb2["ingresos"].map("${:,.0f}".format)
        tb2["margen"]=tb2["margen"].apply(lambda x: f"{x:.1f}%" if pd.notna(x) else "—")
        tb2=tb2.rename(columns={"nombre":"Product","categoria":"Category","precio_unitario":"Price","unidades_vendidas":"Units Sold","ingresos":"Revenue","margen":"Margin","stock_actual":"Current Stock"})
        st.dataframe(tb2[["Product","Category","Price","Units Sold","Revenue","Margin","Current Stock","Stock Status"]],use_container_width=True,hide_index=True)

    elif erp_vista=="🧾 What was sold?":
        cf,ce=st.columns(2)
        mes_sel=cf.selectbox("Month:",["All","2024-10","2024-11","2024-12"])
        est_sel=ce.selectbox("Status:",["All","Paid","Pending"])
        ESTADO_MAP={"Paid":"Pagada","Pending":"Pendiente","All":None}
        vdf=resumen_ventas(mes=None if mes_sel=="All" else mes_sel,estado=ESTADO_MAP.get(est_sel))
        c1,c2,c3=st.columns(3)
        c1.metric("Sales found",len(vdf)); c2.metric("Filtered total",f"${vdf['total'].sum():,.0f}")
        c3.metric("Paid",f"{(vdf['estado']=='Pagada').sum()} / {len(vdf)}")
        vdf2=vdf.copy(); vdf2["total"]=vdf2["total"].map("${:,.0f}".format)
        vdf2=vdf2.rename(columns={"id_venta":"# Sale","fecha":"Date","cliente":"Client","segmento":"Segment","estado":"Status","total":"Total","n_productos":"Products"})
        st.dataframe(vdf2,use_container_width=True,hide_index=True)

    elif erp_vista=="💡 Insights":
        ins=erp_insights(lang="en")
        colores={"🔴 Critical":"error","🟡 Attention":"warning","🟢 Opportunity":"success"}
        for i in ins:
            msg=f"**{i['nivel']} — {i['titulo']}**  \n{i['detalle']}  \n*💼 ASFIES Recommendation: {i['recomendacion']}*"
            getattr(st,colores.get(i["nivel"],"info"))(msg)


# ── P4: USD/MXN FX ANALYSIS ──────────────────────────────
elif modulo_activo == "fx":

    import plotly.graph_objects as go
    from fx_fetch    import obtener_cotizacion_actual, obtener_historico
    from fx_analysis import calcular_metricas, generar_insights as fx_insights

    @st.cache_data(ttl=300)
    def cargar_fx():
        cot  = obtener_cotizacion_actual()
        hist = obtener_historico("3mo","1d")
        met  = calcular_metricas(hist,cot)
        return cot,hist,met

    if st.sidebar.button("⟳ Refresh quote",use_container_width=True):
        st.cache_data.clear(); st.rerun()
    periodo_opciones={"1 month":"1mo","3 months":"3mo","6 months":"6mo","1 year":"1y"}
    periodo_sel=st.sidebar.selectbox("Chart period:",list(periodo_opciones.keys()),index=1)

    cot,hist_base,met=cargar_fx()

    @st.cache_data(ttl=300)
    def cargar_hist_fx(p): return obtener_historico(p,"1d")
    hist=cargar_hist_fx(periodo_opciones[periodo_sel])

    modo_badge=("🟢 Yahoo Finance · yfinance · USDMXN=X" if cot.get("modo")=="live"
                else "🟡 Demo mode · Yahoo Finance unavailable")
    st.markdown(f"<div style='background:#f0f2f6;padding:8px 16px;border-radius:6px;font-size:13px;color:#555;display:flex;justify-content:space-between'><span>{modo_badge}</span><span>🕐 {cot['timestamp_consulta']} · Data: {cot['fecha_dato']}</span></div>",unsafe_allow_html=True)
    st.markdown("")

    st.title("💱 USD/MXN Exchange Rate")
    st.caption("FX Analysis · Executive read for financial decision-making")
    st.markdown("---")

    precio=cot.get("precio"); var_abs=cot.get("var_absoluta",0) or 0; var_pct=cot.get("var_porcentual",0) or 0
    signo="▲" if var_abs>=0 else "▼"
    c1,c2,c3,c4=st.columns(4)
    c1.metric("💵 USD/MXN",f"${precio:.4f}" if precio else "—",f"{signo} {var_abs:+.4f} ({var_pct:+.3f}%)" if precio else None)
    c2.metric("📅 7-Day Change",f"{met['var_7d']:+.2f}%" if met.get("var_7d") is not None else "—")
    c3.metric("📊 90-Day Range",f"${met['min_90d']:.4f} – ${met['max_90d']:.4f}" if met.get("min_90d") else "—")
    c4.metric("📍 Range Position",f"{met['posicion_rango']:.1f}%" if met.get("posicion_rango") is not None else "—","of 90-day range")
    st.markdown("---")

    st.subheader(f"📈 USD/MXN Historical — {periodo_sel}")
    if not hist.empty:
        fig=go.Figure()
        fig.add_trace(go.Scatter(x=hist["fecha"],y=hist["close"],mode="lines",name="USD/MXN",line=dict(color="#2980b9",width=2),hovertemplate="<b>%{x|%d %b %Y}</b><br>$%{y:.4f} MXN<extra></extra>"))
        if len(hist)>=7:
            fig.add_trace(go.Scatter(x=hist["fecha"],y=hist["close"].rolling(7).mean(),mode="lines",name="7d MA",line=dict(color="#e67e22",width=1.5,dash="dot")))
        if precio: fig.add_hline(y=precio,line_dash="dash",line_color="#e74c3c",annotation_text=f"Current: ${precio:.4f}",annotation_position="right")
        fig.update_layout(height=360,margin=dict(l=10,r=80,t=20,b=10),legend=dict(orientation="h",y=-0.15),xaxis_title=None,yaxis_title="MXN per USD",hovermode="x unified",plot_bgcolor="white",paper_bgcolor="white",yaxis=dict(showgrid=True,gridcolor="#ecf0f1"),xaxis=dict(showgrid=False))
        st.plotly_chart(fig,use_container_width=True)
        st.caption(f"Source: Yahoo Finance via yfinance · {len(hist)} records · Latest: {cot['fecha_dato']}")
    st.markdown("---")

    c1,c2,c3,c4=st.columns(4)
    c1.metric("90-Day High",f"${met['max_90d']:.4f}" if met.get("max_90d") else "—")
    c2.metric("90-Day Low",f"${met['min_90d']:.4f}" if met.get("min_90d") else "—")
    c3.metric("30-Day Change",f"{met['var_30d']:+.2f}%" if met.get("var_30d") is not None else "—")
    c4.metric("30d Volatility",f"{met['volatilidad_30d']:.3f}%" if met.get("volatilidad_30d") else "—","daily std deviation")
    st.markdown("---")

    st.subheader("💡 Executive Read")
    colores_fx={"🔴 Alert":"error","🟡 Attention":"warning","🟢 Positive":"success","⚪ Stable":"info"}
    for ins in fx_insights(met,"en"):
        msg=f"**{ins['nivel']} — {ins['titulo']}**  \n{ins['detalle']}  \n*💼 Suggested action: {ins['recomendacion']}*"
        getattr(st,colores_fx.get(ins["nivel"],"info"))(msg)
    st.markdown("---")
    st.caption("⚠️ This analysis is informational and does not constitute financial advice. Data sourced from Yahoo Finance via yfinance and may be delayed.")
