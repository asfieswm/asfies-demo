"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   erp_engine.py
Tipo:     Script — Motor de consultas ERP
Función:  Centralizar todas las consultas integradas de
          la base de datos. Une clientes, productos,
          ventas y detalle en una sola capa de lógica.
Entrada:  erp.db (mismo directorio)
Salida:   DataFrames listos para visualización
Decisión: Separar consultas SQL de la UI — el engine no
          sabe nada de Streamlit. Solo devuelve datos.
Sustituye: BUSCARV entre 4 Excel + tablas dinámicas manuales
Relaciones: Consume erp.db · alimenta app_p3.py
============================================================
"""

import sqlite3
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH  = BASE_DIR / "erp.db"


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


# ══════════════════════════════════════════════════════════
# KPIs GLOBALES
# ══════════════════════════════════════════════════════════
def kpis_globales() -> dict:
    with _conn() as c:
        total = c.execute("SELECT ROUND(SUM(total),2) FROM ventas").fetchone()[0]
        n_ventas = c.execute("SELECT COUNT(*) FROM ventas").fetchone()[0]
        n_clientes = c.execute("SELECT COUNT(DISTINCT id_cliente) FROM ventas").fetchone()[0]
        pendiente = c.execute(
            "SELECT ROUND(SUM(total),2) FROM ventas WHERE estado='Pendiente'"
        ).fetchone()[0] or 0
        utilidad = c.execute(
            "SELECT ROUND(SUM(d.cantidad*(d.precio_aplicado-d.costo_aplicado)),2) "
            "FROM detalle_ventas d"
        ).fetchone()[0] or 0
    return {
        "total_facturado":  total,
        "utilidad_total":   utilidad,
        "margen_global":    round(utilidad / total * 100, 1) if total else 0,
        "n_ventas":         n_ventas,
        "n_clientes_activos": n_clientes,
        "cartera_pendiente":  pendiente,
        "pct_cartera":      round(pendiente / total * 100, 1) if total else 0,
    }


# ══════════════════════════════════════════════════════════
# MÓDULO CLIENTES
# ══════════════════════════════════════════════════════════
def resumen_clientes() -> pd.DataFrame:
    q = """
    SELECT c.id_cliente, c.nombre, c.segmento, c.ciudad,
           COUNT(DISTINCT v.id_venta)                          AS n_ventas,
           ROUND(SUM(v.total), 0)                              AS total_comprado,
           ROUND(SUM(CASE WHEN v.estado='Pendiente'
                     THEN v.total ELSE 0 END), 0)              AS pendiente,
           ROUND(SUM(d.cantidad*(d.precio_aplicado
                                -d.costo_aplicado)), 0)        AS utilidad_generada,
           MAX(v.fecha)                                        AS ultima_compra
    FROM clientes c
    LEFT JOIN ventas v       ON c.id_cliente  = v.id_cliente
    LEFT JOIN detalle_ventas d ON v.id_venta  = d.id_venta
    GROUP BY c.id_cliente
    ORDER BY total_comprado DESC NULLS LAST
    """
    with _conn() as c:
        return pd.read_sql(q, c)


def historial_cliente(id_cliente: int) -> pd.DataFrame:
    q = """
    SELECT v.id_venta, v.fecha, v.estado, v.total,
           GROUP_CONCAT(p.nombre || ' x' || d.cantidad, ' | ') AS productos
    FROM ventas v
    JOIN detalle_ventas d ON v.id_venta    = d.id_venta
    JOIN productos p      ON d.id_producto = p.id_producto
    WHERE v.id_cliente = ?
    GROUP BY v.id_venta
    ORDER BY v.fecha DESC
    """
    with _conn() as c:
        return pd.read_sql(q, c, params=(id_cliente,))


# ══════════════════════════════════════════════════════════
# MÓDULO PRODUCTOS
# ══════════════════════════════════════════════════════════
def resumen_productos() -> pd.DataFrame:
    q = """
    SELECT p.id_producto, p.nombre, p.categoria,
           p.precio_unitario, p.stock_inicial, p.stock_actual,
           COALESCE(SUM(d.cantidad), 0)                        AS unidades_vendidas,
           ROUND(COALESCE(SUM(d.cantidad*d.precio_aplicado),0),0) AS ingresos,
           ROUND(COALESCE(SUM(d.cantidad*(d.precio_aplicado
                                        -d.costo_aplicado)),0),0) AS utilidad,
           ROUND(100.0*COALESCE(SUM(d.cantidad*(d.precio_aplicado
                                               -d.costo_aplicado)),0)
                 / NULLIF(SUM(d.cantidad*d.precio_aplicado),0), 1) AS margen
    FROM productos p
    LEFT JOIN detalle_ventas d ON p.id_producto = d.id_producto
    GROUP BY p.id_producto
    ORDER BY ingresos DESC
    """
    with _conn() as c:
        return pd.read_sql(q, c)


# ══════════════════════════════════════════════════════════
# MÓDULO VENTAS
# ══════════════════════════════════════════════════════════
def resumen_ventas(mes: str = None, estado: str = None) -> pd.DataFrame:
    filtros = []
    params  = []
    if mes:
        filtros.append("SUBSTR(v.fecha,1,7) = ?"); params.append(mes)
    if estado and estado != "Todas":
        filtros.append("v.estado = ?"); params.append(estado)
    where = ("WHERE " + " AND ".join(filtros)) if filtros else ""

    q = f"""
    SELECT v.id_venta, v.fecha, c.nombre AS cliente, c.segmento,
           v.estado, ROUND(v.total,0) AS total,
           COUNT(d.id_detalle) AS n_productos
    FROM ventas v
    JOIN clientes c      ON v.id_cliente  = c.id_cliente
    JOIN detalle_ventas d ON v.id_venta   = d.id_venta
    {where}
    GROUP BY v.id_venta
    ORDER BY v.fecha DESC
    """
    with _conn() as c:
        return pd.read_sql(q, c, params=params)


def ventas_por_mes() -> pd.DataFrame:
    q = """
    SELECT SUBSTR(fecha,1,7) mes,
           COUNT(*) n_ventas,
           ROUND(SUM(total),0) total,
           ROUND(SUM(CASE WHEN estado='Pagada'   THEN total ELSE 0 END),0) pagado,
           ROUND(SUM(CASE WHEN estado='Pendiente'THEN total ELSE 0 END),0) pendiente
    FROM ventas GROUP BY mes ORDER BY mes
    """
    with _conn() as c:
        return pd.read_sql(q, c)


# ══════════════════════════════════════════════════════════
# MÓDULO FLUJO OPERATIVO
# ══════════════════════════════════════════════════════════
def flujo_por_segmento() -> pd.DataFrame:
    q = """
    SELECT c.segmento,
           COUNT(DISTINCT c.id_cliente)                        AS clientes,
           COUNT(DISTINCT v.id_venta)                          AS ventas,
           ROUND(SUM(v.total),0)                               AS facturado,
           ROUND(SUM(CASE WHEN v.estado='Pendiente'
                     THEN v.total ELSE 0 END),0)               AS pendiente,
           ROUND(SUM(d.cantidad*(d.precio_aplicado
                                -d.costo_aplicado)),0)          AS utilidad,
           ROUND(100.0*SUM(d.cantidad*(d.precio_aplicado
                                      -d.costo_aplicado))
                 /NULLIF(SUM(v.total),0),1)                    AS margen
    FROM clientes c
    JOIN ventas v        ON c.id_cliente  = v.id_cliente
    JOIN detalle_ventas d ON v.id_venta   = d.id_venta
    GROUP BY c.segmento ORDER BY facturado DESC
    """
    with _conn() as c:
        return pd.read_sql(q, c)


def top_clientes(n: int = 5) -> pd.DataFrame:
    q = f"""
    SELECT c.nombre, c.segmento,
           ROUND(SUM(v.total),0) AS total,
           ROUND(SUM(d.cantidad*(d.precio_aplicado
                                -d.costo_aplicado)),0) AS utilidad
    FROM ventas v
    JOIN clientes c      ON v.id_cliente  = c.id_cliente
    JOIN detalle_ventas d ON v.id_venta   = d.id_venta
    GROUP BY c.id_cliente ORDER BY total DESC LIMIT {n}
    """
    with _conn() as c:
        return pd.read_sql(q, c)


def top_productos(n: int = 5) -> pd.DataFrame:
    q = f"""
    SELECT p.nombre, p.categoria,
           SUM(d.cantidad) uds,
           ROUND(SUM(d.cantidad*d.precio_aplicado),0) ingresos,
           ROUND(100.0*SUM(d.cantidad*(d.precio_aplicado-d.costo_aplicado))
                 /NULLIF(SUM(d.cantidad*d.precio_aplicado),0),1) margen
    FROM detalle_ventas d
    JOIN productos p ON d.id_producto=p.id_producto
    GROUP BY p.id_producto ORDER BY ingresos DESC LIMIT {n}
    """
    with _conn() as c:
        return pd.read_sql(q, c)


# ══════════════════════════════════════════════════════════
# INSIGHTS
# ══════════════════════════════════════════════════════════
def generar_insights(lang: str = "es") -> list:
    T = {
        "es": {
            "ni_critico":    "🔴 Crítico",
            "ni_atencion":   "🟡 Atención",
            "ni_oportunidad":"🟢 Oportunidad",
            "i1_titulo": "Cartera elevada: {pct}% sin cobrar",
            "i1_detalle": "${monto:,.0f} en ventas pendientes de pago ({pct}% del total facturado).",
            "i1_rec":    "Priorizar gestión de cobranza. Revisar condiciones de pago con segmento Gobierno.",
            "i2_titulo": "Producto estrella: {nombre}",
            "i2_detalle": "Margen de {margen:.1f}%, {diff:.1f}pp por encima del promedio del catálogo ({prom:.1f}%).",
            "i2_rec":    "Incrementar visibilidad y oferta activa de este producto.",
            "i3_titulo": "Stock crítico: {n} productos agotados",
            "i3_detalle": "{nombres} han llegado a stock cero. Riesgo de no poder cumplir pedidos.",
            "i3_rec":    "Revisar plan de reposición. Validar si la demanda justifica aumentar stock inicial.",
            "i4_titulo": "Cliente inactivo: {nombre}",
            "i4_detalle": "Sin compras en los últimos {dias} días. Última compra: {fecha}.",
            "i4_rec":    "Activar seguimiento comercial. Alto riesgo de pérdida de cliente.",
        },
        "en": {
            "ni_critico":    "🔴 Critical",
            "ni_atencion":   "🟡 Attention",
            "ni_oportunidad":"🟢 Opportunity",
            "i1_titulo": "High receivables: {pct}% uncollected",
            "i1_detalle": "${monto:,.0f} in pending payments ({pct}% of total billed).",
            "i1_rec":    "Prioritize collections. Review payment terms with Government segment.",
            "i2_titulo": "Star product: {nombre}",
            "i2_detalle": "Margin of {margen:.1f}%, {diff:.1f}pp above catalog average ({prom:.1f}%).",
            "i2_rec":    "Increase visibility and active offering of this product.",
            "i3_titulo": "Critical stock: {n} products out of stock",
            "i3_detalle": "{nombres} have reached zero stock. Risk of not fulfilling orders.",
            "i3_rec":    "Review replenishment plan. Validate if demand justifies increasing initial stock.",
            "i4_titulo": "Inactive client: {nombre}",
            "i4_detalle": "No purchases in the last {dias} days. Last purchase: {fecha}.",
            "i4_rec":    "Activate commercial follow-up. High risk of losing this client.",
        },
    }[lang]

    insights = []

    with _conn() as c:
        # Insight 1: Cartera elevada
        row = c.execute(
            "SELECT ROUND(SUM(CASE WHEN estado='Pendiente' THEN total ELSE 0 END),0),"
            "ROUND(100.0*SUM(CASE WHEN estado='Pendiente' THEN total ELSE 0 END)"
            "/SUM(total),1) FROM ventas"
        ).fetchone()
        monto, pct = row[0], row[1]
        if pct and pct > 20:
            insights.append({
                "nivel":         T["ni_critico"],
                "titulo":        T["i1_titulo"].format(pct=pct),
                "detalle":       T["i1_detalle"].format(monto=monto, pct=pct),
                "recomendacion": T["i1_rec"],
            })

        # Insight 2: Producto estrella
        prods = pd.read_sql("""
            SELECT p.nombre,
                   ROUND(100.0*SUM(d.cantidad*(d.precio_aplicado-d.costo_aplicado))
                         /NULLIF(SUM(d.cantidad*d.precio_aplicado),0),1) AS margen
            FROM detalle_ventas d JOIN productos p ON d.id_producto=p.id_producto
            GROUP BY p.id_producto HAVING margen IS NOT NULL
        """, c)
        if not prods.empty:
            prom = prods["margen"].mean()
            top  = prods.loc[prods["margen"].idxmax()]
            diff = top["margen"] - prom
            if diff >= 10:
                insights.append({
                    "nivel":         T["ni_oportunidad"],
                    "titulo":        T["i2_titulo"].format(nombre=top["nombre"]),
                    "detalle":       T["i2_detalle"].format(margen=top["margen"], diff=diff, prom=prom),
                    "recomendacion": T["i2_rec"],
                })

        # Insight 3: Stock crítico
        agotados = c.execute(
            "SELECT nombre FROM productos WHERE stock_actual = 0"
        ).fetchall()
        if agotados:
            nombres = ", ".join(r[0] for r in agotados[:3])
            if len(agotados) > 3:
                nombres += f" y {len(agotados)-3} más"
            insights.append({
                "nivel":         T["ni_atencion"],
                "titulo":        T["i3_titulo"].format(n=len(agotados)),
                "detalle":       T["i3_detalle"].format(nombres=nombres),
                "recomendacion": T["i3_rec"],
            })

        # Insight 4: Cliente inactivo (sin compras en >45 días desde última venta)
        from datetime import date, timedelta
        ultima_global = c.execute("SELECT MAX(fecha) FROM ventas").fetchone()[0]
        if ultima_global:
            umbral = (date.fromisoformat(ultima_global) - timedelta(days=45)).isoformat()
            inactivos = c.execute("""
                SELECT c.nombre, MAX(v.fecha) ult
                FROM clientes c
                JOIN ventas v ON c.id_cliente=v.id_cliente
                GROUP BY c.id_cliente HAVING ult < ?
                ORDER BY ult LIMIT 1
            """, (umbral,)).fetchone()
            if inactivos:
                from datetime import date as d_
                dias = (d_.fromisoformat(ultima_global)
                        - d_.fromisoformat(inactivos[1])).days
                insights.append({
                    "nivel":         T["ni_atencion"],
                    "titulo":        T["i4_titulo"].format(nombre=inactivos[0]),
                    "detalle":       T["i4_detalle"].format(dias=dias, fecha=inactivos[1]),
                    "recomendacion": T["i4_rec"],
                })

    return insights


# ── PRUEBA DIRECTA ─────────────────────────────────────────
if __name__ == "__main__":
    print("── KPIs globales ─────────────────────────────────")
    for k, v in kpis_globales().items():
        print(f"  {k:<25}: {v}")

    print("\n── Top 5 clientes ────────────────────────────────")
    print(top_clientes().to_string(index=False))

    print("\n── Top 5 productos ───────────────────────────────")
    print(top_productos().to_string(index=False))

    print("\n── Ventas por mes ────────────────────────────────")
    print(ventas_por_mes().to_string(index=False))

    print("\n── Insights ES ───────────────────────────────────")
    for i in generar_insights("es"):
        print(f"  {i['nivel']} | {i['titulo']}")

    print("\n── Insights EN ───────────────────────────────────")
    for i in generar_insights("en"):
        print(f"  {i['nivel']} | {i['titulo']}")

    print("\n✅ ERP Engine — sin errores")
