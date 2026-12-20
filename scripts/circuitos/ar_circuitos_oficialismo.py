# -*- coding: utf-8 -*-
"""Voto presidencial al OFICIALISMO por circuito electoral (Argentina). Primer municipio: Goya (Corrientes).

Extiende el panel regional (region = provincia) al nivel mas fino con resultados publicados: el circuito.
Oficialismo = el mismo que en data/panel_modelo_eleccion.csv: Kirchner 2003 (apoyado por Duhalde), FpV 2007, 2011 y 2015,
Juntos por el Cambio 2019 (Macri) y Union por la Patria 2023 (primera vuelta y balotaje).
Fuentes:
- 2003-2019: escrutinios provisorios por mesa de PoliticaArgentina/data_warehouse (archivos arg_presi_gral{anio}.csv, no
  incluidos por tamano; se indica la carpeta con la variable de entorno ESCRUTINIOS). La lista oficialista de cada archivo
  se identifico por su porcentaje nacional, que coincide con y_share_nacional del panel.
- 2023: DINE, resultados provisorios por mesa (data/circuitos/<municipio>/).
- Perfil censal 2022 de cada circuito: repositorio santimsoler/Analisis-electoral-a-nivel-cirucito-del-fpv.
Unidades comparables en el tiempo (Goya): en 2011 no existia el circuito 12C (sale del 12A) y el 13A cambio de tamano.
Salidas: data/circuitos/<municipio>/panel_circuitos_oficialismo.csv y results/circuitos/<municipio>/*.csv|png
Uso: ESCRUTINIOS=<carpeta con arg_presi_gral*.csv> MUNICIPIO=goya python scripts/circuitos/ar_circuitos_oficialismo.py
"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

# raiz del repositorio: si corre como archivo, sale de su ubicacion; pegado en Colab (no hay __file__) clona el repo
try:
    RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
except NameError:
    RAIZ = os.environ.get("RAIZ", "/content/Machine-learning---prediccion-electoral")
    if not os.path.exists(os.path.join(RAIZ, "data", "panel_modelo_eleccion.csv")):
        os.system(f"git clone -q --depth 1 https://github.com/santimsoler/Machine-learning---prediccion-electoral {RAIZ}")
MUNICIPIOS = {"goya": {"nombre": "Goya", "provincia": "Corrientes", "codprov_dine": "05", "depto_dine": "GOYA",
                       "unidades": {"00012": "12", "0012A": "12A+12C", "0012C": "12A+12C", "0012B": "12B", "00013": "13+13A",
                                    "0013A": "13+13A", "00014": "14", "00015": "15", "00016": "16"}}}
MUN = os.environ.get("MUNICIPIO", "goya"); M = MUNICIPIOS[MUN]
ESC = os.environ.get("ESCRUTINIOS", os.path.join(RAIZ, "data", "circuitos", "escrutinios"))
D = os.path.join(RAIZ, "data", "circuitos", MUN); R = os.path.join(RAIZ, "results", "circuitos", MUN)
os.makedirs(R, exist_ok=True)
# escrutinios por mesa 2003-2019: si no estan en la carpeta, se bajan de PoliticaArgentina/data_warehouse (5-8 MB cada uno)
URL_ESC = "https://raw.githubusercontent.com/PoliticaArgentina/data_warehouse/master/electorAr/data/escrutinios_provisorios/"
os.makedirs(ESC, exist_ok=True)
for _a in (2003, 2007, 2011, 2015, 2019):
    _f = os.path.join(ESC, f"arg_presi_gral{_a}.csv")
    if not os.path.exists(_f):
        import urllib.request
        print("bajando", os.path.basename(_f)); urllib.request.urlretrieve(URL_ESC + os.path.basename(_f), _f)
OFI = {2003: "0135", 2007: "0134", 2011: "0131", 2015: "0131", 2019: "00009"}   # lista oficialista en cada archivo
OFI_2023 = "UNION POR LA PATRIA"
norm = lambda c: str(c).strip().zfill(5)
panel = pd.read_csv(os.path.join(RAIZ, "data", "panel_modelo_eleccion.csv"))
panel = panel[panel.pais == "AR"].set_index("id_eleccion")
reg = pd.read_csv(os.path.join(RAIZ, "data", "panel_modelo_region.csv"))
# el panel regional escribe las provincias de dos formas segun el ano ("Corrientes" y "CORRIENTES")
reg = reg[(reg.pais == "AR") & (reg.region.str.upper() == M["provincia"].upper())].set_index("id_eleccion")

filas = []
for anio, k in OFI.items():
    f = os.path.join(ESC, f"arg_presi_gral{anio}.csv")
    if not os.path.exists(f):
        print("falta", f); continue
    e = pd.read_csv(f, dtype=str)
    e = e[(e.codprov == M["codprov_dine"]) & e.depto.str.upper().str.contains(M["depto_dine"])]
    vc = [c for c in e.columns if c not in ("codprov", "depto", "coddepto", "circuito", "mesa", "electores", "blancos", "nulos")]
    e[vc + ["electores"]] = e[vc + ["electores"]].apply(pd.to_numeric, errors="coerce").fillna(0)
    e["circuito"] = e.circuito.map(norm)
    t = e.groupby("circuito")[vc + ["electores"]].sum()
    filas.append(pd.DataFrame({"id_eleccion": f"AR-{anio}-PRES-1", "anio": anio, "vuelta": 1, "ofi": t[k],
                               "validos": t[vc].sum(axis=1), "electores": t.electores}))
for arch, vuelta in [("presidente_2023_goya_mesas.csv", 1), ("balotaje_2023_goya_mesas.csv", 2)]:
    f = os.path.join(D, arch)
    if not os.path.exists(f):
        continue
    v = pd.read_csv(f, dtype=str); v["v"] = v.votos_cantidad.astype(int); v["circuito"] = v.circuito_id.map(norm)
    pos = v[v.votos_tipo == "POSITIVO"]
    filas.append(pd.DataFrame({"id_eleccion": f"AR-2023-PRES-{vuelta}", "anio": 2023, "vuelta": vuelta,
                               "ofi": pos[pos.agrupacion_nombre == OFI_2023].groupby("circuito").v.sum(),
                               "validos": pos.groupby("circuito").v.sum(),
                               "electores": v.drop_duplicates("mesa_id").assign(e=lambda x: x.mesa_electores.astype(int)).groupby("circuito").e.sum()}))
C = pd.concat(filas).rename_axis("circuito").reset_index()
C["unidad"] = C.circuito.map(M["unidades"]).fillna(C.circuito)
P = C.groupby(["id_eleccion", "anio", "vuelta", "unidad"])[["ofi", "validos", "electores"]].sum().reset_index()
P["y_share_oficialismo"] = 100 * P.ofi / P.validos
P["y_share_nacional"] = P.id_eleccion.map(panel.y_share_nacional)
P["y_share_provincial"] = P.id_eleccion.map(reg.y_share_oficialismo)
P["y_desvio_nacional"] = P.y_share_oficialismo - P.y_share_nacional
P["y_desvio_provincial"] = P.y_share_oficialismo - P.y_share_provincial
P["ideologia_of"] = P.id_eleccion.map(panel.ideologia_of)
P["oficialismo_peronista"] = (P.anio != 2019).astype(int)
P.insert(0, "municipio", M["nombre"]); P.insert(1, "provincia", M["provincia"])
P.round(2).to_csv(os.path.join(D, "panel_circuitos_oficialismo.csv"), index=False)

# 1) tabla: voto al oficialismo por circuito y eleccion
T = P.pivot_table(index="unidad", columns="id_eleccion", values="y_share_oficialismo").round(1)
for i in T.columns:
    T.loc["Provincia", i] = round(reg.y_share_oficialismo.get(i, np.nan), 1)
    T.loc["Pais", i] = round(panel.y_share_nacional.get(i, np.nan), 1)
T.to_csv(os.path.join(R, "oficialismo_por_circuito.csv"))
print(T.to_string())

# 2) sensibilidad de cada circuito al clima nacional: pendiente del voto del circuito sobre el voto nacional,
#    solo elecciones con oficialismo peronista (2003-2015 y 2023, primera vuelta) para no mezclar signos
pp = P[(P.oficialismo_peronista == 1) & (P.vuelta == 1)]
sens = pp.groupby("unidad")[["y_share_nacional", "y_share_oficialismo", "y_desvio_nacional"]].apply(lambda g: pd.Series({
    "pendiente_vs_nacional": np.polyfit(g.y_share_nacional, g.y_share_oficialismo, 1)[0],
    "desvio_medio_vs_nacional": g.y_desvio_nacional.mean(), "elecciones": len(g)}))
# 3) el desvio de 2019 (oficialismo no peronista) frente al de los oficialismos peronistas
d19 = P[P.anio == 2019].set_index("unidad").y_desvio_nacional
sens["desvio_2019_macri"] = d19
perfil = pd.read_csv(os.path.join(D, "perfil_censal_2022_circuitos.csv"))
perfil["unidad"] = perfil.iloc[:, 0].map(lambda c: M["unidades"].get(norm(c), c))
pf = perfil.groupby("unidad")[["% hogares con NBI", "% 20-29 con secundario completo o mas", "poblacion 2022"]].apply(lambda g: pd.Series({
    "pct_nbi_2022": np.average(g["% hogares con NBI"], weights=g["poblacion 2022"]),
    "pct_secundario_20_29_2022": np.average(g["% 20-29 con secundario completo o mas"], weights=g["poblacion 2022"])}))
sens = sens.join(pf).round(2)
sens.to_csv(os.path.join(R, "sensibilidad_circuitos.csv"))
print("\n", sens.to_string())
print("\ncorrelacion entre circuitos: desvio medio (oficialismos peronistas) vs NBI:",
      round(np.corrcoef(sens.desvio_medio_vs_nacional, sens.pct_nbi_2022)[0, 1], 2),
      "| desvio 2019 (Macri) vs NBI:", round(np.corrcoef(sens.desvio_2019_macri, sens.pct_nbi_2022)[0, 1], 2))

# grafico
fig, ax = plt.subplots(1, 2, figsize=(12, 4.8))
orden = ["AR-2003-PRES-1", "AR-2007-PRES-1", "AR-2011-PRES-1", "AR-2015-PRES-1", "AR-2019-PRES-1", "AR-2023-PRES-1", "AR-2023-PRES-2"]
x = range(len(orden)); et = ["2003", "2007", "2011", "2015", "2019\n(Macri)", "2023", "2023\nbalotaje"]
for u in T.index:
    ys = [T.loc[u].get(i, np.nan) for i in orden]
    est = dict(lw=2.5, color="black") if u == "Pais" else dict(lw=2.5, color="tab:green") if u == "Provincia" else dict(lw=1, alpha=.7)
    ax[0].plot(x, ys, marker="o", label=u, **est)
ax[0].set_xticks(list(x), et); ax[0].set_ylabel("% votos validos del oficialismo"); ax[0].legend(fontsize=7, ncol=2, frameon=False)
ax[0].set_title(f"{M['nombre']}: voto al oficialismo por circuito")
ax[1].scatter(sens.pct_nbi_2022, sens.desvio_medio_vs_nacional, label="Oficialismos peronistas (media)", color="tab:blue")
ax[1].scatter(sens.pct_nbi_2022, sens.desvio_2019_macri, label="2019 (Macri)", color="tab:orange")
for u, r in sens.iterrows():
    ax[1].annotate(u, (r.pct_nbi_2022, r.desvio_medio_vs_nacional), fontsize=7, xytext=(3, 3), textcoords="offset points")
ax[1].axhline(0, color="grey", lw=.8); ax[1].set_xlabel("Hogares con NBI 2022 (%)"); ax[1].set_ylabel("Desvio respecto del voto nacional (puntos)")
ax[1].legend(fontsize=8, frameon=False); ax[1].set_title("Desvio del circuito segun su pobreza")
for a_ in ax: a_.spines[["top", "right"]].set_visible(False)
fig.tight_layout(); fig.savefig(os.path.join(R, "oficialismo_circuitos.png"), dpi=150)
print("guardado en", R)
try:                                         # en Colab muestra el grafico debajo de la celda
    from IPython.display import Image, display; display(Image(os.path.join(R, "oficialismo_circuitos.png")))
except Exception:
    pass
