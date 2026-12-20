# -*- coding: utf-8 -*-
"""Voto presidencial al OFICIALISMO por departamento y por circuito en toda una provincia (por defecto Corrientes).

Misma definicion de oficialismo que el panel (Kirchner 2003, FpV 2007-2015, Juntos por el Cambio 2019, Union por la
Patria 2023). Para cada departamento y cada circuito: voto al oficialismo, desvio respecto del pais y de la provincia,
sensibilidad al clima nacional (pendiente sobre el voto nacional en las elecciones con oficialismo peronista) y desvio
de 2019 (oficialismo no peronista). Despues se relaciona con el perfil censal 2022.
Insumos en data/circuitos/<provincia>/:
- circuitos_unidades.csv y circuitos_voto_perfil.csv (unidades comparables y perfil censal por circuito, del repositorio
  Analisis-electoral-a-nivel-cirucito-del-fpv); circuitos_unidades.gpkg para el mapa.
- presidente2023_generales_corrientes.csv y presidente2023_segundavuelta_corrientes.csv (DINE), si estan.
- 2003-2019: escrutinios por mesa de PoliticaArgentina/data_warehouse (se bajan solos si no estan).
Uso: PROVINCIA=corrientes python scripts/circuitos/ar_circuitos_oficialismo_provincia.py
"""
import os, re, unicodedata, urllib.request
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

try:
    RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
except NameError:   # pegado en Colab
    RAIZ = os.environ.get("RAIZ", "/content/Machine-learning---prediccion-electoral")
    if not os.path.exists(os.path.join(RAIZ, "data", "panel_modelo_eleccion.csv")):
        os.system(f"git clone -q --depth 1 https://github.com/santimsoler/Machine-learning---prediccion-electoral {RAIZ}")
PROVS = {"corrientes": {"nombre": "Corrientes", "codprov_dine": "05", "prov": 18}}
PV = os.environ.get("PROVINCIA", "corrientes"); M = PROVS[PV]
D = os.path.join(RAIZ, "data", "circuitos", PV); R = os.path.join(RAIZ, "results", "circuitos", PV); os.makedirs(R, exist_ok=True)
ESC = os.environ.get("ESCRUTINIOS", os.path.join(RAIZ, "data", "circuitos", "escrutinios")); os.makedirs(ESC, exist_ok=True)
URL = "https://raw.githubusercontent.com/PoliticaArgentina/data_warehouse/master/electorAr/data/escrutinios_provisorios/"
OFI = {2003: "0135", 2007: "0134", 2011: "0131", 2015: "0131", 2019: "00009"}
norm = lambda c: str(c).strip().zfill(5)
llano = lambda s: unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper().strip()
pd.set_option("display.width", 250)

panel = pd.read_csv(os.path.join(RAIZ, "data", "panel_modelo_eleccion.csv")); panel = panel[panel.pais == "AR"].set_index("id_eleccion")
reg = pd.read_csv(os.path.join(RAIZ, "data", "panel_modelo_region.csv"))
reg = reg[(reg.pais == "AR") & (reg.region.str.upper() == M["nombre"].upper())].set_index("id_eleccion")
U = pd.read_csv(os.path.join(D, "circuitos_unidades.csv"), dtype={"circuito": str}); U["circuito"] = U.circuito.map(norm)

filas = []
for anio, k in OFI.items():
    f = os.path.join(ESC, f"arg_presi_gral{anio}.csv")
    if not os.path.exists(f):
        print("bajando", os.path.basename(f)); urllib.request.urlretrieve(URL + os.path.basename(f), f)
    e = pd.read_csv(f, dtype=str); e = e[e.codprov == M["codprov_dine"]]
    vc = [c for c in e.columns if c not in ("codprov", "depto", "coddepto", "circuito", "mesa", "electores", "blancos", "nulos")]
    e[vc + ["electores"]] = e[vc + ["electores"]].apply(pd.to_numeric, errors="coerce").fillna(0)
    e["circuito"] = e.circuito.map(norm); e["clave"] = e.depto.map(llano)
    t = e.groupby(["clave", "circuito"])[vc + ["electores"]].sum()
    filas.append(pd.DataFrame({"id_eleccion": f"AR-{anio}-PRES-1", "anio": anio, "vuelta": 1, "ofi": t[k],
                               "validos": t[vc].sum(axis=1), "electores": t.electores}).reset_index())
for arch, vuelta in [("presidente2023_generales_corrientes.csv", 1), ("presidente2023_segundavuelta_corrientes.csv", 2)]:
    f = os.path.join(D, arch)
    if not os.path.exists(f):
        print("falta", arch, "(2023 queda afuera hasta que este)"); continue
    v = pd.read_csv(f, dtype=str); v["v"] = v.votos_cantidad.astype(int); v["circuito"] = v.circuito_id.map(norm)
    v["clave"] = v.seccion_nombre.map(llano); pos = v[v.votos_tipo == "POSITIVO"]; gk = ["clave", "circuito"]
    filas.append(pd.DataFrame({"id_eleccion": f"AR-2023-PRES-{vuelta}", "anio": 2023, "vuelta": vuelta,
                               "ofi": pos[pos.agrupacion_nombre == "UNION POR LA PATRIA"].groupby(gk).v.sum(),
                               "validos": pos.groupby(gk).v.sum(),
                               "electores": v.drop_duplicates("mesa_id").assign(e=lambda x: x.mesa_electores.astype(int)).groupby(gk).e.sum()}).reset_index())
C = pd.concat(filas).fillna({"ofi": 0})
dep = pd.read_csv(os.path.join(D, "departamentos.csv")); dep["clave"] = dep.departamento.map(llano)
C = C.merge(dep[["clave", "dpto", "departamento"]], on="clave").merge(U, on=["dpto", "circuito"], how="left")
C["unidad"] = C.unidad.fillna(C.circuito.str.lstrip("0"))


def armar(P, claves):
    P = P.groupby(claves + ["id_eleccion", "anio", "vuelta"])[["ofi", "validos", "electores"]].sum().reset_index()
    P["y_share_oficialismo"] = 100 * P.ofi / P.validos
    P["y_share_nacional"] = P.id_eleccion.map(panel.y_share_nacional)
    P["y_share_provincial"] = P.id_eleccion.map(reg.y_share_oficialismo)
    P["y_desvio_nacional"] = P.y_share_oficialismo - P.y_share_nacional
    P["y_desvio_provincial"] = P.y_share_oficialismo - P.y_share_provincial
    P["oficialismo_peronista"] = (P.anio != 2019).astype(int)
    return P


def sensibilidad(P, claves):
    pp = P[(P.oficialismo_peronista == 1) & (P.vuelta == 1)]
    s = pp.groupby(claves)[["y_share_nacional", "y_share_oficialismo", "y_desvio_nacional"]].apply(lambda g: pd.Series({
        "pendiente_vs_nacional": np.polyfit(g.y_share_nacional, g.y_share_oficialismo, 1)[0] if len(g) >= 3 else np.nan,
        "desvio_medio_peronista": g.y_desvio_nacional.mean(), "elecciones": len(g)}))
    s["desvio_2019_macri"] = P[P.anio == 2019].set_index(claves).y_desvio_nacional
    return s


# departamentos
PD = armar(C, ["dpto", "departamento"]); PD.round(2).to_csv(os.path.join(D, "panel_departamentos_oficialismo.csv"), index=False)
SD = sensibilidad(PD, ["dpto", "departamento"]).round(2)
TD = PD.pivot_table(index="departamento", columns="id_eleccion", values="y_share_oficialismo").round(1)
TD.to_csv(os.path.join(R, "oficialismo_por_departamento.csv")); SD.to_csv(os.path.join(R, "sensibilidad_departamentos.csv"))
print(SD.sort_values("desvio_medio_peronista").to_string())
# circuitos (unidades comparables, sin las de menos de 200 electores)
PC = armar(C, ["dpto", "departamento", "unidad"])
chicos = PC[PC.anio == PC.anio.max()].groupby(["dpto", "unidad"]).electores.sum() < 200
PC = PC[~PC.set_index(["dpto", "unidad"]).index.isin(chicos[chicos].index)]
PC.round(2).to_csv(os.path.join(D, "panel_circuitos_oficialismo.csv"), index=False)
SC = sensibilidad(PC, ["dpto", "departamento", "unidad"])
perf = pd.read_csv(os.path.join(D, "circuitos_voto_perfil.csv"), dtype={"unidad": str})
SC = SC.reset_index().merge(perf[["dpto", "unidad", "poblacion 2022", "% hogares con NBI", "% ocupados sin aportes",
                                  "% 20-29 con secundario completo o mas", "% sin cobertura de salud", "electores / poblacion"]],
                            on=["dpto", "unidad"], how="left")
SC.round(2).to_csv(os.path.join(R, "sensibilidad_circuitos.csv"), index=False)
ok = SC[SC["electores / poblacion"].between(0.4, 1.2)]
vs = ["% hogares con NBI", "% ocupados sin aportes", "% 20-29 con secundario completo o mas", "% sin cobertura de salud"]
cor = pd.DataFrame({c: [ok[c].corr(ok.desvio_medio_peronista), ok[c].corr(ok.desvio_2019_macri), ok[c].corr(ok.pendiente_vs_nacional)] for c in vs},
                   index=["desvio medio (oficialismo peronista)", "desvio 2019 (Macri)", "pendiente vs nacional"]).T.round(2)
cor.to_csv(os.path.join(R, "correlaciones_circuitos.csv"))
print(f"\n{len(SC)} unidades; correlaciones entre {len(ok)} con electores/poblacion entre 0,4 y 1,2:\n", cor.to_string())

# grafico: desvio de cada circuito con oficialismo peronista y en 2019, segun NBI
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
for a_, col, tit in [(ax[0], "desvio_medio_peronista", "Oficialismos peronistas (media 2003-2015 y 2023)"), (ax[1], "desvio_2019_macri", "2019 (Macri)")]:
    a_.scatter(ok["% hogares con NBI"], ok[col], s=np.sqrt(ok["poblacion 2022"].fillna(100)) / 2, alpha=.6)
    cap = ok[ok.dpto == 18021]
    a_.scatter(cap["% hogares con NBI"], cap[col], s=np.sqrt(cap["poblacion 2022"]) / 2, color="tab:red", alpha=.7, label="Capital")
    a_.axhline(0, color="grey", lw=.8); a_.set_xlabel("Hogares con NBI 2022 (%)"); a_.set_ylabel("Desvio del voto nacional (puntos)")
    a_.set_title(tit); a_.spines[["top", "right"]].set_visible(False); a_.legend(frameon=False, fontsize=8)
fig.suptitle(f"{M['nombre']}: desvio del voto al oficialismo por circuito segun pobreza", fontsize=12)
fig.tight_layout(); fig.savefig(os.path.join(R, "oficialismo_circuitos_nbi.png"), dpi=150); plt.close(fig)
print("guardado en", R)
