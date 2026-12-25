"""Spread de cada Global contra el Tesoro de EE.UU. y el índice PAMPA."""
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
PROCESADO = RAIZ / "data" / "processed"
PLAZOS = {"DGS1": 1, "DGS2": 2, "DGS3": 3, "DGS5": 5, "DGS7": 7, "DGS10": 10}

# Curva del Tesoro (FRED, Reserva Federal de St. Louis)
series = []
for serie in PLAZOS:
    r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}", timeout=60)
    r.raise_for_status()
    d = pd.read_csv(StringIO(r.text), na_values=".", index_col=0, parse_dates=True)
    series.append(d[serie])
curva = pd.concat(series, axis=1).sort_index().dropna()
curva.to_csv(RAIZ / "data" / "raw" / "tesoro_eeuu.csv", index_label="fecha")

res = pd.read_csv(PROCESADO / "tir.csv", parse_dates=["fecha"])
curva_dia = curva.reindex(res["fecha"], method="ffill")  # último dato disponible
par = np.array([np.interp(d, list(PLAZOS.values()), c) for d, c in zip(res["duration"], curva_dia.to_numpy())])
res["tesoro"] = ((1 + par / 200) ** 2 - 1) * 100  # a tasa efectiva anual, como la TIR
res["spread_pb"] = (res["tir"] - res["tesoro"]) * 100

# Ponderadores: data/montos.csv con columnas bono,monto (capital pendiente en circulación, millones USD)
archivo = RAIZ / "data" / "montos.csv"
if archivo.exists():
    montos = pd.read_csv(archivo).set_index("bono")["monto"]
    res["vm"] = res["bono"].map(montos) * res["paridad"] / 100
    assert res["vm"].notna().all(), "Falta el monto de algún bono"
    metodo = "valor de mercado"
else:
    res["vm"] = 1.0
    metodo = "PROVISORIO: ponderación igual (falta data/montos.csv)"

res["peso"] = res["vm"] / res.groupby("fecha")["vm"].transform("sum")
res["aporte"] = res["peso"] * res["spread_pb"]
pampa = res.groupby("fecha")["aporte"].sum().rename("pampa_pb")
res.to_csv(PROCESADO / "spreads.csv", index=False)
pampa.to_csv(PROCESADO / "pampa.csv")

print(res[res["fecha"] == res["fecha"].max()][["bono", "tir", "tesoro", "spread_pb", "peso"]].round(2).to_string(index=False))
print(f"\nPAMPA ({metodo})")
print(pampa.tail(5).round(0).to_string())