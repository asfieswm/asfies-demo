"""
============================================================
DOCUMENTACIÓN ASFIES
------------------------------------------------------------
Nombre:   fx_fetch.py
Tipo:     Script — Fetcher de tipo de cambio
Función:  Consultar USD/MXN desde Yahoo Finance via yfinance.
          Incluye modo demo (datos simulados realistas)
          cuando no hay conexión disponible.
Entrada:  Símbolo USDMXN=X · parámetros de período e intervalo
Salida:   Dict con cotización actual + DataFrame histórico
Decisión: yfinance es la fuente principal. El modo demo
          permite validar la app sin internet y sirve como
          respaldo en caso de falla temporal de Yahoo Finance.
Sustituye: Consultar manualmente el tipo de cambio en Google
           sin historial ni análisis
Fuente de datos: Yahoo Finance via yfinance (USDMXN=X)
Frecuencia de actualización: caché de 5 min (ttl=300 en app)
============================================================
"""

import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

SIMBOLO   = "USDMXN=X"
TZ_CDMX   = ZoneInfo("America/Mexico_City")


def obtener_cotizacion_actual() -> dict:
    """
    Retorna la cotización más reciente disponible de USD/MXN.
    Intenta yfinance primero; usa datos demo si falla.
    """
    try:
        ticker  = yf.Ticker(SIMBOLO)
        hist_2d = ticker.history(period="5d", interval="1d")

        if hist_2d.empty:
            raise ValueError("Yahoo Finance retornó datos vacíos.")

        cierre_actual   = float(hist_2d["Close"].iloc[-1])
        cierre_anterior = float(hist_2d["Close"].iloc[-2]) \
                          if len(hist_2d) >= 2 else cierre_actual

        var_absoluta   = round(cierre_actual - cierre_anterior, 4)
        var_porcentual = round((cierre_actual / cierre_anterior - 1) * 100, 3)

        ahora          = datetime.now(TZ_CDMX)
        fecha_dato_str = hist_2d.index[-1].strftime("%d %b %Y") \
                         if hasattr(hist_2d.index[-1], "strftime") \
                         else str(hist_2d.index[-1])[:10]

        return {
            "ok":                 True,
            "modo":               "live",
            "precio":             round(cierre_actual, 4),
            "cierre_anterior":    round(cierre_anterior, 4),
            "var_absoluta":       var_absoluta,
            "var_porcentual":     var_porcentual,
            "fecha_dato":         fecha_dato_str,
            "timestamp_consulta": ahora.strftime("%d %b %Y · %H:%M CST"),
            "timestamp_dt":       ahora,
            "fuente":             "Yahoo Finance · yfinance · USDMXN=X",
            "error":              None,
        }

    except Exception:
        return _cotizacion_demo()


def obtener_historico(period: str = "3mo", interval: str = "1d") -> pd.DataFrame:
    """
    Retorna DataFrame con histórico de USD/MXN.
    Columnas: fecha, open, high, low, close
    """
    try:
        ticker = yf.Ticker(SIMBOLO)
        hist   = ticker.history(period=period, interval=interval)

        if hist.empty:
            raise ValueError("Histórico vacío")

        hist = hist.reset_index()
        hist.columns = [c.lower() for c in hist.columns]
        if "date"     in hist.columns: hist = hist.rename(columns={"date":     "fecha"})
        if "datetime" in hist.columns: hist = hist.rename(columns={"datetime": "fecha"})

        hist["fecha"] = pd.to_datetime(hist["fecha"]).dt.tz_localize(None)
        hist = hist[["fecha","open","high","low","close"]].dropna(
            subset=["close"]).reset_index(drop=True)
        return hist

    except Exception:
        return _historico_demo(period)


# ── DATOS DEMO ─────────────────────────────────────────────
def _cotizacion_demo() -> dict:
    """Cotización simulada realista para modo sin conexión."""
    np.random.seed(int(datetime.now().strftime("%Y%m%d")))  # cambia cada día
    precio_base    = round(np.random.uniform(17.80, 20.60), 4)
    var_abs        = round(np.random.uniform(-0.25, 0.35), 4)
    cierre_ant     = round(precio_base - var_abs, 4)
    var_pct        = round(var_abs / cierre_ant * 100, 3) if cierre_ant else 0

    ahora = datetime.now(TZ_CDMX)
    return {
        "ok":                 True,
        "modo":               "demo",
        "precio":             precio_base,
        "cierre_anterior":    cierre_ant,
        "var_absoluta":       var_abs,
        "var_porcentual":     var_pct,
        "fecha_dato":         ahora.strftime("%d %b %Y"),
        "timestamp_consulta": ahora.strftime("%d %b %Y · %H:%M CST"),
        "timestamp_dt":       ahora,
        "fuente":             "Datos demo · Yahoo Finance no disponible",
        "error":              None,
    }


def _historico_demo(period: str = "3mo") -> pd.DataFrame:
    """Histórico simulado con comportamiento realista de USD/MXN."""
    dias_map = {"1mo": 30, "3mo": 90, "6mo": 180, "1y": 365}
    n_dias   = dias_map.get(period, 90)

    np.random.seed(42)
    fechas   = pd.date_range(end=datetime.today(), periods=n_dias, freq="B")
    precio   = 19.50
    precios  = []
    for _ in fechas:
        precio += np.random.normal(0.005, 0.12)
        precio  = max(17.5, min(21.5, precio))
        precios.append(round(precio, 4))

    df = pd.DataFrame({
        "fecha": fechas,
        "open":  [round(p + np.random.uniform(-0.05, 0.05), 4) for p in precios],
        "high":  [round(p + np.random.uniform(0.02, 0.15),  4) for p in precios],
        "low":   [round(p - np.random.uniform(0.02, 0.15),  4) for p in precios],
        "close": precios,
    })
    return df


# ── PRUEBA DIRECTA ─────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 55)
    print("FX FETCH — Consulta USD/MXN · ASFIES Proyecto 4")
    print("=" * 55)

    cot = obtener_cotizacion_actual()
    modo_badge = "🟢 LIVE" if cot["modo"] == "live" else "🟡 DEMO"
    signo      = "▲" if (cot["var_absoluta"] or 0) >= 0 else "▼"

    print(f"\n  Modo              : {modo_badge}")
    print(f"  Precio actual     : ${cot['precio']:.4f} MXN/USD")
    print(f"  Cierre anterior   : ${cot['cierre_anterior']:.4f}")
    print(f"  Variación diaria  : {signo} {cot['var_absoluta']:+.4f} "
          f"({cot['var_porcentual']:+.3f}%)")
    print(f"  Fecha del dato    : {cot['fecha_dato']}")
    print(f"  Consultado        : {cot['timestamp_consulta']}")
    print(f"  Fuente            : {cot['fuente']}")

    print("\n── Histórico (últimas 5 filas) ───────────────────")
    hist = obtener_historico("3mo")
    if not hist.empty:
        print(f"  Registros: {len(hist)} · "
              f"Mín: ${hist['close'].min():.4f} · "
              f"Máx: ${hist['close'].max():.4f}")
        print(hist.tail(5).to_string(index=False))
    else:
        print("  ⚠️  Sin datos")
