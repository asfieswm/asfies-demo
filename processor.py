"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   processor.py
Tipo:     Script — Procesador financiero
Función:  Leer financial_data.csv, calcular métricas por
          período, categoría y área, y preparar los datos
          para el generador de reporte
Entrada:  financial_data.csv (mismo directorio)
Salida:   Diccionario estructurado con todos los cálculos
Decisión: Separar procesamiento de presentación — el
          processor no sabe nada de HTML ni de Streamlit.
          Sólo devuelve datos listos para consumir.
Sustituye: Fórmulas manuales en Excel (SUMIF, AVERAGEIF,
          tablas dinámicas, comparativos entre hojas)
============================================================
"""

import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

BASE_DIR  = Path(__file__).parent
DATA_PATH = BASE_DIR / "financial_data.csv"

MESES_ORDEN = ["October 2024", "November 2024", "December 2024"]


def cargar_datos() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH, parse_dates=["fecha"])
    return df


def filtrar_periodo(df: pd.DataFrame, mes: str) -> pd.DataFrame:
    return df[df["mes"] == mes].copy()


def resumen_por_categoria(df: pd.DataFrame) -> pd.DataFrame:
    """Totales de ingreso, costo, gasto, utilidad y margen por categoría."""
    r = (
        df.groupby("categoria")
        .agg(
            Ingreso=("ingreso",  "sum"),
            Costo=("costo",    "sum"),
            Gasto=("gasto",    "sum"),
            Utilidad=("utilidad", "sum"),
        )
        .reset_index()
    )
    r["Margen"] = r.apply(
        lambda row: round(row["Utilidad"] / row["Ingreso"] * 100, 2)
        if row["Ingreso"] > 0 else 0.0, axis=1
    )
    return r.sort_values("Utilidad", ascending=False).reset_index(drop=True)


def resumen_por_area(df: pd.DataFrame) -> pd.DataFrame:
    """Totales por área (excluyendo Administración para métricas de negocio)."""
    negocios = df[df["categoria"] != "Administración"]
    r = (
        negocios.groupby("area")
        .agg(
            Ingreso=("ingreso",  "sum"),
            Costo=("costo",    "sum"),
            Gasto=("gasto",    "sum"),
            Utilidad=("utilidad", "sum"),
        )
        .reset_index()
    )
    r["Margen"] = r.apply(
        lambda row: round(row["Utilidad"] / row["Ingreso"] * 100, 2)
        if row["Ingreso"] > 0 else 0.0, axis=1
    )
    return r.sort_values("Utilidad", ascending=False).reset_index(drop=True)


def kpis_globales(df: pd.DataFrame) -> dict:
    """KPIs ejecutivos del período."""
    negocios = df[df["categoria"] != "Administración"]
    admin    = df[df["categoria"] == "Administración"]
    return {
        "ingreso_total":      round(negocios["ingreso"].sum(), 2),
        "costo_total":        round(negocios["costo"].sum(), 2),
        "gasto_operativo":    round(negocios["gasto"].sum(), 2),
        "gasto_administrativo": round(admin["gasto"].sum(), 2),
        "utilidad_total":     round(negocios["utilidad"].sum(), 2),
        "margen_promedio":    round(
            negocios["utilidad"].sum() / negocios["ingreso"].sum() * 100, 2
        ) if negocios["ingreso"].sum() > 0 else 0.0,
        "gasto_total":        round(df["gasto"].sum(), 2),
    }


def comparar_periodos(df: pd.DataFrame, mes1: str, mes2: str) -> pd.DataFrame:
    """Comparación MoM por categoría entre dos meses."""
    def _resumen(mes):
        return (
            filtrar_periodo(df, mes)
            .groupby("categoria")
            .agg(Ingreso=("ingreso","sum"), Utilidad=("utilidad","sum"))
            .reset_index()
        )

    r1 = _resumen(mes1).rename(columns={"Ingreso": f"Ingreso_{mes1[:3]}",
                                         "Utilidad": f"Utilidad_{mes1[:3]}"})
    r2 = _resumen(mes2).rename(columns={"Ingreso": f"Ingreso_{mes2[:3]}",
                                         "Utilidad": f"Utilidad_{mes2[:3]}"})

    comp = r1.merge(r2, on="categoria", how="outer").fillna(0)

    i1_col = f"Ingreso_{mes1[:3]}"
    i2_col = f"Ingreso_{mes2[:3]}"
    u1_col = f"Utilidad_{mes1[:3]}"
    u2_col = f"Utilidad_{mes2[:3]}"

    comp["Δ Ingreso"]  = (comp[i2_col] - comp[i1_col]).round(2)
    comp["Δ Ingreso %"] = comp.apply(
        lambda r: round((r[i2_col] / r[i1_col] - 1) * 100, 1)
        if r[i1_col] != 0 else 0.0, axis=1
    )
    comp["Δ Utilidad"] = (comp[u2_col] - comp[u1_col]).round(2)
    comp["Δ Utilidad %"] = comp.apply(
        lambda r: round((r[u2_col] / r[u1_col] - 1) * 100, 1)
        if r[u1_col] != 0 else 0.0, axis=1
    )
    return comp


def generar_insights(df: pd.DataFrame, kpis: dict, res_cat: pd.DataFrame,
                     lang: str = "es") -> list:
    """Reglas de negocio — devuelve lista de insights con nivel, título y detalle."""

    T = {
        "es": {
            "nivel_critico":    "🔴 Crítico",
            "nivel_atencion":   "🟡 Atención",
            "nivel_oportunidad":"🟢 Oportunidad",
            "r1_titulo":  "Centro de costo: {cat}",
            "r1_detalle": "Genera ${gasto:,.0f} en gasto sin ingreso directo.",
            "r1_rec":     "Revisar si el gasto administrativo está dentro del presupuesto asignado.",
            "r2_titulo":  "Margen crítico: {cat}",
            "r2_detalle": "Margen de {margen:.1f}%, {diff:.1f}pp por debajo del promedio ({prom:.1f}%).",
            "r2_rec":     "Revisar estructura de costos y gastos. Evaluar rentabilidad real del servicio.",
            "r3_titulo":  "Categoría estrella: {cat}",
            "r3_detalle": "Margen de {margen:.1f}%, {diff:.1f}pp por encima del promedio.",
            "r3_rec":     "Priorizar crecimiento de esta línea. Analizar qué la hace más rentable.",
            "r4_titulo":  "Gasto elevado: {cat}",
            "r4_detalle": "Gasto operativo representa el {pct:.1f}% del ingreso.",
            "r4_rec":     "Analizar composición del gasto. Umbral saludable: < 40% del ingreso.",
        },
        "en": {
            "nivel_critico":    "🔴 Critical",
            "nivel_atencion":   "🟡 Attention",
            "nivel_oportunidad":"🟢 Opportunity",
            "r1_titulo":  "Cost center: {cat}",
            "r1_detalle": "Generates ${gasto:,.0f} in expenses with no direct revenue.",
            "r1_rec":     "Review whether administrative expenses are within the assigned budget.",
            "r2_titulo":  "Critical margin: {cat}",
            "r2_detalle": "Margin of {margen:.1f}%, {diff:.1f}pp below the average ({prom:.1f}%).",
            "r2_rec":     "Review cost and expense structure. Evaluate the real profitability of this service.",
            "r3_titulo":  "Star category: {cat}",
            "r3_detalle": "Margin of {margen:.1f}%, {diff:.1f}pp above the average.",
            "r3_rec":     "Prioritize growth of this line. Analyze what makes it more profitable.",
            "r4_titulo":  "High expenses: {cat}",
            "r4_detalle": "Operating expenses represent {pct:.1f}% of revenue.",
            "r4_rec":     "Analyze expense composition. Healthy threshold: < 40% of revenue.",
        },
    }[lang]

    insights = []
    margen_prom = kpis["margen_promedio"]

    for _, row in res_cat.iterrows():
        cat = row["categoria"]

        # Regla 1: categoría sin rentabilidad
        if row["Ingreso"] == 0 and row["Gasto"] > 0:
            insights.append({
                "nivel":       T["nivel_atencion"],
                "titulo":      T["r1_titulo"].format(cat=cat),
                "detalle":     T["r1_detalle"].format(gasto=row["Gasto"]),
                "recomendacion": T["r1_rec"],
            })

        # Regla 2: margen por debajo del promedio > 10pp
        elif row["Ingreso"] > 0:
            diff = row["Margen"] - margen_prom
            if diff <= -10:
                insights.append({
                    "nivel":       T["nivel_critico"],
                    "titulo":      T["r2_titulo"].format(cat=cat),
                    "detalle":     T["r2_detalle"].format(margen=row["Margen"], diff=abs(diff), prom=margen_prom),
                    "recomendacion": T["r2_rec"],
                })

            # Regla 3: categoría estrella
            elif diff >= 10:
                insights.append({
                    "nivel":       T["nivel_oportunidad"],
                    "titulo":      T["r3_titulo"].format(cat=cat),
                    "detalle":     T["r3_detalle"].format(margen=row["Margen"], diff=diff),
                    "recomendacion": T["r3_rec"],
                })

            # Regla 4: gasto > 40% del ingreso
            if row["Ingreso"] > 0 and row["Gasto"] / row["Ingreso"] > 0.40:
                pct = row["Gasto"] / row["Ingreso"] * 100
                insights.append({
                    "nivel":       T["nivel_atencion"],
                    "titulo":      T["r4_titulo"].format(cat=cat),
                    "detalle":     T["r4_detalle"].format(pct=pct),
                    "recomendacion": T["r4_rec"],
                })

    return insights


# ── EJECUCIÓN DIRECTA (prueba) ─────────────────────────────
if __name__ == "__main__":
    df = cargar_datos()
    mes = "November 2024"
    df_mes = filtrar_periodo(df, mes)

    print("=" * 58)
    print(f"PROCESADOR ASFIES — Período: {mes}")
    print("=" * 58)

    kpis = kpis_globales(df_mes)
    print("\n── KPIs Globales ─────────────────────────────────")
    for k, v in kpis.items():
        print(f"  {k:<25}: ${v:,.2f}" if isinstance(v, float) and v > 1
              else f"  {k:<25}: {v}")

    print("\n── Resumen por Categoría ─────────────────────────")
    cat_df = resumen_por_categoria(df_mes)
    print(cat_df.to_string(index=False))

    print("\n── Resumen por Área ──────────────────────────────")
    area_df = resumen_por_area(df_mes)
    print(area_df.to_string(index=False))

    print("\n── Comparación Oct vs Nov ────────────────────────")
    comp = comparar_periodos(df, "October 2024", "November 2024")
    print(comp.to_string(index=False))

    print("\n── Insights ──────────────────────────────────────")
    for ins in generar_insights(df_mes, kpis, cat_df):
        print(f"  {ins['nivel']} | {ins['titulo']}")
        print(f"    → {ins['detalle']}")

    print("\n✅ Processor — sin errores")
