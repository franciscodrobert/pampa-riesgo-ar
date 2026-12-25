"""Flujos de los Globales (Decreto 676/2020, anexo USD ley NY) y TIR y duration diarias."""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PROCESADO = RAIZ / "data" / "processed"

# cuotas: (primer pago, último pago, % del capital en cada cuota)
# cupones: (vigente desde, tasa anual %)
BONOS = {
    "GD29": {"cuotas": ("2025-01-09", "2029-07-09", [10] * 10),
             "cupones": [("2020-09-04", 1.0)]},
    "GD30": {"cuotas": ("2024-07-09", "2030-07-09", [4] + [8] * 12),
             "cupones": [("2020-09-04", 0.125), ("2021-07-09", 0.5), ("2023-07-09", 0.75), ("2027-07-09", 1.75)]},
    "GD35": {"cuotas": ("2031-01-09", "2035-07-09", [10] * 10),
             "cupones": [("2020-09-04", 0.125), ("2021-07-09", 1.125), ("2022-07-09", 1.5), ("2023-07-09", 3.625),
                         ("2024-07-09", 4.125), ("2027-07-09", 4.75), ("2028-07-09", 5.0)]},
    "GD38": {"cuotas": ("2027-07-09", "2038-01-09", [100 / 22] * 22),
             "cupones": [("2020-09-04", 0.125), ("2021-07-09", 2.0), ("2022-07-09", 3.875), ("2023-07-09", 4.25),
                         ("2024-07-09", 5.0)]},
    "GD41": {"cuotas": ("2028-01-09", "2041-07-09", [100 / 28] * 28),
             "cupones": [("2020-09-04", 0.125), ("2021-07-09", 2.5), ("2022-07-09", 3.5), ("2029-07-09", 4.875)]},
    "GD46": {"cuotas": ("2025-01-09", "2046-07-09", [100 / 44] * 44),
             "cupones": [("2020-09-04", 0.125), ("2021-07-09", 1.125), ("2022-07-09", 1.5), ("2023-07-09", 3.625),
                         ("2024-07-09", 4.125), ("2027-07-09", 4.375), ("2028-07-09", 5.0)]},
}


def semestres(desde, hasta):
    """Todos los 9 de enero y 9 de julio entre dos fechas."""
    return [f for a in range(desde.year, hasta.year + 1) for f in (pd.Timestamp(a, 1, 9), pd.Timestamp(a, 7, 9))
            if desde <= f <= hasta]


def flujos(b):
    """Pagos por cada 100 de valor nominal original."""
    primera, ultima, montos = b["cuotas"]
    amort = dict(zip(semestres(pd.Timestamp(primera), pd.Timestamp(ultima)), montos))
    assert len(amort) == len(montos) and abs(sum(montos) - 100) < 1e-6
    residual, inicio, filas = 100.0, pd.Timestamp("2020-09-04"), []
    for pago in semestres(pd.Timestamp("2021-07-09"), pd.Timestamp(ultima)):
        tasa = [t for d, t in b["cupones"] if pd.Timestamp(d) <= inicio][-1]
        dias = 305 if inicio == pd.Timestamp("2020-09-04") else 180  # primer cupón más largo (30/360)
        filas.append({"fecha": pago, "residual": residual, "interes": residual * tasa / 100 * dias / 360,
                      "amortizacion": amort.get(pago, 0.0)})
        residual -= amort.get(pago, 0.0)
        inicio = pago
    f = pd.DataFrame(filas)
    f["total"] = f["interes"] + f["amortizacion"]
    return f


def tir_y_duration(precio, fecha, f):
    liquidacion = fecha + pd.offsets.BDay(1)
    futuro = f[f["fecha"] > liquidacion]
    t = (futuro["fecha"] - liquidacion).dt.days.to_numpy() / 365
    cf = futuro["total"].to_numpy()
    bajo, alto = -0.5, 5.0
    for _ in range(100):
        medio = (bajo + alto) / 2
        bajo, alto = (medio, alto) if (cf / (1 + medio) ** t).sum() > precio else (bajo, medio)
    vp = cf / (1 + medio) ** t
    return medio, (t * vp).sum() / vp.sum(), futuro["residual"].iloc[0]

tablas = {bono: flujos(b) for bono, b in BONOS.items()}
pd.concat([f.assign(bono=b) for b, f in tablas.items()]).to_csv(PROCESADO / "flujos.csv", index=False)

precios = pd.read_csv(PROCESADO / "precios_cable.csv", parse_dates=["fecha"])
filas = []
for r in precios.itertuples():
    tir, duration, residual = tir_y_duration(r.precio_cable, r.fecha, tablas[r.bono])
    filas.append({"fecha": r.fecha, "bono": r.bono, "precio": r.precio_cable, "residual": residual,
                  "paridad": r.precio_cable / residual * 100, "tir": tir * 100, "duration": duration})
res = pd.DataFrame(filas)
res.to_csv(PROCESADO / "tir.csv", index=False)

print(res[res["fecha"] == res["fecha"].max()].drop(columns="fecha").round(2).to_string(index=False))