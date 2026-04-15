"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   report_generator.py
Tipo:     Script — Generador de reporte HTML
Función:  Tomar los datos procesados y producir un reporte
          HTML autocontenido, listo para abrir en navegador
          o imprimir como PDF
Entrada:  Diccionarios y DataFrames del processor.py
Salida:   reporte_YYYY-MM.html (mismo directorio o path dado)
Decisión: HTML + CSS inline — portable, sin dependencias
          externas, imprimible como PDF desde el navegador.
          No requiere wkhtmltopdf ni librerías de sistema.
Sustituye: Formateo manual de reportes en Word/Excel para
          presentar a dirección.
============================================================
"""

from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent


def _color_margen(margen: float) -> str:
    if margen <= 0:   return "#e74c3c"
    elif margen < 20: return "#e67e22"
    elif margen < 35: return "#f1c40f"
    else:             return "#27ae60"


def _flecha(valor: float) -> str:
    if valor > 0:  return f'<span style="color:#27ae60">▲ {valor:+.1f}%</span>'
    elif valor < 0: return f'<span style="color:#e74c3c">▼ {valor:+.1f}%</span>'
    else:           return f'<span style="color:#888">— 0.0%</span>'


def generar_reporte_html(
    periodo: str,
    kpis: dict,
    res_cat,
    res_area,
    insights: list,
    comparacion=None,
    periodo_comp: str = None,
    output_path: Path = None,
    lang: str = "es",
) -> str:
    # ── UI STRINGS POR IDIOMA ──────────────────────────
    T = {
        "es": {
            "title_page":   "Reporte Financiero — {periodo} | ASFIES",
            "title_h1":     "📄 Reporte Financiero Mensual",
            "period_label": "Período:",
            "generated":    "Generado el",
            "demo_badge":   "DEMO — Datos simulados",
            "kpi_revenue":  "💰 Ingreso Total",
            "kpi_expenses": "📦 Gasto Total",
            "kpi_profit":   "✅ Utilidad Neta",
            "kpi_margin":   "📊 Margen Promedio",
            "cat_title":    "📋 Resumen por Categoría",
            "cat_headers":  "<th>Categoría</th><th>Ingreso</th><th>Costo</th><th>Gasto</th><th>Utilidad</th><th>Margen</th>",
            "area_title":   "🏢 Resumen por Área",
            "area_headers": "<th>Área</th><th>Ingreso</th><th>Costo</th><th>Gasto</th><th>Utilidad</th><th>Margen</th>",
            "comp_title":   "📊 Comparación: {p_comp} vs {periodo}",
            "comp_cat":     "Categoría",
            "comp_ing":     "Ingreso",
            "comp_util":    "Utilidad",
            "comp_delta_i": "Δ Ingreso",
            "comp_delta_u": "Δ Utilidad",
            "insights_title": "💡 Insights del Período",
            "no_insights":  "Sin alertas detectadas.",
            "rec_label":    "💼 Recomendación:",
            "footer":       "ASFIES Consulting · Reporte automatizado · Demo v1.0",
            "footer_gen":   "Generado:",
        },
        "en": {
            "title_page":   "Financial Report — {periodo} | ASFIES",
            "title_h1":     "📄 Monthly Financial Report",
            "period_label": "Period:",
            "generated":    "Generated on",
            "demo_badge":   "DEMO — Sample data",
            "kpi_revenue":  "💰 Total Revenue",
            "kpi_expenses": "📦 Total Expenses",
            "kpi_profit":   "✅ Net Profit",
            "kpi_margin":   "📊 Avg. Margin",
            "cat_title":    "📋 Summary by Category",
            "cat_headers":  "<th>Category</th><th>Revenue</th><th>Cost</th><th>Expenses</th><th>Profit</th><th>Margin</th>",
            "area_title":   "🏢 Summary by Area",
            "area_headers": "<th>Area</th><th>Revenue</th><th>Cost</th><th>Expenses</th><th>Profit</th><th>Margin</th>",
            "comp_title":   "📊 Comparison: {p_comp} vs {periodo}",
            "comp_cat":     "Category",
            "comp_ing":     "Revenue",
            "comp_util":    "Profit",
            "comp_delta_i": "Δ Revenue",
            "comp_delta_u": "Δ Profit",
            "insights_title": "💡 Period Insights",
            "no_insights":  "No alerts detected.",
            "rec_label":    "💼 Recommendation:",
            "footer":       "ASFIES Consulting · Automated report · Demo v1.0",
            "footer_gen":   "Generated:",
        },
    }[lang]
    """
    Genera el HTML completo del reporte.
    Retorna el string HTML y opcionalmente lo guarda en output_path.
    """
    ts = datetime.now().strftime("%d/%m/%Y %H:%M")

    # ── TABLA CATEGORÍAS ──────────────────────────────────
    filas_cat = ""
    for _, row in res_cat.iterrows():
        color = _color_margen(row["Margen"])
        ingreso_fmt  = f"${row['Ingreso']:,.0f}"  if row["Ingreso"]  > 0 else "—"
        utilidad_fmt = f"${row['Utilidad']:,.0f}" if row["Ingreso"]  > 0 else \
                       f'<span style="color:#e74c3c">${row["Utilidad"]:,.0f}</span>'
        margen_fmt   = f'<span style="color:{color};font-weight:bold">{row["Margen"]:.1f}%</span>' \
                       if row["Ingreso"] > 0 else "—"
        filas_cat += f"""
        <tr>
          <td>{row['categoria']}</td>
          <td style="text-align:right">{ingreso_fmt}</td>
          <td style="text-align:right">${row['Costo']:,.0f}</td>
          <td style="text-align:right">${row['Gasto']:,.0f}</td>
          <td style="text-align:right">{utilidad_fmt}</td>
          <td style="text-align:center">{margen_fmt}</td>
        </tr>"""

    # ── TABLA ÁREAS ───────────────────────────────────────
    filas_area = ""
    for _, row in res_area.iterrows():
        color = _color_margen(row["Margen"])
        filas_area += f"""
        <tr>
          <td>{row['area']}</td>
          <td style="text-align:right">${row['Ingreso']:,.0f}</td>
          <td style="text-align:right">${row['Costo']:,.0f}</td>
          <td style="text-align:right">${row['Gasto']:,.0f}</td>
          <td style="text-align:right">${row['Utilidad']:,.0f}</td>
          <td style="text-align:center">
            <span style="color:{color};font-weight:bold">{row['Margen']:.1f}%</span>
          </td>
        </tr>"""

    # ── TABLA COMPARACIÓN MoM ─────────────────────────────
    seccion_comp = ""
    if comparacion is not None and periodo_comp:
        p1 = periodo[:3]; p2 = periodo_comp[:3]
        # Data access: always Spanish column names from processor
        i1 = f"Ingreso_{p1}"; i2 = f"Ingreso_{p2}"
        u1 = f"Utilidad_{p1}"; u2 = f"Utilidad_{p2}"
        filas_comp = ""
        for _, row in comparacion.iterrows():
            filas_comp += f"""
            <tr>
              <td>{row['categoria']}</td>
              <td style="text-align:right">${row[i1]:,.0f}</td>
              <td style="text-align:right">${row[i2]:,.0f}</td>
              <td style="text-align:right">{_flecha(row['Δ Ingreso %'])}</td>
              <td style="text-align:right">${row[u1]:,.0f}</td>
              <td style="text-align:right">${row[u2]:,.0f}</td>
              <td style="text-align:right">{_flecha(row['Δ Utilidad %'])}</td>
            </tr>"""

        seccion_comp = f"""
        <h2 style="color:#2c3e50;border-bottom:2px solid #3498db;padding-bottom:6px;margin-top:36px">
          {T['comp_title'].format(p_comp=periodo_comp, periodo=periodo)}
        </h2>
        <table>
          <thead><tr>
            <th>{T["comp_cat"]}</th>
            <th>{T["comp_ing"]} {p1}</th><th>{T["comp_ing"]} {p2}</th><th>{T["comp_delta_i"]}</th>
            <th>{T["comp_util"]} {p1}</th><th>{T["comp_util"]} {p2}</th><th>{T["comp_delta_u"]}</th>
          </tr></thead>
          <tbody>{filas_comp}</tbody>
        </table>"""

    # ── INSIGHTS ──────────────────────────────────────────
    colores_nivel = {
        "🔴 Crítico":    ("#fdecea", "#e74c3c"),
        "🟡 Atención":   ("#fef9e7", "#f39c12"),
        "🟢 Oportunidad":("#eafaf1", "#27ae60"),
    }
    bloques_insight = ""
    for ins in insights:
        bg, border = colores_nivel.get(ins["nivel"], ("#f5f5f5", "#888"))
        bloques_insight += f"""
        <div style="background:{bg};border-left:4px solid {border};
                    padding:12px 16px;margin-bottom:12px;border-radius:4px">
          <strong>{ins['nivel']} — {ins['titulo']}</strong><br>
          <span style="color:#555">{ins['detalle']}</span><br>
          <em style="color:#2c3e50">{T['rec_label']} {ins['recomendacion']}</em>
        </div>"""

    # ── HTML COMPLETO ─────────────────────────────────────
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{T['title_page'].format(periodo=periodo)}</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #2c3e50;
            background: #f4f6f8; padding: 32px 24px; }}
    .container {{ max-width: 960px; margin: 0 auto; background: #fff;
                  border-radius: 8px; padding: 40px; box-shadow: 0 2px 12px rgba(0,0,0,.1); }}
    .header {{ display:flex; justify-content:space-between; align-items:flex-start;
               border-bottom: 3px solid #2980b9; padding-bottom: 16px; margin-bottom: 28px; }}
    .header h1 {{ font-size: 22px; color: #1a252f; }}
    .header .meta {{ text-align:right; font-size:13px; color:#7f8c8d; }}
    .badge {{ display:inline-block; background:#2980b9; color:#fff;
              padding:3px 10px; border-radius:12px; font-size:12px; font-weight:bold; }}
    .kpis {{ display:grid; grid-template-columns: repeat(4,1fr); gap:16px; margin-bottom:32px; }}
    .kpi {{ background:#f8f9fa; border-radius:8px; padding:16px; text-align:center;
             border-top: 3px solid #2980b9; }}
    .kpi .valor {{ font-size:22px; font-weight:bold; color:#2c3e50; }}
    .kpi .label {{ font-size:12px; color:#7f8c8d; margin-top:4px; }}
    h2 {{ color:#2c3e50; border-bottom:2px solid #3498db;
          padding-bottom:6px; margin-bottom:16px; margin-top:28px; }}
    table {{ width:100%; border-collapse:collapse; font-size:14px; margin-bottom:8px; }}
    thead tr {{ background:#2980b9; color:#fff; }}
    thead th {{ padding:10px 12px; text-align:left; font-weight:600; }}
    tbody tr:nth-child(even) {{ background:#f8f9fa; }}
    tbody td {{ padding:9px 12px; border-bottom:1px solid #ecf0f1; }}
    .footer {{ margin-top:40px; padding-top:16px; border-top:1px solid #ecf0f1;
               font-size:12px; color:#95a5a6; display:flex; justify-content:space-between; }}
    @media print {{
      body {{ background:#fff; padding:0; }}
      .container {{ box-shadow:none; padding:20px; }}
    }}
  </style>
</head>
<body>
<div class="container">

  <div class="header">
    <div>
      <h1>{T['title_h1']}</h1>
      <p style="margin-top:6px;color:#555">{T['period_label']} <strong>{periodo}</strong></p>
      <span class="badge">ASFIES Consulting</span>
    </div>
    <div class="meta">
      <div>{T['generated']} {ts}</div>
      <div style="margin-top:4px;color:#e74c3c;font-weight:bold">{T['demo_badge']}</div>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi">
      <div class="valor">${kpis['ingreso_total']:,.0f}</div>
      <div class="label">{T['kpi_revenue']}</div>
    </div>
    <div class="kpi">
      <div class="valor">${kpis['gasto_total']:,.0f}</div>
      <div class="label">{T['kpi_expenses']}</div>
    </div>
    <div class="kpi">
      <div class="valor" style="color:{'#27ae60' if kpis['utilidad_total']>0 else '#e74c3c'}">
        ${kpis['utilidad_total']:,.0f}
      </div>
      <div class="label">{T['kpi_profit']}</div>
    </div>
    <div class="kpi">
      <div class="valor" style="color:{_color_margen(kpis['margen_promedio'])}">
        {kpis['margen_promedio']:.1f}%
      </div>
      <div class="label">{T['kpi_margin']}</div>
    </div>
  </div>

  <h2>{T['cat_title']}</h2>
  <table>
    <thead><tr>
      {T['cat_headers']}
    </tr></thead>
    <tbody>{filas_cat}</tbody>
  </table>

  <h2>{T['area_title']}</h2>
  <table>
    <thead><tr>
      {T['area_headers']}
    </tr></thead>
    <tbody>{filas_area}</tbody>
  </table>

  {seccion_comp}

  <h2>{T['insights_title']}</h2>
  {bloques_insight if bloques_insight else f'<p style="color:#888">{T["no_insights"]}</p>'}

  <div class="footer">
    <span>{T['footer']}</span>
    <span>{T['footer_gen']} {ts}</span>
  </div>

</div>
</body>
</html>"""

    if output_path:
        output_path.write_text(html, encoding="utf-8")

    return html


# ── EJECUCIÓN DIRECTA (prueba) ─────────────────────────────
if __name__ == "__main__":
    from processor import (cargar_datos, filtrar_periodo, kpis_globales,
                           resumen_por_categoria, resumen_por_area,
                           comparar_periodos, generar_insights)

    df     = cargar_datos()
    mes    = "November 2024"
    df_mes = filtrar_periodo(df, mes)
    kpis   = kpis_globales(df_mes)
    r_cat  = resumen_por_categoria(df_mes)
    r_area = resumen_por_area(df_mes)
    comp   = comparar_periodos(df, "October 2024", mes)
    ins    = generar_insights(df_mes, kpis, r_cat)

    out = BASE_DIR / f"reporte_test.html"
    generar_reporte_html(mes, kpis, r_cat, r_area, ins,
                         comparacion=comp, periodo_comp="October 2024",
                         output_path=out)

    print(f"✅ Reporte generado: {out.resolve()}")
    print(f"   Tamaño          : {out.stat().st_size / 1024:.1f} KB")
    print(f"   Insights        : {len(ins)}")
    print(f"   KPIs validados  : Ingreso ${kpis['ingreso_total']:,.0f} | "
          f"Utilidad ${kpis['utilidad_total']:,.0f} | "
          f"Margen {kpis['margen_promedio']:.1f}%")
