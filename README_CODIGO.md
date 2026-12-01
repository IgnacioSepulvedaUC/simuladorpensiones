# Guía del código: qué hace cada `.py` y cómo usarlo

Todo el código es propio (escrito por Claude). Librerías externas: `numpy`, `pandas`, `scipy`, `cvxpy` (Clarabel),
`highspy` (HiGHS), `pyarrow`, `matplotlib`, `openpyxl`, `nbformat`, `nbconvert`. Cada `.py` está también en `txt/`.

Convenciones comunes:

- **Sin validación de insumos.** El código toma las columnas exactas de tus tablas (en minúscula). Si una columna no
  existe o cambia de nombre, falla.
- **Estilo.** `pandas` encadenado con `.assign(col=lambda df_: ...)`.
- **Unidades.** Los insumos monetarios vienen en US\$ Mill. y se pasan a CLP con el dólar de fin de mes (`datos.a_clp`).
  El modelo trabaja en CLP y reporta en US\$ Mill. reales del t0.
- **Ejes de los arreglos del motor.**
  - `V`: variante. Solo existe la variante con costo, así que `V` = 1 y se usa el índice `[0]`.
  - `n`: trayectoria. `T`: mes. `G`: fondo (5 MF o 10 FFGG).
  - `K`: categoría. Son 10, en el orden de `normativa.CATEGORIAS`.
  - `S`: peldaño de la escalera, igual a 3 roles × `madurez_max_anios`.

## Flujo de trabajo

```
datos del usuario ──► data/insumos_usuario.xlsx ─┐
normativa y supuestos ► data/normativa/limites_parametros.xlsx ─┤
                                                               ▼
        jupyter/01_funciones (explica)   02_resultados (calibra + Parte II)   03_escenarios_emision (Parte I)
                                                               │
                                                               ▼
                    outputs/tablas, outputs/figuras ──► scripts/informe.py, scripts/paper.py
```

Orden de ejecución, desde la raíz del proyecto:

```bash
# 0. (opcional) regenerar el Excel de límites y parámetros, si cambias la norma o un supuesto en el script
python scripts/construir_limites.py . ruta/a/flujos_mf_ffgg
# 1. (si cambian tus datos) cargar la población por afiliado al Excel de datos
python scripts/agregar_poblacion.py . ruta/poblacion.parquet
# 2. (si cambias el texto o el código de los notebooks) regenerarlos
python scripts/nb_funciones.py . && python scripts/nb_resultados.py . && python scripts/nb_escenarios.py .
# 3. ejecutar los notebooks (el 03 lee data/interim/modelo.pkl y sim.npz que escribe el 02)
cd jupyter
jupyter nbconvert --to notebook --execute --inplace 01_funciones.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=14400 02_resultados.ipynb
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=14400 03_escenarios_emision.ipynb
cd ..
# 4. informe HTML y paper PDF (requiere pdflatex)
python scripts/informe.py .
python scripts/paper.py .
```

En la hoja `parametros` de `limites_parametros.xlsx`, lo que controla la corrida es:

- `n_trayectorias`, `semilla`, `fecha_fin`;
- `bloques_simulacion`: número de bloques con semilla propia. El resultado depende de este valor;
- `procesos`: núcleos en paralelo; 0 usa todos;
- `g_emision`: crecimiento real del financiamiento neto en el escenario de 3%.

## `py/`: módulos del modelo

### `normativa.py`: límites y parámetros normativos

Lee `limites_parametros.xlsx` y construye las matrices normativas por trimestre de trayectoria `q` (0–161) y por mes.

| Función | Qué hace |
|---|---|
| `leer(ruta)` | Todas las hojas en un `dict`; `N['par']` es la serie parámetro → valor |
| `etapa_de_q`, `q_inicio_etapa`, `q_cohorte(b, m_conv)` | Etapa E1–E10 de cada `q`, y `q` de una cohorte `m_conv` meses después de la conversión |
| `bandas_q`, `topes_q`, `pesos_estrategicos` | Bandas del Anexo 1 interpoladas, topes 1.A y 1.E, y $w^\star(q)$ (proyección del punto medio con cvxpy) |
| `cobertura_benchmark_matriz(cb, fechas)` | Cobertura del índice por mes × `q` × categoría. La regla se evalúa el día 1 del mes siguiente a cada fin de mes |
| `cobertura_minima_matriz(cm, fechas)` | Letra D por mes × `q`, con el mismo criterio de fechas |
| `corredor_q`, `led_q`, `led_mf`, `tasas_cotizacion` | Corredor de duración E6–E10, LED de FFGG y MF, y tasas de cotización por mes |

Uso: `N = nm.leer('data/normativa/limites_parametros.xlsx'); par = N['par']`.

### `datos.py`: tablas del usuario a insumos del modelo

| Función | Qué hace |
|---|---|
| `fx_mensual(fx)` | Dólar y UF de fin de mes (CLP por unidad) |
| `a_clp(df, cols, fxm)` | Columnas en US\$ Mill. a CLP con el dólar de fin de mes de la fecha de cada fila |
| `niveles_curvas`, `factores` | Tasas de cada curva en los nodos DV01 y factores mensuales para la cópula |
| `retornos_mf`, `composicion_mf` | Retorno de cada MF neto de flujos y pesos por categoría |
| `duracion_rfe(act, ind, t0)` | Duración física (`activos`) y del índice de la RFE |
| `derivados_t0(swap, ndf, cortes, fxm)` | Libros de swaps (DV01 por moneda y nodo, MtM) y NDF (cobertura) al t0 |
| `cfi_t0(act, nemo, mapa, roles, cortes)` | Posición CFI fuera de la escalera: valor, duración, rol y nodo de su curva |
| `estado_inicial(pob, cohortes, uf0)` | Estado demográfico y saldos por cohorte y sexo desde la población agregada |

### `bonos.py`: escalera de bonos y motor de emisiones

Los bonos RFG y RFC se agrupan por rol de curva (`rfg_uf`, `rfg_clp`, `rfc_uf`) y año de vencimiento.

| Función / clase | Qué hace |
|---|---|
| `vencimientos(des)`, `clasificar(...)` | Vencimiento, categoría, rol y moneda de cada nemotécnico |
| `cronogramas(des, nems, anio0, M, cols)` | Flujos por unidad de nominal original por mes. `cols` elige `pcje_cupon`, `pcje_vencimiento` o ambos |
| `escalera_t0(cls, des, stk, act, uf_m, t0, K)` | Escalera al t0. Devuelve `N, C, Ca, V`: nominal de mercado por peldaño, cronograma total, parte de capital (`pcje_vencimiento`) y valor de cada MF por peldaño |
| `emitidos`, `perfiles_emision(...)` | Bonos emitidos por año (Δ stock por nemotécnico). Composición por peldaño `ns`, cronogramas `ps` (total) y `pa` (capital) |
| `historia_emision(stk, des, cls, uf_m, anios, tramos, t0)` | Historia por tipo y año en UF: emisión bruta (aumentos de stock por nemotécnico), compra AFP en las colocaciones (`stock_afp`), vencimientos + cupones de mercado, $\theta$ y $\Delta$. Devuelve también la participación de cada tramo en la emisión bruta y los vencimientos + cupones de enero al mes del t0 |
| `ar1_bruta(Eb)` | AR(1) del log de la emisión bruta por tipo respecto de su tendencia lineal: $b$, residuos centrados y tendencia |
| `tramo_peldanio(tramos, K)` | Tramo de `tramos_indice` de cada peldaño |
| `precio`, `revalorizar`, `interpolar`, `nodo` | Precio, duración y convexidad exactos con la curva interpolada en la duración; nodo DV01 de una duración |
| `Escalera(N, C, Ca, L0, uf0, plazos, cortes, K, n, ns, ps, pa, res, D0, g, tr, b, sh, th10, vc0, theta=None)` | Escalera por trayectoria. `D0` = $\Delta_0$, `sh` = reparto por tramo, `th10` = $\theta^{p10}$, `vc0` = vencimientos + cupones de ene–nov del t0 |
| `.mes(L_ant, dy, uf, mo)` | Reprecia un mes por DV01 de su nodo y acumula los vencimientos + cupones de mercado del año. Devuelve el flujo por unidad y su parte de capital |
| `.diciembre(L, uf, rng, *tenencias, demanda=None, tenencia=None)` | Baja un peldaño, emite y revaloriza. Emisión $\max(\min(N,K),0)$ con $N=VC+\Delta_0(1+g)^te^d$ y $K=\max(\text{Dem}-H,0)/\theta^{p10}$; con `theta` emite el calce: $\max(\text{Dem}/\theta-\text{stock vivo},0)$. Deja `Nec` y `Kap` |

### `copulas.py`: cópula t

`ajustar_t(X, nus)` ajusta $R$ por tau de Kendall y $\nu$ por verosimilitud perfilada. `simular_t(cop, n, rng)`
simula en la escala de las marginales empíricas. `condicional_t(cop, idx_c, x_c, rng)` simula condicional a algunas
dimensiones; se usa para el cambio de fondo dado $(r^A_{t-1}, r^E_{t-1})$.

### `retornos.py`: mercados y derivados

| Función / clase | Qué hace |
|---|---|
| `simular_factores(cop, n, T, rng)` | Factores mensuales (n, T, d) desde la cópula |
| `Mercado(...)` | Traduce factores a retornos de las clases agregadas, a variaciones de tasa por rol y nodo, al dólar y a la UF |
| `Mercado.paso`, `.categorias`, `.rfl_indice` | Avanza un mes; da retornos con cobertura $h$ y el índice RFL de duración $D$ |
| `pnl_ndf(cob_clp, fx)`, `pnl_swap(dv01, dy)` | P&L de NDF y de swaps |
| `muestrear_pcje`, `cambio_fondo` | Cambio de fondo entre MF: prorrata afiliado en el origen y prorrata fondo en el destino |

### `demografia.py`: afiliados

`tablas(...)` arma la mortalidad proyectada y las rentas. `ingresos(...)` da los nuevos afiliados indexados a la WPP.
`calibrar_pagos(...)` calibra $\lambda$ (retiro programado) y $\pi^{RV}$. `Poblacion(est, demo, par, n).paso(...)`
avanza un mes: muertes, pensiones, ingresos, aportes, CRP y pagos.

### `rebalanceo.py`: reportafoleo con costo

| Función | Qué hace |
|---|---|
| `resolver(t, wt, c, gamma, lo, hi, G, g)` | $\min\tfrac{\gamma}{2}\lVert w-t\rVert^2+\sum c_k\lvert w_k-\tilde w_k\rvert$ con cajas y grupos, vectorizado. Es la Proposición 1 del paper: umbral suave y bisección |
| `limites_ffgg`, `limites_mf` | Bandas del Anexo 1 y Cuadro A de los MF en forma de cajas y grupos |
| `benchmark_mf(B, W_coh)` | Cartera FFGG de los afiliados de cada MF |
| `costos(tabla)`, `costo(...)` | Costo proporcional por categoría y su monto |

### `portafolios.py`: programa lineal de la RFL

`LPEscalera(G, cat_s).resolver(x, D, cap, T, lo, hi, D_obj, c_s)` asigna la RFL de los FFGG por peldaño (HiGHS) con:

- el stock como tope;
- el corredor de duración (casi duro, $\kappa$);
- la duración preferida ($\epsilon$);
- el costo por peldaño.

Devuelve la tenencia, lo que no cabe (queda en IIF), lo transado y el déficit de duración.

### `motor.py`: simulación mensual

| Función | Qué hace |
|---|---|
| `simular(est, fechas, m_conv, F, merc, cart, demo, par, cop_p, r_ini, rng, meses_lp)` | Corre `n` trayectorias de MF y FFGG (con costo) desde el t0. Detalle abajo |
| `simular_paralelo(est, fechas, m_conv, cop_r, merc, cart, demo, par, cop_p, r_ini, meses_lp, n, bloques, procesos)` | Divide las trayectorias en `bloques` con semilla propia (`SeedSequence(semilla).spawn`) y los corre en `procesos` núcleos (`ProcessPoolExecutor`). Une las salidas por el eje de trayectorias. **Es la que usan los notebooks** |
| `Cartera`, `valores`, `nav`, `comprar`, `prorratear`, `vender_regla`, `swaps_mes`, `trasladar`, `liberar` | Piezas de la cartera: valor por categoría, compras y ventas sobre la escalera, garantía y traslado en especie entre etiquetas |

Contenido de `simular`:

- demografía y cambio de fondo;
- prorrateo del flujo neto antes de los retornos;
- mercado, escalera, cupones y vencimientos;
- NDF, forwards UF y swaps con garantía;
- conversión al 31-03-2027;
- reportafoleo anual, programa lineal de la RFL y enganche de DV01 con LED;
- emisiones: $\min(N,K)$ con necesidad y capacidad de absorción, o calce.

Devuelve un `dict` de arreglos `float32`. Los ejes son `(V, n, ...)`, o `(n, ...)` en mercado y demografía.

Uso típico (como en el notebook 02):

```python
import motor as mo
sim = mo.simular_paralelo(est, fechas, m_conv, cop_r, merc, cart, demo, P, cop_p, r_ini, meses_lp,
                          n=500, bloques=16, procesos=os.cpu_count())
np.savez('data/interim/sim.npz', **sim)
```

Salidas principales de `sim`, donde `<k>` es `mf` o `fg`:

| Clave | Contenido |
|---|---|
| `A_<k>` | Patrimonio por fondo |
| `flujo_<k>` | Compras netas por categoría y componente: flujo neto, cambio de fondo, reportafoleo, garantía |
| `rot_<k>`, `costo_<k>` | Rotación y costos: reportafoleo, cambio de fondo, NDF, swaps, forward UF |
| `dv_<k>`, `mtm_<k>`, `gar_<k>`, `venta_<k>` | Swaps y garantía |
| `cob_<k>` | Nocional NDF |
| `fwd_<k>`, `pfwd_<k>` | Forward UF: nocional y P&L |
| `cupon_<k>`, `amort_<k>` | Flujos de la escalera: total y parte de capital |
| `fnd_<k>` | Flujo demográfico asignado a la RFL |
| `fn3_<k>` | `fnd_<k>` separado en cotizaciones (con CRP), RV y PP (con herencias), (V, n, T, 3) |
| `nfc_<k>` | Flujo demográfico del sistema por componente, (V, n, T, 3); el de FFGG es cero hasta la conversión |
| `rfl_<k>` | Valor de la RFL |
| `pt_<k>`, `ptr_fg` | Participación en el stock: total por tipo, y por tipo × tramo |
| `lp_*`, `part_*`, `dvc_fg` | Programa lineal, participación por nodo y corredor en DV01 |
| `emision`, `mv_mkt`, `uf`, `tc` | Mercado |
| `nec_emi`, `cap_emi` | Necesidad de financiamiento y capacidad de absorción por tipo en cada diciembre, (n, T, 2), CLP |
| `conversion` | Traspaso de la conversión |

### `graficos.py`

`estilo()` (paleta y tipografía), `abanico(ax, x, Y, color, etiqueta, bandas)` (mediana y percentiles), `miles(ax)`
(separador de miles), `guardar(fig, ruta)`.

## `scripts/`: preparación, notebooks e informes

Todos reciben como primer argumento la ruta del proyecto (`.`).

| Script | Uso | Qué hace |
|---|---|---|
| `construir_limites.py` | `python scripts/construir_limites.py . <ruta_flujos_mf_ffgg>` | Arma `data/normativa/limites_parametros.xlsx` desde la normativa digitada (Anexos 1 y 2, coberturas, corredor, LED, Cuadro A, cotización, FAPP), los mapas de curvas, nodos DV01, tramos, regla de garantía, costos y la hoja `parametros`. Para cambiar un supuesto se edita aquí o directo en el Excel |
| `agregar_poblacion.py` | `python scripts/agregar_poblacion.py . <poblacion.parquet o .csv>` | Agrega la foto por afiliado a celdas (año y mes de nacimiento, edad, sexo, estado, tipo de pensión, fondo) y reemplaza la hoja `poblacion` del Excel de datos |
| `construir_insumos_excel.py` | `python scripts/construir_insumos_excel.py . [ruta_poblacion]` | Arma `data/insumos_usuario.xlsx` desde `data/usuario/*.csv` y `data/externos` (una hoja por tabla, columnas exactas, hoja `leeme`) |
| `generar_datos_usuario.py` | `python scripts/generar_datos_usuario.py . <ruta_flujos_mf_ffgg>` | Solo para desarrollo: genera **réplicas sintéticas** de tus tablas con el mismo esquema en `data/usuario/`. Con datos reales no se usa |
| `sintetico_stock_afp.py` | `python scripts/sintetico_stock_afp.py .` | Solo para desarrollo: agrega `stock_afp` a la réplica sintética de `stock.csv` (fracción AFP del t0 por nemotécnico, escalada hacia atrás). Correr después de `generar_datos_usuario.py` y antes de `construir_insumos_excel.py`. Con datos reales no se usa |
| `nb_util.py` | (módulo) | Clase `NB` para armar notebooks con `nbformat` (`md`, `co`, `guardar`) y la cabecera común `CABECERA` |
| `nb_funciones.py` | `python scripts/nb_funciones.py .` | Genera `jupyter/01_funciones.ipynb`: cada función con su matemática y un ejemplo |
| `nb_resultados.py` | `python scripts/nb_resultados.py .` | Genera `jupyter/02_resultados.ipynb`. Ver detalle abajo |
| `nb_escenarios.py` | `python scripts/nb_escenarios.py .` | Genera `jupyter/03_escenarios_emision.ipynb`. Ver detalle abajo |
| `informe.py` | `python scripts/informe.py .` | `outputs/html/informe_final.html` autocontenido (figuras embebidas; MathJax en línea) |
| `paper.py` | `python scripts/paper.py .` | `outputs/paper/paper.tex` y `paper.pdf` (requiere `pdflatex`). Lee `resumen.json`, `resumen_escenarios.json` y las tablas |

Contenido de `02_resultados.ipynb`:

- **Calibración:** cópulas, escalera, historia de emisiones (bruta, vencimientos + cupones, θ, Δ) y su AR(1), CFI, derivados y $\lambda$, $\pi^{RV}$, $\phi$. Escribe
  `data/interim/modelo.pkl`.
- **Parte II:** MF frente a FFGG con la emisión de calce. Cubre conversión, AUM, reportafoleo, flujos,
  descomposición de la RFL (6.1, con el flujo neto en cotizaciones, RV y PP), flujo neto del sistema por componente
  (6.2), coberturas (NDF, forward UF, spot, fases), LED, TE, stock y corredor DV01.
- **Anexos:** cambio de fondo y garantías.
- **Salidas:** `data/interim/sim.npz` y `outputs/tablas/resumen.json`.

Contenido de `03_escenarios_emision.ipynb` (Parte I):

- escenarios 1%, 3% y 6%, simulados con los mismos bloques y semillas; el calce se lee de `sim.npz`;
- necesidad, capacidad de absorción y emisión (3.1); saturación, duración, DV01 y LED;
- densidades de flujos con la columna de la conversión de marzo de 2027;
- participación en el stock (densidades y heatmap por tramo);
- flujos en US\$ por fase de cobertura;
- descomposición de la RFL, con el flujo neto en cotizaciones, RV y PP.
- **Salida:** `outputs/tablas/resumen_escenarios.json`.

Los notebooks se regeneran desde estos scripts. Si editas un `.ipynb` a mano, la próxima regeneración pisa el cambio.
Para cambios permanentes, edita el `nb_*.py` correspondiente.

## Qué tocar para adaptar el modelo

| Quiero… | Dónde |
|---|---|
| Usar mis datos | Reemplazar las hojas de `data/insumos_usuario.xlsx`, con las mismas columnas |
| Cambiar trayectorias, semilla, núcleos o bloques | Hoja `parametros`: `n_trayectorias`, `semilla`, `procesos`, `bloques_simulacion` |
| Cambiar el crecimiento del financiamiento neto | `g_emision`. Los escenarios 1% y 6% están en `nb_escenarios.py` (`G`) |
| Cambiar la capacidad de absorción (percentil de θ, años de $\Delta_0$) | `nb_resultados.py`: `th10_e` y `D0_e` en la calibración de la escalera |
| Cambiar costos de transacción, $\gamma$, plazo de swaps o costo del forward UF | Hojas `costos_transaccion` y `parametros` |
| Cambiar los tramos de los índices | Hoja `tramos_indice` |
| Cambiar la regla de cobertura de inflación o el carry | `motor.py`: `rfl_uf` (nocional) y el bloque de P&L `p_fwd` |
| Cambiar la definición de spot US\$ o de las fases | `nb_escenarios.py` (`metricas`, `FASES`) y `nb_resultados.py` (`spot_m`, `FASES`) |
| Cambiar las partes del flujo neto | `motor.py`: `cm_m` y `cm_g` (paso 1); `NF3` en `nb_resultados.py` y `nb_escenarios.py` |
