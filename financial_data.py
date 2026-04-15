"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   financial_data.py
Tipo:     Script — Generador de Dataset
Función:  Simular flujo financiero de una empresa de servicios
          con 5 categorías, 3 áreas y 3 meses de operación
Entrada:  Ninguna (seed fija = 99 para reproducibilidad)
Salida:   financial_data.csv
Decisión: Separar centros de costo (Administración) de
          unidades de negocio para evitar distorsión en
          cálculos de rentabilidad.
          Rutas con pathlib — compatibilidad Windows/Mac/Linux.
Sustituye: Consolidación manual de hojas Excel por área/mes.
============================================================
"""

import pandas as pd
import numpy as np
from datetime import date, timedelta
from pathlib import Path

np.random.seed(99)

BASE_DIR = Path(__file__).parent

# ── CONFIGURACIÓN ──────────────────────────────────────────
START_DATE = date(2024, 10, 1)
END_DATE   = date(2024, 12, 31)

AREAS = ["Norte", "Centro", "Sur"]

# Perfil por categoría:
# ingreso_base, costo_ratio, gasto_ratio, ruido, es_centro_costo
CATEGORIAS = {
    "Consultoría": {
        "ingreso_base": 1800, "costo_ratio": 0.30, "gasto_ratio": 0.25,
        "ruido": 0.15, "centro_costo": False
    },
    "Capacitación": {
        "ingreso_base": 900,  "costo_ratio": 0.35, "gasto_ratio": 0.40,
        "ruido": 0.20, "centro_costo": False
    },
    "Tecnología": {
        "ingreso_base": 1500, "costo_ratio": 0.45, "gasto_ratio": 0.35,
        "ruido": 0.18, "centro_costo": False
    },
    "Auditoría": {
        "ingreso_base": 1100, "costo_ratio": 0.32, "gasto_ratio": 0.33,
        "ruido": 0.12, "centro_costo": False
    },
    "Administración": {
        "ingreso_base": 0,    "costo_ratio": 0.00, "gasto_ratio": 0.00,
        "ruido": 0.10, "centro_costo": True
    },
}

# Factor por área
PERFIL_AREA = {
    "Norte":  1.35,
    "Centro": 1.00,
    "Sur":    0.70,
}

# Tendencia mensual
TENDENCIA_MES = {10: 0.88, 11: 1.00, 12: 1.20}

# Gasto fijo mensual de Administración por área
ADMIN_GASTO_BASE = {"Norte": 9500, "Centro": 7000, "Sur": 4500}
# Pico de Tecnología en diciembre (renovación licencias)
TECH_GASTO_EXTRA_DIC = 4000

# ── GENERACIÓN ─────────────────────────────────────────────
registros = []

fecha_actual = START_DATE
while fecha_actual <= END_DATE:
    mes = fecha_actual.month
    factor_mes = TENDENCIA_MES[mes]

    for area in AREAS:
        factor_area = PERFIL_AREA[area]

        for cat, cfg in CATEGORIAS.items():

            if cfg["centro_costo"]:
                # Administración: solo gasto fijo + ruido
                gasto = round(
                    ADMIN_GASTO_BASE[area] / 30
                    * (1 + np.random.uniform(-cfg["ruido"], cfg["ruido"])), 2
                )
                ingreso = 0.0
                costo   = 0.0
            else:
                # Unidad de negocio
                ingreso_raw = (
                    cfg["ingreso_base"]
                    * factor_area
                    * factor_mes
                    * (1 + np.random.uniform(-cfg["ruido"], cfg["ruido"]))
                )
                ingreso = round(max(ingreso_raw, 0), 2)
                costo   = round(ingreso * (cfg["costo_ratio"]
                                + np.random.uniform(-0.04, 0.04)), 2)

                gasto_extra = (
                    TECH_GASTO_EXTRA_DIC / 30
                    if cat == "Tecnología" and mes == 12 else 0
                )
                gasto = round(
                    ingreso * (cfg["gasto_ratio"]
                               + np.random.uniform(-0.05, 0.05))
                    + gasto_extra, 2
                )

            utilidad = round(ingreso - costo - gasto, 2)
            margen   = round(utilidad / ingreso * 100, 2) if ingreso > 0 else 0.0

            registros.append({
                "fecha":     fecha_actual.strftime("%Y-%m-%d"),
                "mes":       fecha_actual.strftime("%B %Y"),
                "area":      area,
                "categoria": cat,
                "ingreso":   ingreso,
                "costo":     costo,
                "gasto":     gasto,
                "utilidad":  utilidad,
                "margen":    margen,
            })

    fecha_actual += timedelta(days=1)

# ── EXPORTAR ───────────────────────────────────────────────
df = pd.DataFrame(registros)
output_path = BASE_DIR / "financial_data.csv"
df.to_csv(output_path, index=False)

# ── RESUMEN DE VALIDACIÓN ──────────────────────────────────
print("=" * 58)
print("VALIDACIÓN DEL DATASET — ASFIES Proyecto 2")
print("=" * 58)
print(f"Total de registros   : {len(df):,}")
print(f"Rango de fechas      : {df['fecha'].min()} → {df['fecha'].max()}")
print(f"Áreas                : {df['area'].nunique()} ({', '.join(df['area'].unique())})")
print(f"Categorías           : {df['categoria'].nunique()}")
print()

negocios = df[df["ingreso"] > 0]
print("── Métricas por categoría (unidades de negocio) ──────")
resumen = negocios.groupby("categoria").agg(
    Ingreso_Total=("ingreso","sum"),
    Utilidad_Total=("utilidad","sum"),
    Margen_Prom=("margen","mean")
).round(2)
print(resumen.to_string())

print()
print("── Administración (centro de costo) ──────────────────")
admin = df[df["categoria"] == "Administración"]
print(f"  Gasto total: ${admin['gasto'].sum():,.2f}")
print(f"  Ingreso    : $0.00 (centro de costo puro)")

print()
print("── Tendencia mensual (ingresos) ──────────────────────")
meses = ["October 2024","November 2024","December 2024"]
t = df.groupby("mes")["ingreso"].sum().reindex(meses)
for m, v in t.items():
    print(f"  {m}: ${v:,.2f}")

print()
print(f"Dataset generado en: {output_path.resolve()}")
