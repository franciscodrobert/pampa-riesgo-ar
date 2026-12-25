"""Baja los Globales en dólares MEP (D) desde data912 y los convierte a cable con GD30C/GD30D."""
from pathlib import Path

import pandas as pd
import requests

BONOS = ["GD29", "GD30", "GD35", "GD38", "GD41", "GD46"]
RAIZ = Path(__file__).resolve().parents[1]
CRUDO = RAIZ / "data" / "raw"
PROCESADO = RAIZ / "data" / "processed"
CRUDO.mkdir(parents=True, exist_ok=True)
PROCESADO.mkdir(parents=True, exist_ok=True)


def bajar(ticker):
    r = requests.get(f"https://data912.com/historical/bonds/{ticker}", timeout=60)
    r.raise_for_status()
    datos = r.json()
    if not isinstance(datos, list) or not datos:
        raise SystemExit(f"{ticker}: sin datos -> {datos}")
    df = pd.DataFrame(datos)
    df.to_csv(CRUDO / f"{ticker}.csv", index=False)
    return df.assign(date=pd.to_datetime(df["date"])).set_index("date")


mep = {b: bajar(b + "D") for b in BONOS}
factor = bajar("GD30C")["c"] / mep["GD30"]["c"]  # cable / MEP de cada día

tablas = []
for bono, df in mep.items():
    d = pd.DataFrame({"precio_mep": df["c"], "volumen": df["v"], "factor": factor}).dropna()
    d["precio_cable"] = d["precio_mep"] * d["factor"]
    tablas.append(d.assign(bono=bono))

precios = pd.concat(tablas).sort_index().loc["2025-01-01":]
precios.to_csv(PROCESADO / "precios_cable.csv", index_label="fecha")

print(precios.pivot(columns="bono", values="precio_cable").tail(5).round(2))
print("\nDías por bono desde 2025:")
print(precios["bono"].value_counts())
print(f"\nFactor cable/MEP desde 2025: mín {precios['factor'].min():.3f}, máx {precios['factor'].max():.3f}")