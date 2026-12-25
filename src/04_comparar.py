import matplotlib.pyplot as plt
import pandas as pd
import requests

pampa = pd.read_csv("data/processed/pampa.csv", parse_dates=["fecha"]).set_index("fecha")["pampa_pb"]
r = requests.get("https://api.argentinadatos.com/v1/finanzas/indices/riesgo-pais", timeout=60)
r.raise_for_status()
oficial = pd.DataFrame(r.json()).assign(fecha=lambda d: pd.to_datetime(d["fecha"])).set_index("fecha")["valor"]

t = pd.concat([pampa, oficial.rename("riesgo_pais")], axis=1, join="inner").sort_index()
t["diferencia"] = t["pampa_pb"] - t["riesgo_pais"]
print(t["diferencia"].describe().round(0))
print("Correlación de cambios diarios:", round(t["pampa_pb"].diff().corr(t["riesgo_pais"].diff()), 2))
t[["pampa_pb", "riesgo_pais"]].plot(title="PAMPA vs. riesgo país (pb)")
plt.savefig("data/processed/comparacion.png", dpi=150)
