"""PAMPA v2: spread z sobre la curva cupón cero del Tesoro, comparado con v1 y el riesgo país."""
import importlib.util
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd
import requests

RAIZ = Path(__file__).resolve().parents[1]
PROCESADO = RAIZ / "data" / "processed"
PLAZOS = {"DGS6MO": 0.5, "DGS1": 1, "DGS2": 2, "DGS3": 3, "DGS5": 5, "DGS7": 7, "DGS10": 10, "DGS20": 20}
GRILLA = np.arange(0.5, 20.5, 0.5)

# Reutiliza los flujos de 02 (al importarlo, 02 vuelve a calcular las TIR)
spec = importlib.util.spec_from_file_location("paso02", RAIZ / "src" / "02_flujos_tir.py")
paso02 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(paso02)
FLUJOS = paso02.tablas


def bajar(serie):
    r = requests.get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={serie}", timeout=60)
    r.raise_for_status()
    return pd.read_csv(StringIO(r.text), na_values=".", index_col=0, parse_dates=True)[serie]


curva = pd.concat([bajar(s) for s in PLAZOS], axis=1).sort_index().dropna()


def cupon_cero(par):
    """Bootstrap semestral: de tasas par (%) a tasas cupón cero efectivas anuales."""
    c = np.interp(GRILLA, list(PLAZOS.values()), par) / 200
    descuento, suma = [], 0.0
    for cupon in c:
        d = (1 - cupon * suma) / (1 + cupon)
        descuento.append(d)
        suma += d
    return np.array(descuento) ** (-1 / GRILLA) - 1


def z_spread(precio, fecha, f, ceros):
    liquidacion = fecha + pd.offsets.BDay(1)
    futuro = f[f["fecha"] > liquidacion]
    t = (futuro["fecha"] - liquidacion).dt.days.to_numpy() / 365
    cf = futuro["total"].to_numpy()
    r = np.interp(t, GRILLA, ceros)
    bajo, alto = -0.5, 5.0
    for _ in range(60):
        z = (bajo + alto) / 2
        bajo, alto = (z, alto) if (cf / (1 + r + z) ** t).sum() > precio else (bajo, z)
    return z * 10000


res = pd.read_csv(PROCESADO / "spreads.csv", parse_dates=["fecha"])
ceros = {f: cupon_cero(curva.loc[:f].iloc[-1].to_numpy()) for f in res["fecha"].unique()}
res["z_pb"] = [z_spread(r.precio, r.fecha, FLUJOS[r.bono], ceros[r.fecha]) for r in res.itertuples()]
res["aporte_z"] = res["peso"] * res["z_pb"]
v = res.groupby("fecha")[["aporte", "aporte_z"]].sum().rename(columns={"aporte": "v1", "aporte_z": "v2"})
v.to_csv(PROCESADO / "pampa_v2.csv")

r = requests.get("https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais", timeout=60)
r.raise_for_status()
oficial = pd.DataFrame(r.json()).assign(fecha=lambda d: pd.to_datetime(d["fecha"])).set_index("fecha")["valor"]
t = v.join(oficial.rename("riesgo_pais"), how="inner")

print("\nContra el riesgo país (pb)")
for n in ["v1", "v2"]:
    d = t[n] - t["riesgo_pais"]
    print(f"{n}: mediana {d.median():.0f} | media {d.mean():.0f} | error absoluto medio {d.abs().mean():.0f} | "
          f"correlación diaria {t[n].diff().corr(t['riesgo_pais'].diff()):.2f}")
          