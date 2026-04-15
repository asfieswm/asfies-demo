"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   generate_db.py
Tipo:     Script — Generador de base de datos
Función:  Crear y poblar erp.db (SQLite) con 4 tablas
          relacionadas que simulan una operación comercial
          real: clientes, productos, ventas, detalle_ventas
Entrada:  Ninguna (seed fija = 77)
Salida:   erp.db — base de datos relacional del ERP demo
Decisión: SQLite demuestra integración real con relaciones
          explícitas. Se regenera desde código para
          compatibilidad con Render (filesystem efímero).
          Rutas con pathlib — Windows/Mac/Linux.
Sustituye: 4 archivos Excel sin cruzar (clientes.xlsx,
           productos.xlsx, ventas.xlsx, inventario.xlsx)
Relaciones: erp_engine.py consume erp.db para todas las
            consultas del ERP
============================================================
"""

import sqlite3
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import date, timedelta

np.random.seed(77)

BASE_DIR = Path(__file__).parent
DB_PATH  = BASE_DIR / "erp.db"


def crear_tablas(conn):
    conn.executescript("""
    PRAGMA foreign_keys = ON;

    CREATE TABLE IF NOT EXISTS clientes (
        id_cliente      INTEGER PRIMARY KEY,
        nombre          TEXT NOT NULL,
        segmento        TEXT NOT NULL,
        ciudad          TEXT NOT NULL,
        fecha_registro  TEXT NOT NULL
    );

    CREATE TABLE IF NOT EXISTS productos (
        id_producto     INTEGER PRIMARY KEY,
        nombre          TEXT NOT NULL,
        categoria       TEXT NOT NULL,
        precio_unitario REAL NOT NULL,
        costo_unitario  REAL NOT NULL,
        stock_inicial   INTEGER NOT NULL,
        stock_actual    INTEGER NOT NULL
    );

    CREATE TABLE IF NOT EXISTS ventas (
        id_venta    INTEGER PRIMARY KEY,
        id_cliente  INTEGER NOT NULL REFERENCES clientes(id_cliente),
        fecha       TEXT NOT NULL,
        estado      TEXT NOT NULL CHECK(estado IN ('Pagada','Pendiente')),
        total       REAL NOT NULL
    );

    CREATE TABLE IF NOT EXISTS detalle_ventas (
        id_detalle      INTEGER PRIMARY KEY,
        id_venta        INTEGER NOT NULL REFERENCES ventas(id_venta),
        id_producto     INTEGER NOT NULL REFERENCES productos(id_producto),
        cantidad        INTEGER NOT NULL,
        precio_aplicado REAL NOT NULL,
        costo_aplicado  REAL NOT NULL
    );
    """)
    conn.commit()


def poblar_clientes(conn):
    nombres = [
        "Grupo Empresarial Norteño","Soluciones Delta SA","Comercial Vera y Asociados",
        "Industrias Montoya","Distribuidora El Pino","TechSolutions MX",
        "Constructora Azul","Logística Rápida SRL","Servicios Integrales Corp",
        "Alimentos del Valle","Gobierno Estatal de Sonora","Secretaría de Educación",
        "Municipio de Hermosillo","Hospital Regional Norte","Universidad Pública del Norte",
        "Minimarket Central","Taller Mecánico Pérez","Estudio Jurídico Salas",
        "Consultora Vega","Farmacia Salud Total"
    ]
    segmentos = (
        ["Corporativo"] * 5 +
        ["PYME"]        * 9 +
        ["Gobierno"]    * 5 +
        ["PYME"]        * 1   # 20 total
    )
    ciudades = ["Monterrey","CDMX","Guadalajara","Hermosillo","Tijuana",
                "Saltillo","Querétaro","León","Puebla","Mérida",
                "Hermosillo","Hermosillo","Hermosillo","Hermosillo","Hermosillo",
                "CDMX","Monterrey","Guadalajara","CDMX","Monterrey"]

    start = date(2023, 1, 1)
    registros = []
    for i, (n, seg, ciu) in enumerate(zip(nombres, segmentos, ciudades), 1):
        dias = int(np.random.randint(0, 500))
        fecha_reg = (start + timedelta(days=dias)).strftime("%Y-%m-%d")
        registros.append((i, n, seg, ciu, fecha_reg))

    conn.executemany(
        "INSERT INTO clientes VALUES (?,?,?,?,?)", registros)
    conn.commit()


def poblar_productos(conn):
    catalogo = [
        # (nombre, categoria, precio, costo, stock_inicial)
        ("Consultoría Estratégica",    "Servicios",    8500, 2800, 50),
        ("Auditoría Financiera",       "Servicios",    6200, 2100, 50),
        ("Capacitación Corporativa",   "Servicios",    3800, 1600, 80),
        ("Soporte TI Mensual",         "Tecnología",   2200,  980, 100),
        ("Licencia Software ERP",      "Tecnología",   4500, 2100, 60),
        ("Implementación de Sistema",  "Tecnología",   9800, 4200, 30),
        ("Análisis de Datos",          "Servicios",    5500, 1900, 40),
        ("Diseño de Procesos",         "Consultoría",  4200, 1500, 45),
        ("Gestión de Proyectos",       "Consultoría",  6800, 2400, 35),
        ("Reporte Ejecutivo",          "Reportes",     1800,  600, 120),
        ("Dashboard Personalizado",    "Tecnología",   7200, 3100, 25),
        ("Manual de Procedimientos",   "Reportes",      950,  280, 150),
        ("Diagnóstico Empresarial",    "Consultoría",  3200, 1100, 55),
        ("Plan de Mejora Continua",    "Consultoría",  5100, 1800, 40),
        ("Taller de Liderazgo",        "Servicios",    2800, 1100, 70),
    ]
    registros = []
    for i, (nombre, cat, precio, costo, stock) in enumerate(catalogo, 1):
        registros.append((i, nombre, cat, precio, costo, stock, stock))

    conn.executemany(
        "INSERT INTO productos VALUES (?,?,?,?,?,?,?)", registros)
    conn.commit()


def poblar_ventas(conn):
    # Perfiles por segmento: (prob_productos_por_venta, factor_precio, prob_pendiente)
    perfil_segmento = {
        "Corporativo": {"n_prod": (2, 4), "factor": 1.10, "prob_pend": 0.15},
        "PYME":        {"n_prod": (1, 3), "factor": 1.00, "prob_pend": 0.25},
        "Gobierno":    {"n_prod": (2, 4), "factor": 1.20, "prob_pend": 0.50},
    }

    clientes  = pd.read_sql("SELECT * FROM clientes",  conn)
    productos = pd.read_sql("SELECT * FROM productos", conn)

    start_date = date(2024, 10, 1)
    end_date   = date(2024, 12, 31)
    total_dias = (end_date - start_date).days + 1

    id_venta   = 1
    id_detalle = 1
    ventas_rows   = []
    detalles_rows = []
    stock_consumido = {row["id_producto"]: 0 for _, row in productos.iterrows()}

    # Generar ~180 ventas distribuidas en 92 días
    for _ in range(185):
        cliente = clientes.sample(1, weights=clientes["segmento"].map(
            {"Corporativo": 2, "PYME": 4, "Gobierno": 1})).iloc[0]

        seg    = cliente["segmento"]
        perfil = perfil_segmento[seg]
        dias_offset = int(np.random.randint(0, total_dias))
        fecha = (start_date + timedelta(days=dias_offset)).strftime("%Y-%m-%d")
        estado = "Pendiente" if np.random.random() < perfil["prob_pend"] else "Pagada"

        # Seleccionar productos para esta venta
        n_prod = int(np.random.randint(*perfil["n_prod"]))
        prods_venta = productos.sample(min(n_prod, len(productos)),
                                       replace=False)

        total_venta = 0.0
        detalles_temp = []
        for _, prod in prods_venta.iterrows():
            cantidad = int(np.random.randint(1, 4))
            precio_ap = round(prod["precio_unitario"] * perfil["factor"]
                              * np.random.uniform(0.95, 1.05), 2)
            costo_ap  = round(prod["costo_unitario"]
                              * np.random.uniform(0.97, 1.03), 2)
            subtotal  = round(precio_ap * cantidad, 2)
            total_venta += subtotal
            stock_consumido[prod["id_producto"]] += cantidad
            detalles_temp.append(
                (id_detalle, id_venta, prod["id_producto"],
                 cantidad, precio_ap, costo_ap))
            id_detalle += 1

        ventas_rows.append(
            (id_venta, int(cliente["id_cliente"]),
             fecha, estado, round(total_venta, 2)))
        detalles_rows.extend(detalles_temp)
        id_venta += 1

    conn.executemany("INSERT INTO ventas VALUES (?,?,?,?,?)",   ventas_rows)
    conn.executemany("INSERT INTO detalle_ventas VALUES (?,?,?,?,?,?)",
                     detalles_rows)

    # Actualizar stock_actual
    for id_prod, consumido in stock_consumido.items():
        conn.execute(
            "UPDATE productos SET stock_actual = MAX(0, stock_inicial - ?) "
            "WHERE id_producto = ?", (consumido, id_prod))
    conn.commit()


def validar_db(conn):
    print("=" * 58)
    print("VALIDACIÓN DE BASE DE DATOS — ASFIES Proyecto 3")
    print("=" * 58)

    tablas = ["clientes","productos","ventas","detalle_ventas"]
    for t in tablas:
        n = conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  ✅ {t:<20}: {n:>4} registros")

    print()
    # Integridad referencial
    huerfanos_v = conn.execute(
        "SELECT COUNT(*) FROM ventas v LEFT JOIN clientes c "
        "ON v.id_cliente=c.id_cliente WHERE c.id_cliente IS NULL"
    ).fetchone()[0]
    huerfanos_d = conn.execute(
        "SELECT COUNT(*) FROM detalle_ventas d LEFT JOIN ventas v "
        "ON d.id_venta=v.id_venta WHERE v.id_venta IS NULL"
    ).fetchone()[0]
    print(f"  {'✅' if huerfanos_v==0 else '❌'} Ventas sin cliente : {huerfanos_v}")
    print(f"  {'✅' if huerfanos_d==0 else '❌'} Detalles sin venta : {huerfanos_d}")

    print()
    # KPIs rápidos
    total_fact = conn.execute(
        "SELECT SUM(total) FROM ventas").fetchone()[0]
    pct_pend = conn.execute(
        "SELECT ROUND(100.0*SUM(CASE WHEN estado='Pendiente' "
        "THEN total ELSE 0 END)/SUM(total),1) FROM ventas"
    ).fetchone()[0]
    top_cliente = conn.execute(
        "SELECT c.nombre, ROUND(SUM(v.total),0) tot FROM ventas v "
        "JOIN clientes c ON v.id_cliente=c.id_cliente "
        "GROUP BY c.nombre ORDER BY tot DESC LIMIT 1"
    ).fetchone()
    top_prod = conn.execute(
        "SELECT p.nombre, SUM(d.cantidad) qty FROM detalle_ventas d "
        "JOIN productos p ON d.id_producto=p.id_producto "
        "GROUP BY p.nombre ORDER BY qty DESC LIMIT 1"
    ).fetchone()

    print(f"  💰 Total facturado  : ${total_fact:,.0f}")
    print(f"  📋 Cartera pendiente: {pct_pend}%")
    print(f"  🏆 Top cliente      : {top_cliente[0]} (${top_cliente[1]:,.0f})")
    print(f"  📦 Producto más vendido: {top_prod[0]} ({top_prod[1]} uds)")

    print()
    # Stock bajo
    bajos = conn.execute(
        "SELECT nombre, stock_actual, stock_inicial FROM productos "
        "WHERE stock_actual < stock_inicial * 0.20 "
        "ORDER BY stock_actual"
    ).fetchall()
    print(f"  🟡 Productos con stock bajo (<20% inicial): {len(bajos)}")
    for b in bajos:
        print(f"     {b[0]}: {b[1]} uds (inicial: {b[2]})")

    print()
    print(f"  erp.db generado en: {DB_PATH.resolve()}")


def generar_db():
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    crear_tablas(conn)
    poblar_clientes(conn)
    poblar_productos(conn)
    poblar_ventas(conn)
    validar_db(conn)
    conn.close()


if __name__ == "__main__":
    generar_db()
