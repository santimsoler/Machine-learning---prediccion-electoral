# Principales determinantes del voto en Latinoamérica

Base de datos y código del trabajo final del seminario **Big Data, Machine Learning e Inteligencia Artificial** (M73, Maestría en Economía Aplicada, FCE-UBA).

**Pregunta:** ¿cuánto del voto al oficialismo en elecciones presidenciales latinoamericanas se explica por la aprobación del presidente, la economía, la pobreza, la competencia y la ideología? La unidad de análisis es la elección-vuelta; la heterogeneidad regional es un complemento.

## Contenido del dataset (versión actual)
- **12 países:** Argentina, Bolivia, Brasil, Chile, Colombia, Costa Rica, Ecuador, México, Panamá, Paraguay, Perú y Uruguay.
- **102 elecciones-vuelta** (76 elecciones país-año; 1989–2026). Variable a predecir: `y_share_nacional` = % de votos válidos del oficialismo.
- **Panel regional:** 1.617 filas (región × elección) con `y_share_oficialismo` y variables regionales (voto a la izquierda, ideología media del voto, pobreza relativa). Cobertura regional parcial en Bolivia, Paraguay, Costa Rica y México; Ecuador y Panamá solo a nivel nacional.

## Archivos principales (`data/`)
| Archivo | Descripción |
|---|---|
| `panel_modelo_eleccion.csv` | Panel por elección-vuelta (102 filas, 73 columnas), con valores faltantes sin imputar |
| `panel_modelo_completo.csv` | Versión para modelar: 28 predictores sin celdas vacías (imputación por mediana del país), con indicadores `<variable>_imp` |
| `panel_modelo_region.csv` | Panel por región y elección (1.617 filas, 147 columnas) |
| `LEEME.md` | Documentación de cada fuente, regla de construcción, advertencias y casos dudosos |
| `candidatos_ampliacion.csv`, `competencia_ampliacion.csv` | Candidatos, ideología y medidas de competencia de BO, PY, EC, MX, CR y PA |
| `insumos/` | Archivos auxiliares de la ampliación (Banco Mundial, tablas por estado/provincia, Latinobarómetro procesado) |

Leer primero `data/LEEME.md`: describe los casos dudosos (oficialismo ambiguo), las variables imputadas y los límites de cada fuente.

## Fuentes
Resultados electorales de organismos oficiales y Wikipedia; aprobación presidencial (Executive Approval Database y encuestas puntuales), Latinobarómetro (aprobación y percepción económica), Banco Mundial/WDI y FMI (macro, pobreza, fiscal), V-Party y CHES-LA (ideología de partidos), y fuentes nacionales de pobreza regional (INE, DANE, INEI, CASEN, UDAPE, IBGE/IPEA, EPH).

## Código (`scripts/`)
Los scripts se corrieron sobre una carpeta de trabajo con `final/`, `data_ampliacion/`, `data_ampliacion2/`, `wb/`, y los insumos crudos (Latinobarómetro, EAD, V-Party, CHES-LA) que **no** se incluyen por tamaño y licencia. Sirven como documentación reproducible de cada paso. Orden de la ampliación a 12 países:

1. `ampliacion_nacional.py` → `ampliacion_competencia.py` → `ampliacion_regional_py.py` → `percepcion_economica_panel.py` → `confianza_ecuador_bce.py` → `confianza_paraguay_bcp.py` → `regional_bo_py_ideologia_pobreza.py` (Bolivia, Paraguay, Ecuador)
2. `lb_agregar_2018_2023.py`, luego `bash scripts/run_post_mx_cr_pa.sh` (México, Costa Rica, Panamá, aprobación completa, variables `us_*`, inflación, mandato, panel completo y filas regionales de Costa Rica y México)

## Limitaciones conocidas
- Aprobación sin dato real en 5 elecciones (CL-1989, BO-1993, BO-1997, PY-1993, PY-1998); se imputa en `panel_modelo_completo`.
- Candidatos menores de varias elecciones de Costa Rica, Panamá y México 1994 con porcentajes aproximados; juicios de ideología marcados como pendientes (Costa Rica 2022 y 2026, Panamá 2019 y 2024).
- Sin regional para Ecuador, Panamá, Costa Rica 2018 (segunda vuelta), 2022 y 2026; sin pobreza regional de México y Costa Rica.
- 8 elecciones con oficialismo dudoso (`oficialismo_dudoso = 1`).

## Segunda entrega (Big Data, Machine Learning e IA – FCE-UBA)
Regresión del voto nacional del oficialismo con validación temporal en ventana expansiva, hiperparámetros con validación interna, imputación dentro del pipeline, un único benchmark (promedio histórico por vuelta), una fuente de texto (Wikipedia) y conjunto de prueba (2022–2026) evaluado una sola vez.
- **Informe:** `docs/segunda_entrega_determinantes_voto.pdf`
- **Notebook (reproduce todo):** `notebooks/entrega2_notebook.ipynb` – abrir en Colab: https://colab.research.google.com/github/santimsoler/Machine-learning---prediccion-electoral/blob/main/notebooks/entrega2_notebook.ipynb
- **Scripts:** `scripts/entrega2/` (`e2_core.py` núcleo de validación; `e2_stage1…9` etapas; `colab_texto_wikipedia.py` descarga y conteo del texto).
- **Datos nuevos:** `data/texto_conteos.csv` (conteos de diccionario por elección, desde Wikipedia), `data/fuerza_partido_previa.csv` (fuerza histórica del partido oficialista).
- **Resultados:** `results/entrega2/` (tablas de validación, prueba, ablación, robustez).

## Nivel circuito: Argentina (`scripts/circuitos/`)

Extiende el panel regional (provincias) al nivel más fino con resultados publicados, el circuito electoral, con la misma definición de oficialismo que `panel_modelo_eleccion.csv`: Kirchner 2003, FpV 2007-2015, Juntos por el Cambio 2019 y Unión por la Patria 2023 (primera vuelta y balotaje). Empieza por Goya (Corrientes) y se sigue con el resto de la provincia.

- **Script:** `scripts/circuitos/ar_circuitos_oficialismo.py` (`MUNICIPIO=goya`; los escrutinios por mesa 2003-2019 de [PoliticaArgentina/data_warehouse](https://github.com/PoliticaArgentina/data_warehouse) se indican con `ESCRUTINIOS=<carpeta>`).
- **Panel:** `data/circuitos/goya/panel_circuitos_oficialismo.csv`, una fila por circuito y elección, con el voto del oficialismo y su desvío respecto del país y de la provincia.
- **Perfil censal 2022 por circuito:** del repositorio [Analisis-electoral-a-nivel-cirucito-del-fpv](https://github.com/santimsoler/Analisis-electoral-a-nivel-cirucito-del-fpv).

**Goya.** El desvío de cada circuito respecto del voto nacional cambia de signo según quién sea el oficialismo:

| Circuito | NBI 2022 | Desvío medio con oficialismo peronista | Desvío 2019 (Macri) |
|---|---|---|---|
| 12 (centro) | 5,4% | +0,3 | +11,6 |
| 12A+12C | 9,4% | +10,7 | −2,9 |
| 12B | 14,8% | +19,8 | −16,5 |
| 13+13A | 14,1% | +16,0 | −10,1 |
| 14 | 10,4% | +17,1 | −17,2 |
| 15 | 25,9% | +22,1 | −20,9 |
| 16 | 20,2% | +21,2 | −16,8 |

Entre circuitos, la correlación del desvío con el NBI es +0,83 con oficialismos peronistas y −0,78 en 2019. Los circuitos pobres no votan al oficialismo sino al peronismo: el desvío regional depende de la identidad del oficialismo, no solo del clima nacional. Con oficialismos peronistas, los circuitos pobres además amplifican el clima nacional: por cada punto que cambia el voto nacional, el 12 cambia 1,15 y los rurales cerca de 2. Son 7 unidades y es descriptivo.

![Circuitos](results/circuitos/goya/oficialismo_circuitos.png)

**Corrientes, toda la provincia** (`scripts/circuitos/ar_circuitos_oficialismo_provincia.py`, `PROVINCIA=corrientes`). Mismo análisis, 2003-2023, para los 25 departamentos y 158 unidades comparables de circuitos. Las unidades y el perfil censal salen del repositorio Analisis-electoral-a-nivel-cirucito-del-fpv; los radios se reparten entre circuitos por las construcciones.

- **Departamentos:** con oficialismo peronista, los 25 votaron al oficialismo por encima del país. Capital, 0,8 puntos más; Mburucuyá, San Roque y San Miguel, más de 21. En 2019, con Macri, Capital y San Cosme lo votaron 11 y 14 puntos por encima del país y San Miguel, 16 por debajo.
- **Circuitos (97 con padrón coherente):** el desvío respecto del país cambia de signo según quién gobierna:

| Variable | Desvío con oficialismo peronista | Desvío 2019 (Macri) | Pendiente sobre el voto nacional |
|---|---|---|---|
| Sin obra social, prepaga ni plan | +0,70 | −0,73 | +0,67 |
| Ocupados sin aportes | +0,69 | −0,63 | +0,61 |
| Jóvenes de 20 a 29 con secundario completo | −0,51 | +0,69 | −0,56 |
| Hogares con NBI | +0,45 | −0,51 | +0,46 |

Resultados en `results/circuitos/corrientes/`; panel en `data/circuitos/corrientes/panel_circuitos_oficialismo.csv` y `panel_departamentos_oficialismo.csv`.
