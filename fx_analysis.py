"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   fx_analysis.py
Tipo:     Script — Motor de análisis cambiario
Función:  Calcular métricas de variación, tendencia y
          posición relativa del USD/MXN. Generar insights
          en lenguaje de negocio (ES/EN).
Entrada:  DataFrame histórico + dict cotización (fx_fetch.py)
Salida:   Dict de métricas + lista de insights
Decisión: Separar análisis de consulta y visualización.
          Insights en lenguaje de negocio, no financiero
          técnico — el prospecto es director, no trader.
Sustituye: Interpretación manual del tipo de cambio sin
           contexto de tendencia ni rango histórico
Fuente de datos: Calculado sobre datos de fx_fetch.py
Frecuencia de actualización: Recalcula con cada fetch
============================================================
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta


def calcular_metricas(hist: pd.DataFrame, cot: dict) -> dict:
    """
    Calcula métricas de análisis sobre el histórico.
    Retorna dict con todas las variables para la UI.
    """
    if hist.empty or not cot.get("ok"):
        return _metricas_vacias()

    close    = hist["close"]
    precio   = cot["precio"]
    n        = len(close)

    # Variaciones por período
    def var_pct(dias):
        if n > dias:
            base = float(close.iloc[-(dias+1)])
            return round((precio / base - 1) * 100, 2) if base else 0.0
        return None

    var_7d  = var_pct(7)
    var_30d = var_pct(30)
    var_90d = var_pct(min(89, n-1))

    # Rango del período
    max_90d = round(float(close.max()), 4)
    min_90d = round(float(close.min()), 4)
    rango   = max_90d - min_90d

    # Posición relativa (0% = mínimo, 100% = máximo)
    posicion_rango = round((precio - min_90d) / rango * 100, 1) if rango > 0 else 50.0

    # Medias móviles
    ma7  = round(float(close.tail(7).mean()),  4) if n >= 7  else None
    ma30 = round(float(close.tail(30).mean()), 4) if n >= 30 else None

    # Tendencia 7d: pendiente de regresión lineal
    if n >= 7:
        y    = close.tail(7).values
        x    = np.arange(len(y))
        coef = np.polyfit(x, y, 1)
        tendencia_7d = "alcista" if coef[0] > 0.01 else (
                       "bajista" if coef[0] < -0.01 else "lateral")
    else:
        tendencia_7d = "lateral"

    # Volatilidad 30d (std de retornos diarios)
    if n >= 5:
        retornos   = close.pct_change().dropna()
        volatilidad = round(float(retornos.tail(30).std() * 100), 3)
    else:
        volatilidad = None

    return {
        "precio":          precio,
        "var_dia_abs":     cot["var_absoluta"],
        "var_dia_pct":     cot["var_porcentual"],
        "var_7d":          var_7d,
        "var_30d":         var_30d,
        "var_90d":         var_90d,
        "max_90d":         max_90d,
        "min_90d":         min_90d,
        "posicion_rango":  posicion_rango,
        "ma7":             ma7,
        "ma30":            ma30,
        "tendencia_7d":    tendencia_7d,
        "volatilidad_30d": volatilidad,
        "n_registros":     n,
    }


def generar_insights(metricas: dict, lang: str = "es") -> list:
    """
    Genera insights en lenguaje de negocio según las métricas.
    """
    if not metricas or metricas.get("precio") is None:
        return []

    T = {
        "es": {
            "ni_alerta":     "🔴 Alerta",
            "ni_atencion":   "🟡 Atención",
            "ni_positivo":   "🟢 Positivo",
            "ni_neutro":     "⚪ Estable",
            # Insight 1: depreciación fuerte
            "i1_t": "Depreciación significativa hoy",
            "i1_d": "El peso se depreció {pct:+.2f}% respecto al cierre anterior. "
                    "Los pagos en dólares pendientes hoy son más costosos.",
            "i1_r": "Revisar compromisos de pago en USD programados para hoy o esta semana.",
            # Insight 2: apreciación
            "i2_t": "Fortalecimiento del peso hoy",
            "i2_d": "El peso se apreció {pct:+.2f}% respecto al cierre anterior. "
                    "Ventana favorable para liquidar obligaciones en dólares.",
            "i2_r": "Considerar adelantar pagos en USD o recargar posición en dólares.",
            # Insight 3: zona alta del trimestre
            "i3_t": "Tipo de cambio en zona alta del trimestre",
            "i3_d": "El USD/MXN está en el {pos:.0f}% superior de su rango de 90 días "
                    "(máx: ${max:.4f}). Costos importados en nivel elevado.",
            "i3_r": "Evaluar cobertura cambiaria o diferir compras en dólares si es posible.",
            # Insight 4: zona baja del trimestre
            "i4_t": "Tipo de cambio en zona baja del trimestre",
            "i4_d": "El USD/MXN está en el {pos:.0f}% inferior de su rango de 90 días "
                    "(mín: ${min:.4f}). Condición favorable para compras en dólares.",
            "i4_r": "Oportunidad para adelantar pagos en USD o constituir reserva en dólares.",
            # Insight 5: tendencia semanal depreciatoria
            "i5_t": "Tendencia depreciatoria esta semana",
            "i5_d": "El peso acumula {pct:+.2f}% de depreciación en los últimos 7 días.",
            "i5_r": "Monitorear posición en dólares. Ajustar proyecciones de costos importados.",
            # Insight 6: estabilidad
            "i6_t": "Tipo de cambio estable",
            "i6_d": "Variación diaria de {pct:+.2f}% y tendencia lateral. "
                    "El tipo de cambio se mantiene dentro de rango habitual.",
            "i6_r": "Condiciones cambiarias sin presión inmediata.",
        },
        "en": {
            "ni_alerta":     "🔴 Alert",
            "ni_atencion":   "🟡 Attention",
            "ni_positivo":   "🟢 Positive",
            "ni_neutro":     "⚪ Stable",
            "i1_t": "Significant depreciation today",
            "i1_d": "The peso depreciated {pct:+.2f}% vs. yesterday's close. "
                    "USD-denominated payments today are more expensive.",
            "i1_r": "Review USD payment commitments scheduled for today or this week.",
            "i2_t": "Peso strengthening today",
            "i2_d": "The peso appreciated {pct:+.2f}% vs. yesterday's close. "
                    "Favorable window to settle dollar-denominated obligations.",
            "i2_r": "Consider advancing USD payments or replenishing dollar reserves.",
            "i3_t": "Exchange rate in quarterly high zone",
            "i3_d": "USD/MXN is in the top {pos:.0f}% of its 90-day range "
                    "(max: ${max:.4f}). Imported costs at elevated level.",
            "i3_r": "Evaluate FX hedging or defer USD purchases if possible.",
            "i4_t": "Exchange rate in quarterly low zone",
            "i4_d": "USD/MXN is in the bottom {pos:.0f}% of its 90-day range "
                    "(min: ${min:.4f}). Favorable conditions for USD purchases.",
            "i4_r": "Opportunity to advance USD payments or build dollar reserves.",
            "i5_t": "Depreciation trend this week",
            "i5_d": "The peso has accumulated {pct:+.2f}% depreciation over the last 7 days.",
            "i5_r": "Monitor dollar position. Adjust imported cost projections.",
            "i6_t": "Stable exchange rate",
            "i6_d": "Daily change of {pct:+.2f}% and lateral trend. "
                    "Exchange rate within normal range.",
            "i6_r": "No immediate FX pressure.",
        },
    }[lang]

    insights = []
    p   = metricas
    pct = p["var_dia_pct"] or 0

    # Regla 1: depreciación > 1%
    if pct >= 1.0:
        insights.append({
            "nivel":         T["ni_alerta"],
            "titulo":        T["i1_t"],
            "detalle":       T["i1_d"].format(pct=pct),
            "recomendacion": T["i1_r"],
        })
    # Regla 2: apreciación > 1%
    elif pct <= -1.0:
        insights.append({
            "nivel":         T["ni_positivo"],
            "titulo":        T["i2_t"],
            "detalle":       T["i2_d"].format(pct=pct),
            "recomendacion": T["i2_r"],
        })

    # Regla 3: zona alta del trimestre (>80% del rango)
    if p["posicion_rango"] >= 80:
        insights.append({
            "nivel":         T["ni_alerta"],
            "titulo":        T["i3_t"],
            "detalle":       T["i3_d"].format(pos=p["posicion_rango"], max=p["max_90d"]),
            "recomendacion": T["i3_r"],
        })
    # Regla 4: zona baja del trimestre (<20% del rango)
    elif p["posicion_rango"] <= 20:
        insights.append({
            "nivel":         T["ni_positivo"],
            "titulo":        T["i4_t"],
            "detalle":       T["i4_d"].format(pos=p["posicion_rango"], min=p["min_90d"]),
            "recomendacion": T["i4_r"],
        })

    # Regla 5: tendencia depreciatoria semanal > 2%
    if p["var_7d"] and p["var_7d"] >= 2.0:
        insights.append({
            "nivel":         T["ni_atencion"],
            "titulo":        T["i5_t"],
            "detalle":       T["i5_d"].format(pct=p["var_7d"]),
            "recomendacion": T["i5_r"],
        })

    # Regla 6: todo estable (sin ninguna alerta anterior)
    if not insights:
        insights.append({
            "nivel":         T["ni_neutro"],
            "titulo":        T["i6_t"],
            "detalle":       T["i6_d"].format(pct=pct),
            "recomendacion": T["i6_r"],
        })

    return insights


def _metricas_vacias() -> dict:
    return {k: None for k in [
        "precio","var_dia_abs","var_dia_pct","var_7d","var_30d","var_90d",
        "max_90d","min_90d","posicion_rango","ma7","ma30",
        "tendencia_7d","volatilidad_30d","n_registros"
    ]}


# ── PRUEBA DIRECTA ─────────────────────────────────────────
if __name__ == "__main__":
    from fx_fetch import obtener_cotizacion_actual, obtener_historico

    cot  = obtener_cotizacion_actual()
    hist = obtener_historico("3mo")
    met  = calcular_metricas(hist, cot)

    print("=" * 55)
    print("FX ANALYSIS — USD/MXN · ASFIES Proyecto 4")
    print("=" * 55)
    print(f"\n  Precio           : ${met['precio']:.4f}")
    print(f"  Var. diaria      : {met['var_dia_pct']:+.3f}%")
    print(f"  Var. 7d          : {met['var_7d']:+.2f}%" if met['var_7d'] else "  Var. 7d: N/A")
    print(f"  Var. 30d         : {met['var_30d']:+.2f}%" if met['var_30d'] else "  Var. 30d: N/A")
    print(f"  Rango 90d        : ${met['min_90d']:.4f} – ${met['max_90d']:.4f}")
    print(f"  Posición rango   : {met['posicion_rango']:.1f}%")
    print(f"  Tendencia 7d     : {met['tendencia_7d']}")
    print(f"  Volatilidad 30d  : {met['volatilidad_30d']:.3f}%" if met['volatilidad_30d'] else "")

    print("\n── Insights ES ───────────────────────────────────")
    for i in generar_insights(met, "es"):
        print(f"  {i['nivel']} | {i['titulo']}")
        print(f"    {i['detalle']}")

    print("\n── Insights EN ───────────────────────────────────")
    for i in generar_insights(met, "en"):
        print(f"  {i['nivel']} | {i['titulo']}")

    print("\n✅ fx_analysis.py — sin errores")
