"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   dataset.py
Tipo:     Script — Generador de Dataset
Función:  Simular operación comercial de una empresa con 3
          sucursales, 10 productos y 3 meses de historia
Entrada:  Ninguna (generación controlada con seed fija)
Salida:   dataset.csv — base de análisis del dashboard
Decisión: Seed fija (42) garantiza reproducibilidad. Los
          perfiles de sucursal y producto reflejan patrones
          reales de asimetría en rentabilidad.
          Rutas resueltas con pathlib para compatibilidad
          multiplataforma (Windows, macOS, Linux).
============================================================
"""

import pandas as pd
import numpy as np
from datetime import date, timedelta
from pathlib import Path

# Directorio base = carpeta donde vive este script
BASE_DIR = Path(__file__).parent

np.random.seed(42)

# ── CONFIGURACIÓN ──────────────────────────────────────────
START_DATE = date(2024, 10, 1)
END_DATE   = date(2024, 12, 31)
SUCURSALES = ["Norte", "Centro", "Sur"]
PRODUCTOS  = [
    "Producto A", "Producto B", "Producto C",   # alta rotación, margen bajo
    "Producto D", "Producto E", "Producto F",   # media rotación, margen medio
    "Producto G", "Producto H", "Producto I", "Producto J",  # baja rot., margen alto
]

# Perfil por sucursal: (multiplicador_ventas, ruido)
PERFIL_SUCURSAL = {
    "Norte":  {"vol_base": 1.4, "ruido": 0.20},
    "Centro": {"vol_base": 1.0, "ruido": 0.12},
    "Sur":    {"vol_base": 0.6, "ruido": 0.30},
}

# Perfil por producto: (precio_base, costo_ratio_base, ruido_costo)
PERFIL_PRODUCTO = {
    "Producto A": {"precio": 500,  "costo_ratio": 0.86, "ruido": 0.04},
    "Producto B": {"precio": 350,  "costo_ratio": 0.84, "ruido": 0.04},
    "Producto C": {"precio": 420,  "costo_ratio": 0.88, "ruido": 0.05},
    "Producto D": {"precio": 800,  "costo_ratio": 0.72, "ruido": 0.05},
    "Producto E": {"precio": 650,  "costo_ratio": 0.70, "ruido": 0.04},
    "Producto F": {"precio": 900,  "costo_ratio": 0.68, "ruido": 0.06},
    "Producto G": {"precio": 1200, "costo_ratio": 0.56, "ruido": 0.06},
    "Producto H": {"precio": 1500, "costo_ratio": 0.54, "ruido": 0.05},
    "Producto I": {"precio": 1800, "costo_ratio": 0.52, "ruido": 0.07},
    "Producto J": {"precio": 2200, "costo_ratio": 0.55, "ruido": 0.08},
}

# Tendencia mensual (factor multiplicador sobre ventas)
TENDENCIA_MES = {10: 0.90, 11: 1.00, 12: 1.18}  # dic sube por temporada

# ── GENERACIÓN ─────────────────────────────────────────────
registros = []

fecha_actual = START_DATE
while fecha_actual <= END_DATE:
    mes = fecha_actual.month
    factor_mes = TENDENCIA_MES[mes]

    for sucursal in SUCURSALES:
        ps = PERFIL_SUCURSAL[sucursal]
        for producto in PRODUCTOS:
            pp = PERFIL_PRODUCTO[producto]

            # Ventas = precio × unidades simuladas
            unidades_base = np.random.randint(2, 12)
            unidades = max(1, int(unidades_base * ps["vol_base"] * factor_mes
                                  * (1 + np.random.uniform(-ps["ruido"], ps["ruido"]))))

            ventas = round(unidades * pp["precio"] * (1 + np.random.uniform(-0.05, 0.05)), 2)

            # Costo con variación realista
            costo_ratio = pp["costo_ratio"] + np.random.uniform(-pp["ruido"], pp["ruido"])
            costo_ratio = min(max(costo_ratio, 0.40), 0.95)  # límites razonables
            costo = round(ventas * costo_ratio, 2)

            utilidad = round(ventas - costo, 2)
            margen   = round(utilidad / ventas * 100, 2) if ventas > 0 else 0.0

            registros.append({
                "fecha":     fecha_actual.strftime("%Y-%m-%d"),
                "mes":       fecha_actual.strftime("%B %Y"),
                "sucursal":  sucursal,
                "producto":  producto,
                "ventas":    ventas,
                "costo":     costo,
                "utilidad":  utilidad,
                "margen":    margen,
            })

    fecha_actual += timedelta(days=1)

# ── EXPORTAR ───────────────────────────────────────────────
df = pd.DataFrame(registros)
output_path = BASE_DIR / "dataset.csv"
df.to_csv(output_path, index=False)

# ── RESUMEN DE VALIDACIÓN ──────────────────────────────────
print("=" * 55)
print("VALIDACIÓN DEL DATASET — ASFIES")
print("=" * 55)
print(f"Total de registros   : {len(df):,}")
print(f"Rango de fechas      : {df['fecha'].min()} → {df['fecha'].max()}")
print(f"Sucursales           : {df['sucursal'].nunique()} ({', '.join(df['sucursal'].unique())})")
print(f"Productos            : {df['producto'].nunique()}")
print()
print("── Métricas por sucursal ──────────────────────────")
resumen = df.groupby("sucursal").agg(
    Ventas_Total=("ventas", "sum"),
    Utilidad_Total=("utilidad", "sum"),
    Margen_Promedio=("margen", "mean")
).round(2)
print(resumen.to_string())
print()
print("── Rango de márgenes por producto ─────────────────")
rangos = df.groupby("producto")["margen"].mean().round(1).sort_values()
print(rangos.to_string())
print()
print(f"dataset.csv generado en: {output_path.resolve()}")