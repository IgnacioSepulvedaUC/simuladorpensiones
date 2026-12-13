# README teórico: transición de multifondos a Fondos Generacionales, oferta de bonos y derivados

**Qué es.** La especificación de lo que vamos a modelar y de cómo hacerlo. Tiene dos capas:

- **Normativa exacta.** Fechas, estructura, bandas, límites, benchmark, desempeño y cotizaciones, con su fuente. Lo
  que todavía no está definido por norma queda marcado como **[pendiente NCG]** o **[supuesto]**.
- **Metodología ideal.** Cómo se haría sin restricción de datos ni de cómputo. El repositorio actual
  (`ffgg_copulas_traspasos`) es una implementación parcial; la §11 lista las brechas y la §12 las decisiones a
  consultar antes de construir.

Estado normativo al 30-nov-2026. Fuentes en la §13.

---

## 0. Notación

| Símbolo | Significado |
|---|---|
| $t$ | mes calendario (fin de mes); $t_0$ = 30-11-2026 |
| $\ell$ | Fondo Generacional (FG), $\ell=1,\dots,10$; $f\in\{A,\dots,E\}$ multifondo (MF) |
| $q_\ell(t)$ | trimestre de trayectoria del FG $\ell$ en $t$: $q=0$ fondo inicial (etapa 1), $q=1,\dots,160$ fondos intermedios, $q=161$ consolidación (etapa 10) |
| $e(q)$ | etapa: $e=1$ si $q=0$; $e=2+\lfloor (q-1)/20\rfloor$ si $1\le q\le160$; $e=10$ si $q=161$ |
| $k$ | categoría de activo del Régimen de Inversión (RI), §3.1 |
| $b_{\ell,k}(q)$ | asignación estratégica (cartera de referencia) informada por la AFP |
| $w_{\ell,k,t}$ | cartera física; $x$ tenencias en pesos; $A_{\ell,t}$ patrimonio |
| $j$ | tramo de duración de los índices de renta fija local: 2–5, 5–7, 7–9, 9–12, >12 años |
| $a$ | Administradora (7 AFP) |

---

## 1. Qué vamos a responder

1. **Oferta de bonos (Parte I).** ¿Cuánta renta fija local (RFL: gobierno y corporativos con grado de inversión)
   demandarán los FG, en qué tramos de duración y en qué momento? ¿Cuánto tendrían que emitir el Fisco y los emisores
   corporativos para que las AFP no saturen el stock? ¿Qué pasa con la duración de las etapas 6–10, el uso de swaps y
   el límite de derivados cuando la oferta no acompaña?
2. **La reforma por sí misma (Parte II).** Con la misma demografía, mercados y emisión, ¿qué cambia entre MF y FG?
   Conversión del 1-abr-2027, reportafoleo, rotación, desaparición del cambio de fondo, coberturas y tracking error.
3. **Divisas y derivados.** Demanda de NDF y spot de US\$ por fase de la cobertura del benchmark; forwards UF/CLP;
   swaps CLP y USD; garantías y razón de cobertura de liquidez (RCL); consumo del LED.
4. **Precios.** ¿Cuánto mueve la demanda de los FG las tasas locales por tramo (premio por escasez), dado que la
   demanda de un fondo que sigue un índice es casi inelástica?
5. **Afiliados.** Distribución de saldos y pensiones por cohorte, y el costo para el afiliado de las restricciones de
   stock y de la regla de desempeño.

---

## 2. Calendario normativo

| Fecha | Hito | Fuente | Tratamiento |
|---|---|---|---|
| 26-03-2025 | Publicación de la Ley 21.735 en el Diario Oficial | Ley 21.735 | — |
| 01-08-2025 | Comienza la cotización del empleador (1%: 0,1% CCI + 0,9% seguro social) | Ley 21.735, art. 4° transitorio | §8 |
| 03-07-2026 | RI de FG en consulta (Res. Ex. N° 910) | SP | reemplazado |
| 01-08-2026 | Cotización del empleador 3,5%: 0,1% CCI + 0,9% CRP + 2,5% seguro social | art. 4° transitorio | §8 |
| 01-09-2026 | **RI definitivo** (Res. Ex. N° 1.195) | SP | §3–§5 |
| 10-09-2026 | **Índices de referencia** y cobertura cambiaria de la cartera de referencia (Res. Ex. N° 1.244) | SP | §5.1 |
| 30-10-2026 | Se agregan índices de gobierno en pesos a la categoría gobierno nacional (Res. Ex. N° 1.483 según registro del proyecto) | SP | §5.1 |
| 30-10-2026 | NCG N° 373: recaudación de cotizaciones para FG, vigente el 01-04-2027 | SP | — |
| **30-11-2026** | **$t_0$ del modelo**: foto de población, carteras, derivados y stock | supuesto | — |
| ≤ 01-03-2027 | Plazo para informar la asignación estratégica inicial de cada etapa | RI, transitoria 1 | §5.3 |
| 31-03-2027 | Último cierre de los MF | Ley 21.735 | conversión |
| **01-04-2027** | **Vigencia de los FG, del RI y de las carteras de referencia** (primer día del mes 25 desde la publicación) | Ley 21.735, art. 21° transitorio; RI | §3 |
| 01-04-2027 – 30-09-2027 | Cobertura transitoria del benchmark, fase 1: RVE 4% cubierta; RFE EM/HY 100% cubierta en todas las etapas | Res. 1.244, Anexo 2 | §4.7 |
| 01-10-2027 – 31-03-2028 | Fase 2: RVE 2%; RFE EM/HY 0% en la etapa 1 y 100% en el resto | Res. 1.244, Anexo 2 | §4.7 |
| 01-04-2027 – 31-03-2028 | Deuda en moneda extranjera sin cobertura: máximo 100% en E1–E4 y 50% en E5–E10 (luego 100/50/20) | RI, transitoria 5 | §4.7 |
| 01-08-2027 | Cotización del empleador 4,25% (0,25% CCI) | art. 4° transitorio | §8 |
| **01-04-2028** | Cobertura permanente del benchmark (Res. 1.244, Anexo 1). Comienza la ventana de medición del desempeño con bandas y TE transitorios | Res. 1.244; RI, transitoria 3 | §5.4 |
| 31-03-2029 | Fin de los 24 meses para cambiar una vez la asignación estratégica con autorización y para plazos excepcionales de regularización | RI, transitorias 2 y 6 | §5.3 |
| **01-04-2029** | **Primera evaluación de retribución/aporte**, con los 12 meses anteriores; se agrega un mes por evaluación hasta 36 | Ley 21.735, art. 50 bis y art. 21° transitorio | §5.4 |
| 31-03-2031 | Fin de las bandas de 33 pb/mes y del TE máximo de 1,3%/mes | RI, transitoria 3 | §5.4 |
| 01-04-2031 | La ventana completa 36 meses; la banda converge a la estructural a medida que salen los meses transitorios | RI, Anexo 3 | §5.4 |
| 01-04-2034 | Primera evaluación con banda y TE máximo 100% estructurales | derivado del Anexo 3 | §5.4 |
| cada 5 años | Creación de un FG (afiliados de 36–40 años al 31-dic del año anterior) y consolidación del más antiguo | RI, II | §3.2 |
| 01-08-2033 | Cotización del empleador 8,5% (4,5% CCI + 1,5% CRP + 2,5% seguro social) | art. 4° transitorio | §8 |
| desde ago-2045 [verificar: algunas fuentes dicen ago-2046] | La CRP baja 0,15 pp/año y la CCI sube lo mismo, hasta 6% CCI y 0% CRP | art. 4° transitorio | §8 |

**[pendiente NCG]** La fecha de la primera reestructuración quinquenal. **[supuesto]** El modelo actual la ubica el
01-04-2032.

---

## 3. Arquitectura de los Fondos Generacionales

### 3.1 Categorías de activos (RI, III)

| Código RI | Categoría | Grupo | Categoría en el modelo actual |
|---|---|---|---|
| 1 | Renta variable nacional | crecimiento | RVN |
| 2 | Renta fija nacional de gobierno | protección | RFG |
| 3 | Renta fija nacional corporativa con grado de inversión | protección | RFC |
| 4 | Renta variable extranjera, mercados desarrollados | crecimiento | RVEDEV |
| 5 (+5.1) | Renta variable extranjera, emergentes ex Latam (+ Latam ex Chile) | crecimiento | RVEEME |
| 6 | Renta fija extranjera desarrollada con grado de inversión | protección | RFEIG |
| 7 (+7.1) | Renta fija extranjera emergente, moneda dura (+ moneda local) | crecimiento | RFEEME |
| 8 | Renta fija de alto rendimiento | crecimiento | RFEHY |
| 9 | Activos alternativos: capital privado | crecimiento | AA (9+10) |
| 10 | Activos alternativos: otros | crecimiento (algunos pueden ser protección, XII.1.A) | AA (9+10) |
| 11 | Intermediación financiera en moneda nacional | protección | IIF |

En el modelo ideal cada código y subcódigo (5.1 y 7.1) es una categoría propia, porque sus bandas, sus índices y su
cobertura cambiaria difieren.

### 3.2 Estructura y trayectoria (RI, II)

| Etapa | Edad a la fecha de estructuración | Trimestres $q$ |
|---|---|---|
| 1, fondo inicial | [0–35] | 0 |
| 2 | ]35–40] | 1–20 |
| 3 | ]40–45] | 21–40 |
| 4 | ]45–50] | 41–60 |
| 5 | ]50–55] | 61–80 |
| 6 | ]55–60] | 81–100 |
| 7 | ]60–65] | 101–120 |
| 8 | ]65–70] | 121–140 |
| 9 | ]70–75] | 141–160 |
| 10, consolidación | >75 | 161 |

- **Número constante de 10 fondos.** Cada cinco años:
  - **creación:** se divide el fondo inicial y nace un FG con los afiliados que al 31 de diciembre del año anterior
    tienen 36 a 40 años; el fondo nace en la etapa 2, con $q=1$;
  - **consolidación:** el FG intermedio más antiguo se fusiona con el de consolidación.
- **Sin movilidad.** El afiliado permanece en su FG hasta pensionarse; solo elige AFP. El ahorro voluntario puede ir
  a otro FG.
- **Avance del fondo.** Cada FG intermedio avanza un trimestre $q$ cada tres meses desde su creación y cambia de
  etapa cada 20 trimestres.
- **Fondos matrices (opcional).** Vehículos comunes de inversión de una AFP que abastecen a varios FG. Requieren
  aprobación del directorio y escritura pública.

**Asignación inicial [pendiente NCG].** El RI asigna por edad "a la fecha de estructuración", pero no fija la fecha
de referencia de la edad en la estructuración inicial.

- Si se usa la regla de la creación quinquenal (edad al 31-12-2026), las ventanas de nacimiento son $[1986+5k,\,1990+5k]$.
- El modelo actual usa $[1987+5k,\,1991+5k]$, que equivale a medir la edad al 31-12-2027.
- La propuesta preliminar de la SP de febrero de 2026 (Oficio N° 3.375: 15 fondos trienales, edad al 31-12-2027) fue
  reemplazada por el RI definitivo.

Con ventana $b_0$ (año de nacimiento inicial del quinquenio), el trimestre del FG en el mes $m$ desde la conversión es
$$q_{b_0}(m)=\operatorname{clip}\!\big(1+\lfloor m/3\rfloor-4\,(b_0-b^\star),\;0,\;161\big),$$
con $b^\star$ el $b_0$ del FG que parte en la etapa 2.

---

## 4. Bandas, límites y cobertura

### 4.1 Rangos de asignación estratégica (RI, Anexo 1), % del valor del FG

| Etapa | 1 RVN | 2 RFG | 3 RFC | 4 RVE DM | 5+5.1 RVE EM | 5.1 Latam | 6 RFE IG | 7+7.1 RFE EM | 7.1 EM LC | 8 HY | 9 PE | 10 Otros alt. | 11 IIF |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 13,5–18,3 | 1,4–3,4 | 1,3–3,3 | 24,4–40,6 | 17,4–29,1 | 0–8,7 | 1,5–3,5 | 6,8–9,1 | 0–2,7 | 3,4–5,4 | 0–10,0 | 0–4,3 | 0–0 |
| 2 | 13,5–18,3 | 1,4–3,4 | 1,3–3,3 | 24,4–40,6 | 17,4–29,1 | 0–8,7 | 1,5–3,5 | 7,0–9,5 | 0–2,8 | 3,2–5,2 | 0–10,0 | 0–4,3 | 0–0 |
| 3 | 11,9–16,2 | 6,0–8,1 | 4,9–6,9 | 21,0–34,9 | 15,0–25,1 | 0–7,5 | 3,3–5,3 | 6,3–8,6 | 0–2,6 | 2,7–4,7 | 0–9,0 | 0–4,3 | 0–0 |
| 4 | 10,9–14,8 | 10,0–13,6 | 7,8–10,6 | 18,3–30,5 | 13,3–22,2 | 0–6,7 | 4,4–6,4 | 6,2–8,3 | 0–2,5 | 2,4–4,4 | 0–6,8 | 0–4,3 | 0–0 |
| 5 | 9,4–12,8 | 15,7–21,2 | 12,1–16,3 | 14,8–24,6 | 11,0–18,4 | 0–5,5 | 5,2–7,2 | 5,9–7,9 | 0–2,4 | 2,1–4,1 | 0–4,1 | 0–3,9 | 0–0 |
| 6 | 7,7–10,4 | 22,6–30,6 | 17,5–23,6 | 10,9–18,1 | 8,3–13,9 | 0–4,2 | 5,3–7,3 | 5,4–7,4 | 0–2,2 | 1,9–3,9 | 0–3,0 | 0–3,0 | 0–0 |
| 7 | 5,1–7,1 | 31,7–42,8 | 24,2–32,8 | 6,5–10,8 | 5,0–8,3 | 0–2,5 | 4,7–6,7 | 3,9–5,9 | 0–1,8 | 1,2–3,2 | 0–2,0 | 0–3,0 | 0–3,0 |
| 8 | 5,5–7,5 | 32,4–43,8 | 24,2–32,8 | 6,1–10,2 | 4,8–8,0 | 0–2,4 | 3,9–5,9 | 4,6–6,6 | 0–2,0 | 1,2–3,2 | 0–2,0 | 0–3,0 | 0–3,0 |
| 9 | 6,3–8,5 | 31,0–41,9 | 23,2–31,4 | 6,8–11,4 | 5,4–9,0 | 0–2,7 | 3,7–5,7 | 5,3–7,3 | 0–2,2 | 1,4–3,4 | 0–2,0 | 0–3,0 | 0–3,0 |
| 10 | 6,4–8,7 | 31,2–42,2 | 23,0–31,1 | 6,8–11,4 | 5,3–8,9 | 0–2,7 | 3,7–5,7 | 5,4–7,4 | 0–2,2 | 1,4–3,4 | 0–2,0 | 0–3,0 | 0–3,0 |

**Interpolación trimestral [pendiente instrucción SP].** Las AFP informan valores trimestrales interpolados "según
las instrucciones de la Superintendencia". El ancla (inicio o centro de etapa) cambia la trayectoria intraetapa.

- **[supuesto] modelo actual:** interpolación lineal entre los inicios de etapa ($q=0,1,21,\dots,141,161$).
- **Ideal:** dejar el ancla como parámetro y reportar la sensibilidad.

### 4.2 Límites por etapa (RI, Anexo 2), % del valor del FG

Valores en el primer y el último trimestre de cada etapa. Dentro de la etapa el RI los fija trimestre a trimestre,
casi lineales.

| Etapa | $q$ | 1.A crecimiento | 1.E alternativos | 1.F capital privado | 1.G no art. 45 |
|---|---|---|---|---|---|
| 1 | 0 | 95,0 | 25,0 | 20,0 | 19,0 |
| 2 | 1 → 20 | 95,0 → 83,8 | 25,0 → 22,2 | 20,0 | 19,0 → 16,8 |
| 3 | 21 → 40 | 83,3 → 74,3 | 22,0 → 20,1 | 20,0 → 15,3 | 16,7 → 14,9 |
| 4 | 41 → 60 | 73,9 → 61,9 | 20,0 → 15,3 | 15,0 → 10,3 | 14,8 → 12,4 |
| 5 | 61 → 80 | 61,3 → 47,3 | 15,0 → 10,3 | 10,0 → 5,3 | 12,3 → 9,5 |
| 6 | 81 → 100 | 46,6 → 29,7 | 10,0 | 5,0 → 3,1 | 9,3 → 5,9 |
| 7 | 101 → 120 | 28,8 | 10,0 | 3,0 | 5,8 |
| 8 | 121 → 140 | 28,8 → 31,7 | 10,0 → 5,3 | 3,0 | 5,8 → 6,3 |
| 9 | 141 → 160 | 31,8 | 5,0 | 3,0 | 6,4 |
| 10 | 161 | 31,8 | 5,0 | 3,0 | 6,4 |

1.G es el 20% de 1.A.

- **1.A:** se mide sobre el valor del FG descontando los instrumentos de protección del XII.1.A: estatales, deuda
  nacional y extranjera con grado de inversión, mutuos y créditos sindicados con grado de inversión, entre otros.
- **1.E y 1.F:** incluyen el 60% de los compromisos de aporte vigentes.
- **Etapas 7 y 8.** El tope de crecimiento sube de 28,8% a 31,8% entre las etapas 7 y 9: la trayectoria no es
  monótona en la vejez.

### 4.3 Corredor de duración (RI, III) y duraciones de referencia (Res. 1.244, 6°)

La duración promedio implícita en la combinación de índices de RFG y RFC de la asignación estratégica debe estar en:

| Etapa | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|
| Rango (años) | 14,4–18,4 | 11–13 | 8,7–9,7 | 7,1–8,1 | 4,3–5,3 |

Duraciones de referencia de los índices por tramo (promedio LVA/RiskAmerica, al 30-08-2026):

| Tramo de duración | 2–5 | 5–7 | 7–9 | 9–12 | >12 |
|---|---|---|---|---|---|
| Gobierno UF | 3,0 | 6,4 | 7,6 | 10,4 | 16,0 |
| Corporativo UF | 3,3 | 5,9 | 7,8 | 10,3 | 13,9 |

**Consecuencia para la etapa 6.**

- **El techo de 18,4 años es inalcanzable.** La duración máxima posible es 16,0, con todo en gobierno >12, y RFC
  tiene un mínimo de 17,5% del fondo.
- **El piso de 14,4 casi obliga a ir al tramo largo.** Con RFG y RFC en sus puntos medios (26,6% y 20,55%), todo en
  >12 da 15,08 años y todo en 9–12 da 10,36. Para llegar a 14,4 hace falta
  $$s_{>12}\ \ge\ \frac{14{,}4-10{,}36}{15{,}08-10{,}36}\approx 0{,}86,$$
  es decir, ~86% de la RFL de referencia de E6 en el tramo >12.
- **La demanda de duración larga no es una elección de la AFP sino del RI.** Es el canal principal de la Parte I.

La AFP informa la combinación de tramos (y, desde la resolución de octubre de 2026, la proporción $\varphi$ de
gobierno en pesos) que cumple el corredor. Las duraciones de referencia son una foto: las del índice se mueven con la
curva y con la emisión.

### 4.4 Límites generales (RI, XII.1)

| Letra | Límite | Valor |
|---|---|---|
| A | Activos de crecimiento | Anexo 2 (1.A) por $q$ |
| B | Instrumentos estatales (letra a) | 80% del total de FG de una AFP (BCCh) |
| C | Inversión en el extranjero, incluida la indirecta y vía derivados | 80% del total de FG de una AFP (BCCh) |
| D | Deuda en moneda extranjera sin cobertura | E1–E4 100%; E5 50%; E6–E10 20% (transitorio: E5–E10 50% hasta 31-03-2028) |
| E | Alternativos (letra n + fondos de inversión en n) | Anexo 2 (1.E), con 60% de compromisos |
| F | Capital privado | Anexo 2 (1.F), con 60% de compromisos; excluye infraestructura e inmobiliario vía fondos nacionales |
| G | Títulos que no cumplen los incisos 5° y 6° del art. 45 | 20% del máximo de crecimiento (1.G) |
| H | Lanzamiento de calls (delta × nocional) | 2% del FG |
| I | Instrumentos de la letra k | 1% del FG (k.2: 3%) |

### 4.5 Límites por emisor (RI, XII.2, los relevantes)

| Límite | Valor |
|---|---|
| Emisor nacional o extranjero, capital + deuda; no aplica a estatales, bancos, fondos ni soberanos AAA/AA | 3,5% del FG |
| Banco o institución financiera (acciones, depósitos, deuda y derivados netos de garantías) | 6,5% del FG |
| Grupo empresarial | 10% del FG |
| Gestores de un mismo grupo (vehículos y mandatos) | 20% del FG |
| Gestor de alternativos (+60% de compromisos + coinversión) | 3% del FG |
| Misma serie de bonos o efectos de comercio, todos los fondos de la AFP | 50% de la serie |
| Acciones de una sociedad, todos los fondos de la AFP | 7% de las acciones (20% de una nueva emisión) |
| Cuotas de un fondo de inversión o mutuo, todos los fondos de la AFP | 49% |

Si un emisor pesa más en la cartera de referencia que el límite, rige su peso en la referencia.

### 4.6 Límites de riesgo (RI, XIII)

**LED.** EME / valor del FG ≤ 3% en las etapas 1–5 y ≤ 2,5% en las etapas 6–10.

- La EME es la pérdida esperada de la cartera de derivados en estrés; su metodología la fija una NCG
  **[pendiente NCG]**.
- No cuentan las coberturas de moneda exigidas por XII.1.D ni las necesarias para la cobertura implícita del
  benchmark (la mayor de las dos).

**RCL.** Activos líquidos / (exposición neta en obligaciones neta de garantías + reserva de riesgo por derivados,
RRD) ≥ 100% en cada grupo de monedas con llamados de garantía. Grupos y método por NCG.

**Plazos de regularización (XIV).**

| Exceso | Plazo |
|---|---|
| 1.A y 1.G | 6 meses |
| Instrumentos extranjeros (letra j) | 1 mes |
| Instrumentos nacionales | 6 meses |
| LED y RCL | 6 meses (solo operaciones que reduzcan el exceso) |
| Moneda extranjera sin cobertura | 6 meses |
| Fusiones o cambios de parámetros | 1 año |

En los primeros 24 meses la SP puede autorizar plazos excepcionales.

### 4.7 Cobertura cambiaria de la cartera de referencia (Res. 1.244)

Proporción de cada índice en su versión cubierta a CLP:

| Período | Cód. 4, 5, 5.1 (RVE) | Cód. 6 (RFE IG) | Cód. 7, 7.1, 8: etapa 1 | Cód. 7, 7.1, 8: $q$ 1–46 | $q$ 47 | $q$ 48 | $q$ 49 | $q$ 50 | $q$ 51–160 y etapa 10 |
|---|---|---|---|---|---|---|---|---|---|
| abr–sep 2027 | 4% | 100% | 100% | 100% | 100% | 100% | 100% | 100% | 100% |
| oct 2027 – mar 2028 | 2% | 100% | 0% | 100% | 100% | 100% | 100% | 100% | 100% |
| desde abr 2028 | 0% | 100% | 0% | 0% | 20% | 40% | 60% | 80% | 100% |

- **Regla en el modelo.** Como el mes $t$ se evalúa a fin de mes, la regla de cada mes rige para el mes siguiente
  (se evalúa el día 1 del mes siguiente), y la conversión del 31-03-2027 ya usa la fase 1.
- **Cobertura física.** Es la mayor entre la que exige XII.1.D (deuda sin cobertura bajo su máximo) y la implícita en
  el benchmark.

---

## 5. Cartera de referencia y desempeño

### 5.1 Índices (Res. 1.244, 3°)

| Cód. | Índice | Variante |
|---|---|---|
| 1 | INFOCES (Bolsa de Santiago) | CLP |
| 2 | Promedio simple LVA / RiskAmerica, bonos de gobierno UF por tramo de duración (50% cada proveedor) | más índices de gobierno en CLP desde oct-2026 |
| 3 | Promedio simple LVA / RiskAmerica, bonos corporativos UF por tramo de duración | — |
| 4 | MSCI World / MSCI World IMI (Net Return) | descubierto; cubierto solo en transición |
| 5 | MSCI EM ex Latam † | ídem |
| 5.1 | MSCI EM Latam ex Chile † | ídem |
| 6 | Bloomberg Global Aggregate Developed Countries | 100% cubierto CLP |
| 7 | Bloomberg EM USD Aggregate | según §4.7 |
| 7.1 | Bloomberg EM Local Currency Liquid Govt / Broad | según §4.7 |
| 8 | Bloomberg Global High Yield | según §4.7 |
| 9, 10 | Índices SP: Dietz modificado sobre todos los vehículos alternativos del sistema | — |
| 11 | Índice SP de intermediación financiera (promedio RiskAmerica/LVA) | — |

† En desarrollo con el proveedor.

**Res. de 30-10-2026.** La SP agregó índices de gobierno en pesos a la categoría gobierno nacional, sumándolos a los
de UF definidos en septiembre. Según el registro del proyecto (Res. Ex. N° 1.483):

- la RFG de referencia es $(1-\varphi)\cdot$UF $+\ \varphi\cdot$CLP;
- la AFP elige $\varphi$ sujeto al corredor;
- el índice CLP va sin cobertura.

**[verificar texto de la resolución]**

### 5.2 Retorno de la cartera de referencia

Para el FG $\ell$ en el mes $t$, con $q=q_\ell(t)$:
$$r^{cr}_{\ell,t}=\sum_k b_{\ell,k}(q)\,\tilde r_{k,t},\qquad
\tilde r_{k,t}=h_k(q,t)\,r^{cub}_{k,t}+\big(1-h_k(q,t)\big)\,r^{desc}_{k,t},$$
$$r_{RFG,t}=(1-\varphi)\sum_j\omega^{UF}_j r^{UF}_{j,t}+\varphi\sum_j\omega^{CLP}_j r^{CLP}_{j,t},\qquad
r_{RFC,t}=\sum_j\omega^{C}_j r^{C}_{j,t},$$
con $h$ de la §4.7 y $\omega$ los pesos por tramo de duración informados por la AFP.

**[pendiente NCG]** Frecuencia de rebalanceo de la referencia. **[supuesto]** Pesos fijos rebalanceados mes a mes.

### 5.3 Asignación estratégica

- **Fecha inicial.** Se informa a más tardar el 01-03-2027 y rige desde el 01-04-2027.
- **Cambio extraordinario.** Puede modificarse una vez en los primeros 24 meses (hasta el 31-03-2029), con
  autorización de la SP.
- **Régimen permanente.** Después, solo cuando hayan pasado al menos dos años desde su definición, con tres meses de
  aviso a la SP, o cuando el RI cambie la trayectoria.
- **Restricciones.** Debe respetar el Anexo 1, el Anexo 2 y el corredor de duración.
- **Consecuencia.** $b_\ell(q)$ es una decisión lenta: casi un parámetro por AFP por bienio.

### 5.4 Medición del desempeño (RI, IV y Anexo 3)

**Retorno compuesto de 36 meses** (real para la diferencia y el TE; nominal para la condición de retorno positivo):
$$r^{36}_{i,m}=\Big(\prod_{t=m-36}^{m-1}(1+r_{i,t})\Big)^{1/36}-1,\qquad d_{\ell,m}=r^{36}_{\ell,m}-r^{36}_{cr,m},\qquad
TE_m=\sigma\big(r_{\ell,t}-r_{cr,t}\big)_{t\in[m-36,\,m-1]}.$$

**Banda y TE máximo aplicables:** promedio simple de las bandas mensuales y raíz del promedio de los TE máximos
mensuales de los meses de la ventana, según la etapa de cada mes:
$$\text{banda}_{\ell,m}=\tfrac1{36}\sum_{t=m-36}^{m-1}\text{banda}_{e(q_\ell(t))},\qquad
\overline{TE}_{\ell,m}=\Big(\tfrac1{36}\sum_{t=m-36}^{m-1}\overline{TE}^{\,2}_{e(q_\ell(t))}\Big)^{1/2}.$$

| Etapa | 1–2 | 3 | 4 | 5–6 | 7–10 | Transitoria (abr-2028 a mar-2031) |
|---|---|---|---|---|---|---|
| Banda (pb/mes; anual) | 24; 290 | 23; 270 | 21; 250 | 20; 240 | 23; 270 | 33; 400 |
| TE máximo (mensual; anual) | 0,87%; 3,00% | 0,87%; 3,00% | 0,87%; 3,00% | 0,87%; 3,00% | 0,87%; 3,00% | 1,3%; 4,50% |

**Retribución y aporte**, con $F=5\%$ y $VF$ el valor del FG a fin del mes anterior:
$$\text{Ret}_{\ell,m}=F\max(d_{\ell,m}-\text{banda}_{\ell,m},0)\,VF_{\ell,m-1}\quad\text{si } TE_m\le\overline{TE}_{\ell,m}\ \text{y}\ r^{36,nom}_{\ell,m}>0,$$
$$\text{Ap}_{\ell,m}=F\max(-d_{\ell,m}-\text{banda}_{\ell,m},0)\,VF_{\ell,m-1}.$$
Ambos tienen un tope de 15% de las comisiones promedio de todas las AFP para la misma cohorte (como % de los saldos)
× $VF$, determinado cada mes.

**Calendario de la medición.**

- **Primera evaluación: abril de 2029**, con la ventana abr-2028 a mar-2029 (12 meses). La ventana crece un mes por
  evaluación hasta completar 36 en la evaluación de abril de 2031 (abr-2028 a mar-2031).
- **Primer año sin medir.** El primer año de los FG (abr-2027 a mar-2028) no entra en ninguna evaluación: la
  convergencia inicial al benchmark no se castiga.
- **Salida lenta de la banda transitoria.** Por el promedio de 36 meses, la banda de 33 pb sale de la ventana
  gradualmente: la primera evaluación 100% estructural es la de abril de 2034.

**Forma del incentivo.**

- **Opción sobre la diferencia de 36 meses.** La retribución es una call, con strike en la banda y la condición de TE
  como barrera; el aporte es una put corta, sin condición de TE.
- **Asimetría.** Un TE alto anula el lado positivo, pero no el negativo.

**Rentabilidad de punto medio (RI, IV.v).** La SP publicará, solo con fines informativos, la rentabilidad de una
cartera en el punto medio del Anexo 1.

### 5.5 Comisiones globales máximas (RI, Anexo 4)

Comisiones a vehículos y mandatarios con cargo al FG: 0,61% anual en las etapas 1–2 al inicio, bajando por trimestre
hasta 0,19% desde $q=140$ y en la etapa 10.

---

## 6. Régimen de multifondos (puente y contrafactual)

| Límite (RI MF) | A | B | C | D | E |
|---|---|---|---|---|---|
| Estatales máx. | 40% | 40% | 50% | 70% | 80% |
| Extranjero máx. | 100% | 90% | 75% | 45% | 35% |
| RV máx. | 80% | 60% | 40% | 20% | 5% |
| RV mín. | 40% | 25% | 15% | 5% | 0% |
| Alternativos máx. | 13% | 11% | 9% | 6% | 5% |
| Restringidos máx. | 20% | 17% | 14% | 10% | — |
| LED | 3,0% | 3,0% | 2,5% | 2,0% | 2,0% |

Más:

- extranjero conjunto 80% de la suma de los fondos;
- deuda en moneda extranjera sin cobertura ≤ 50%;
- cambio de fondo voluntario;
- asignación por defecto por edad;
- rentabilidad mínima relativa al promedio del sistema (benchmark endógeno: incentivo a la manada).

Hasta el 31-03-2027 es el régimen observado; después, el contrafactual. Valores de la hoja `limites_mf` del modelo
**[verificar contra el RI MF vigente]**.

---

## 7. Flujos entre fondos y mercado: qué cambia

| Flujo | MF | FG |
|---|---|---|
| Cotizaciones | al fondo elegido o por defecto | al FG de la cohorte |
| Cambio de fondo | voluntario, procíclico | desaparece (salvo ahorro voluntario) |
| Envejecimiento | cambio por defecto por tramos de edad | avance de $q$ dentro del mismo FG (reportafoleo continuo) |
| Pensión RP | desde C/D/E | desde FG maduros; la etapa 9–10 sigue pagando |
| Prima RV | sale del fondo | sale del FG |
| Reestructuración | — | cada 5 años, división y fusión en especie |
| Retribución/aporte | rentabilidad mínima | §5.4 |

---

## 8. Cotizaciones (Ley 21.735, art. 4° transitorio)

Cotización del trabajador: 10% a la cuenta individual (CCI), sin cambio. Cotización adicional del empleador, por mes
de devengamiento:

| Desde (devengamiento) | CCI empleador | CRP (FAPP) | Seguro social (exp. de vida + SIS) | Total |
|---|---|---|---|---|
| ago-2025 | 0,1% | 0% | 0,9% | 1,0% |
| ago-2026 | 0,1% | 0,9% | 2,5% | 3,5% |
| ago-2027 | 0,25% | 1,5% | 2,5% | 4,25% |
| ago-2028 | 1,0% | 1,5% | 2,5% | 5,0% |
| ago-2029 … ago-2032 | +0,7 pp/año (1,7; 2,4; 3,1; 3,8) | 1,5% | 2,5% | +0,7 pp/año |
| ago-2033 | 4,5% | 1,5% | 2,5% | 8,5% |
| ago-2045 … ago-2054 | +0,15 pp/año hasta 6,0% | −0,15 pp/año hasta 0% | 2,5% | 8,5% |

- **La CRP no entra a los fondos AFP.** Se entera en el Fondo Autónomo de Protección Previsional (FAPP), con
  rentabilidad protegida; vuelve como flujo a la cuenta al pensionarse.
- **Calendario alternativo.** La ley prevé un calendario más lento desde 2029 (8,5% en 2035) si la evaluación de la
  Ley 21.713 lo gatilla **[escenario]**.
- **Seguro de lagunas.** Aporta a las cuentas desde mayo de 2025.

---

## 9. Metodología ideal

### 9.0 Arquitectura

```
          ┌──────────── ESG: tasas UF/CLP, inflación, USD/CLP, globales, acciones ────────────┐
          │                                                                                   │
 Demografía micro ──► cotizaciones, pensiones, primas RV ──► flujos por FG y AFP                │
          │                                                                                   │
 Oferta: Fisco (deuda), corporativos, bancos ──► emisión por tramo ──┐                          │
                                                                     ▼                          │
 Demanda: AFP (7 × 10 FG, fondos matrices), aseguradoras, bancos, FM, extranjeros               │
          │  sistema de demanda (Koijen–Yogo), elasticidades por GIV                            │
          ▼                                                                                     │
   Equilibrio mensual por tramo: tasas y spreads endógenos (premio por escasez) ────────────────┘
          │
 Capa AFP: asignación estratégica (bienal) → cartera física con costos, TE, incentivo, límites
          │
 Derivados: NDF/forwards con carry, forwards UF, swaps CLP/USD, CSA, EME (LED), RCL
          ▼
 Salidas: flujos por activo, tramo y mes; spot y NDF; participación; saturación; emisión necesaria;
          TE y retribución/aporte; pensiones por cohorte
```

El modelo actual cierra el lazo en una dirección: los precios son exógenos (ESG) y la emisión reacciona a la demanda.
**El ideal cierra el lazo**: la demanda de los FG mueve las tasas y las tasas mueven la emisión, la elección de
renta vitalicia, la demanda de las aseguradoras y el valor de los fondos.

### 9.1 Demografía y flujos individuales

**Microsimulación a nivel de afiliado** (12,8 millones; o agregación exacta por celdas). Estado: edad, sexo, AFP, FG,
situación (activo, cesante, pensionado RP/RV, fallecido), saldo CCI, saldo nocional CRP, APV, remuneración.

**Remuneración y densidad.**
- $\ln w_{i,t}=g(\text{edad},\text{sexo},\text{cohorte})+\eta_{i,t}+\epsilon_{i,t}$, con $\eta$ AR(1) persistente.
- Densidad de cotización como cadena de Markov empleo–desempleo–inactividad, con hazards dependientes del ciclo.
- Estimadas con la base de cotizaciones de la SP (HPA o EPS).

**Mortalidad.** Lee–Carter estocástico sobre las tablas CMF 2020 con mejoramiento:
$\ln\mu_{x,t}=a_x+b_x\kappa_t$, $\kappa_t$ paseo aleatorio con deriva. Shock agregado común a todas las cohortes,
que es el riesgo de longevidad del sistema.

**Pensión.** Edad legal 65/60, con hazard de pensión anticipada y tardía. Elección RP / RV / RV diferida como logit
multinomial en saldo, edad, tasa de venta de RV (que depende de la curva UF larga) y PGU.

- La prima RV sale del FG y entra a la aseguradora, que compra UF larga. Es un canal de oferta-demanda de duración
  fuera de las AFP.
- Herencias y pensiones de sobrevivencia.

**Reglas de la ley.** Calendario de cotizaciones (§8), CRP en el FAPP y su devolución, seguro de lagunas, traspasos
entre AFP (en FG el afiliado lleva su FG a la otra AFP).

### 9.2 Generador de escenarios económicos (ESG)

**Curvas.** Modelo afín de no arbitraje para las curvas real (UF) y nominal (CLP), estimado por Kalman/ACM:
$$X_{t+1}=\mu+\Phi X_t+\Sigma\varepsilon_{t+1},\qquad y^{UF}_t(\tau)=A^{UF}(\tau)+B^{UF}(\tau)'X_t,\qquad
y^{CLP}_t(\tau)=A(\tau)+B(\tau)'X_t,$$
con $X$ = (nivel, pendiente, curvatura reales; inflación esperada; prima de compensación inflacionaria).

- El breakeven $y^{CLP}-y^{UF}$ da la inflación implícita y el precio del forward UF.
- Corporativos: spreads por clasificación con dinámica propia (factor de crédito).

**Anclas de largo plazo.** Tasa neutral y meta de inflación de 3% del BCCh; en el corto plazo, condicionado al
escenario del IPoM.

**Moneda y activos externos.**
- USD/CLP con prima de riesgo de UIP y base de CIP.
- Factores globales: tasas UST/Bund, spreads IG/HY/EM, MSCI World/EM; renta variable nacional (INFOCES).

**Dependencia y colas.** Cópula t o DCC-GARCH sobre residuos, con cambio de régimen (calma/estrés) markoviano para
capturar 2008, 2020 y 2022.

**Horizonte.** Mensual hasta 2100, con convergencia de los parámetros a un estado estacionario, para no extrapolar
la muestra 2004–2026 por 74 años.

### 9.3 Universo de bonos e índices

**Nivel instrumento.** Cada nemotécnico con su tabla de desarrollo exacta (`pcje_cupon`, `pcje_vencimiento`),
moneda (UF/CLP), emisor y clasificación. Precio con la curva del ESG más un spread idiosincrático.

**Índices replicados con sus reglas** (LVA y RiskAmerica):
- elegibilidad, tramos **por duración** (2–5, 5–7, 7–9, 9–12, >12) y migración entre tramos al acortarse la
  duración;
- rebalanceo mensual y ponderación por valor de mercado.

Así se obtienen el retorno exacto de la referencia, la duración por tramo y la oferta de cada tramo, que es la
restricción relevante.

**Escalera de mercado.** Stock vivo por instrumento; vencimientos y cupones del mercado (base de la necesidad de
financiamiento); tenencia por tipo de inversionista (DCV).

### 9.4 Oferta: emisión por tramo

**Fisco.**
- Dinámica de la deuda: $D_{t+1}=D_t(1+i_t)-PB_t+\Delta\text{Activos}_t$.
- Necesidad bruta: $GN_t=\text{Amort}_t+\text{Int}_t-PB_t-\Delta\text{FEES/FRP}_t$.
- Balance primario según la trayectoria del IFP y la meta de deuda/PIB.
- Composición: local/externa, BTU/BTP y plazos de referencia (5, 10, 20, 30) según la estrategia de deuda.
- Calendario de licitaciones mensual.
- Función de reacción: el Fisco desplaza plazo y moneda hacia donde la tasa de corte es menor.

**Corporativos y bancos.**
- Emisión = refinanciamiento + financiamiento neto (inversión, apalancamiento objetivo), con elasticidad al spread.
- Bonos bancarios y letras según el crecimiento del crédito y los requisitos de financiamiento estable (NSFR).

**Capacidad de absorción.** No es un parámetro: es el resultado del equilibrio. Se emite hasta que la tasa marginal
de colocación iguala el costo alternativo del emisor. La regla actual
$E=\min(N,K)$ con $K=(\text{Dem}^{AFP}-H^{AFP})/\theta^{p10}$ es su forma reducida.

### 9.5 Demanda y formación de precios

**Sistema de demanda por características** (Koijen–Yogo) para cada tipo de inversionista $j$ (AFP, aseguradoras,
bancos, fondos mutuos, extranjeros, otros) y tramo o bono $k$:
$$\ln\frac{q_{jk,t}}{q_{j0,t}}=\alpha_{jt}+\beta_j'x_{k,t}+\gamma_j\,y_{k,t}+\varepsilon_{jk,t}.$$

**Elasticidades por GIV** (Gabaix–Koijen). Los shocks idiosincráticos de demanda son el instrumento:
- flujos por cambio de fondo de los MF;
- los retiros de 2020–2021;
- reasignaciones por defecto.

El multiplicador agregado es $M_k=\big(\sum_j S_{jk}\zeta_{jk}\big)^{-1}$, con $S$ participaciones y $\zeta$
elasticidades.

**Equilibrio mensual por tramo:** oferta $S_k(y)$ = demanda $\sum_j D_{jk}(y)$, con $D_{AFP}$ casi inelástica en FG
(sigue al benchmark). Impacto en precio:
$$\Delta y_k\approx M_k\,\frac{\Delta D^{AFP}_k}{\text{Stock}_k}.$$

Esto entrega:
- el premio por escasez del tramo largo;
- el efecto de la conversión del 01-04-2027;
- la sensibilidad de la curva a la Parte I.

**Retroalimentación.** Tasas → precios de los bonos → patrimonio y valor de las RV → elecciones de pensión →
emisión fiscal y corporativa.

### 9.6 Decisión de la AFP

**Nivel estratégico (bienal).** Cada AFP $a$ elige $b_{a,\ell}(q)$, los pesos por tramo $\omega$ y $\varphi$:
$$\max_{b}\ \mathbb E\big[U(\text{comisiones}+\text{Ret}-\text{Ap})\big]\quad\text{s.a.}\quad
b\in\text{Anexo 1}(q),\ \textstyle\sum_{k\in\mathcal C}b_k\le 1.A(q),\ b_{AA}\le1.E,\ b_{PE}\le1.F,\
D(b,\omega,\varphi)\in\text{corredor}.$$

- En la práctica se calibra con las asignaciones informadas al 01-03-2027 (dato).
- En su ausencia: punto medio proyectado, o heterogeneidad entre AFP alrededor de él.

**Nivel táctico (mensual).** Cartera física con costos, límites y stock:
$$\min_{w}\ \tfrac{\gamma}{2}(w-b)'\Omega(w-b)+c'|w-\tilde w|-\alpha'(w-b)\quad\text{s.a.}\quad
\text{XII.1 A–I},\ \text{XII.2},\ \text{LED},\ \text{RCL},\ x_{k}\le \text{stock libre}_k,$$
con $\Omega$ la covarianza de los retornos activos y $\tilde w$ la cartera después de flujos y retornos.

- La dinámica óptima con costos cuadráticos es la de Gârleanu–Pedersen: moverse una fracción hacia la cartera
  objetivo.
- El incentivo de la §5.4 entra como un valor de continuación $V(d^{36},TE^{36},q)$, resuelto por programación
  dinámica o por política paramétrica optimizada por simulación.

**Calendario de rebalanceo.**
- Ideal: mensual, con disparo cuando el desvío supera el umbral.
- Obligatorio: en los trimestres en que cambian las bandas ($q$), en la conversión y en cada reestructuración.
- El modelo actual reportafolea solo en diciembre.

**Fondos matrices y cruce interno.** Dentro de una AFP los flujos de rebalanceo entre FG se cruzan: solo el neto por
AFP llega al mercado,
$$\Delta x^{mercado}_{a,k,t}=\sum_\ell \Delta x_{a,\ell,k,t}.$$
Las reestructuraciones quinquenales son en especie. El ideal modela 7 AFP; el actual, una AFP agregada.

### 9.7 Derivados, cobertura y liquidez

**Divisas.**
- Nocional cubierto = $\max(h^{bench}\cdot$exposición$,\ $exposición$-$máximo sin cobertura XII.1.D$)$.
- Forward con puntos de CIP y base: $F_{t,\tau}=S_t\frac{1+i^{CLP}_{t,\tau}}{1+i^{USD}_{t,\tau}}(1+\text{base})$.
- Renovación por plazos de 1–3 meses; P&L con carry.

**UF/CLP.** Se cubre el descalce entre la composición UF/CLP de la cartera y la de la referencia ($\varphi$), no toda
la RFL. Forward UF al breakeven: $F^{UF}_{t,\tau}=UF_t\,(1+\pi^{e}_{t,\tau})$.

**Tasas.**
- Swaps CLP (Cámara) para cerrar el DV01 del corredor cuando el stock no ofrece duración.
- Swaps USD para la RFE.
- Enganche del DV01 por nodo.

**Garantías.** CSA con umbrales y llamados diarios; ECC cuando corresponda. Las salidas de caja por margen se financian
según la regla de venta y entran a la RCL.

**EME y RCL** según la NCG de la SP. Mientras no exista: VaR histórico al 99% de un mes por factor, o escenarios
regulatorios, como supuesto explícito.

**Estrés.** Escenarios de 2008, 2020 y 2022; shock de tasas locales con depreciación. Se miden los llamados de
margen, las ventas forzadas y su impacto en precio (§9.5).

### 9.8 Conversión y reestructuraciones

**Conversión al cierre del 31-03-2027.**
- **Mapeo de saldos.** Por AFP, los saldos de cada afiliado en A–E pasan al FG de su fecha de nacimiento.
- **Traspaso en especie.** Cada FG recibe el agregado de las tajadas de A–E de sus afiliados.
- **Ajuste al benchmark.** Luego se lleva la cartera a su asignación estratégica. Lo que se transa en el mercado es
  $$\Delta x^{mercado}_{a,k}=\sum_\ell\big(A_{a,\ell}\,b_{a,\ell,k}-\text{especie}_{a,\ell,k}\big),$$
  neto dentro de cada AFP.
- **Ritmo.** El ideal modela el ritmo de implementación (días o semanas), el posicionamiento anticipado de los MF
  entre dic-2026 y mar-2027, el impacto en precio y las excepciones de la SP (transitorias 4 y 6).

**Reestructuración quinquenal.** División del fondo inicial y fusión del intermedio más antiguo con la consolidación,
en especie. Los flujos de mercado surgen solo del cambio de bandas.

### 9.9 Contrafactual MF

- **Mismos insumos.** Misma demografía, mercados y emisión.
- **Límites.** Los del Cuadro A.
- **Conducta.** Seguimiento del promedio del sistema (rentabilidad mínima) y asignación por defecto por edad.
- **Cambio de fondo.** Hazard por afiliado dependiente de retornos pasados, asesoría y noticias, estimado con la
  base de cambios de fondo 2014–2023 de la SP. La cópula actual es su forma reducida.

### 9.10 Resultados y descomposiciones

**Flujos.** Compras netas por categoría, tramo de duración, FG, AFP y mes, separadas en:
- flujo demográfico (cotizaciones, RV, PP);
- reportafoleo, deriva de bandas, cambio de fondo, garantías, conversión y reestructuración.

**Mercado de bonos.**
- Participación AFP por tramo; saturación; RFL que no cabe.
- Emisión necesaria (calce) y emisión de equilibrio; premio por escasez.

**Derivados.**
- NDF y spot por fase de cobertura; forwards UF; DV01 de swaps; EME/LED; RCL; garantías.

**Desempeño.** TE, $d$, probabilidad y monto de retribución/aporte por FG y AFP.

**Afiliados.** Saldos y tasas de reemplazo por cohorte; equivalente cierto. Costo de las restricciones de stock y del
incentivo.

**Descomposición causal factorial (2⁴).** Se apagan, uno a uno y en combinación:
- mayor cotización;
- eliminación del cambio de fondo;
- seguimiento de benchmark;
- gestión activa dentro de TE/LED.

Atribución de Shapley.

**Identidad contable del valor de la RFL:**
$\Delta V=F^{cot}+F^{RV}+F^{PP}-\text{Cup}-\text{Venc}+\text{CV}+\text{Rent}$.

### 9.11 Validación e incertidumbre

- **Backtest de los MF 2008–2026.** Flujos por fondo, cambio de fondo, tenencias y duración. El modelo debe
  reproducir la participación AFP por tramo y los episodios (retiros 2020–21, alza de tasas 2022).
- **Precios fuera de muestra.** El impacto en precio estimado debe reproducir la reacción de la curva a flujos
  grandes conocidos.
- **Incertidumbre de parámetros.** Bayesiana: draws del posterior en cada trayectoria. Sensibilidad global (Sobol)
  sobre las anclas: interpolación de bandas, $\varphi$, elasticidades, balance primario y elección de RV.
- **Riesgo de modelo.** Al menos dos ESG alternativos y dos especificaciones de demanda.

### 9.12 Cómputo y reproducibilidad

- **Paralelismo.** Bloques con semilla propia (`SeedSequence.spawn`) y números aleatorios comunes entre escenarios y
  regímenes.
- **Varianza.** Reducción con variables de control (cartera de referencia) y antitéticas.
- **Corrida.** Datos y parámetros en dos Excel; notebooks generados por script; resultados versionados.

---

## 10. Cómo lo haremos

Esquema del proyecto: (1) modelo de juguete → (2) consulta de datos reales → (3) modelo definitivo → (4) notebook con
datos que simulan los reales → (5) paper.

| Fase | Contenido | Entregable |
|---|---|---|
| 1. Juguete | Un FG por etapa, ESG gaussiano, demanda con elasticidad única, oferta por regla; verificar signos y órdenes de magnitud | notebook juguete + README |
| 2. Datos | Ver la lista de abajo; se confirman columnas exactas con el usuario | tabla de datos acordada |
| 3. Definitivo | Bloques de la §9 por etapas: (a) normativa completa y 13 categorías; (b) índices por duración y φ; (c) 7 AFP y cruce interno; (d) derivados con carry, EME/RCL; (e) demanda/GIV y equilibrio de precios; (f) oferta fiscal y corporativa; (g) incentivo dinámico | repo + tests |
| 4. Notebook | Datos simulados con el esquema real; columnas exactas; estilo `assign(lambda df_: ...)` | 01/02/03 + README |
| 5. Paper | Parte I (oferta), Parte II (MF vs FG), apéndices normativos | PDF |

**Datos (propuesta; columnas a confirmar):**

| Dato | Contenido |
|---|---|
| `asignacion_estrategica` | AFP, FG/etapa, $q$, categoría, peso, tramo de duración, $\varphi$ (informadas al 01-03-2027) |
| `indices_tramo` | fecha, proveedor (LVA/RA), tipo (gob UF, gob CLP, corp UF), tramo, nivel, duración, constituyentes |
| `tenencias_inversionista` | fecha, nemotécnico, tipo de inversionista (DCV), nominal |
| `licitaciones` | fecha, nemotécnico, monto ofrecido, adjudicado, tasa de corte, adjudicado AFP |
| `deuda_fiscal` | trayectoria de balance primario, amortizaciones, estrategia BTU/BTP (IFP) |
| `csa` | contraparte, moneda, umbral, MTA, frecuencia |
| `cotizantes` | panel de cotizaciones por afiliado (densidad y salario) |
| `elecciones_pension` | modalidad elegida, saldo, edad, tasa de venta RV |
| Ya disponibles | `activos`, `stock` (con `stock_afp`), `desarrollo`, `curvas`, `indices`, `swap`, `ndf`, `flujos`, `fx`, `poblacion`, `cambio_fondo`, `mortalidad`, `wpp` |

---

## 11. Brechas entre el modelo actual y el ideal

| Tema | Modelo actual | Ideal | Prioridad |
|---|---|---|---|
| **CRP ago-2026 a jul-2027** | `cotizacion` tiene CRP 0% | 0,9% (art. 4° transitorio). Afecta el saldo CRP y su devolución | **corregir** |
| **Inicio del tramo de 2045** | 01-09-2045 | ago-2045 según la tabla de la NCG de recaudación (tramo i: ago-2033 a jul-2045); otras fuentes dicen ago-2046 | **verificar en la ley** |
| **Tramos de los índices** | por plazo al vencimiento (0–5, 5–8, 8–12, 12–20, 20+) | por duración (2–5, 5–7, 7–9, 9–12, >12), con migración y duraciones de referencia | alta |
| Categorías | 10 (AA, 5+5.1 y 7+7.1 agregados) | 13, con bandas, índices y cobertura propios | media |
| Límites 1.F, 1.G, por emisor, H, I | no | sí | media |
| RCL | no | sí | alta (garantías) |
| EME (LED) | shock paralelo de 40 pb por curva | metodología NCG | pendiente NCG |
| Edad de referencia en la asignación inicial | ventanas 1987+5k (edad al 31-12-2027) | según NCG; alternativa 1986+5k | pendiente NCG |
| Interpolación de bandas | lineal entre inicios de etapa | según instrucción SP; sensibilidad al ancla | pendiente SP |
| Asignación estratégica | punto medio proyectado, igual para todas las AFP | informada por AFP (dato), bienal | alta |
| φ gobierno CLP | no | sí, con corredor | alta |
| AFP | una agregada | 7, con cruce interno y fondos matrices | media |
| Rebalanceo | anual (diciembre) + conversión | mensual con umbral + trimestres de cambio de banda + reestructuraciones | alta |
| Forwards UF | toda la RFL en UF, sin carry | solo el descalce vs φ, al breakeven | **alta** (sesgo de −130 pb/año) |
| NDF | sin carry | CIP + base | alta |
| Precios | exógenos | equilibrio por tramo (demanda + GIV) | alta (pregunta 4) |
| Emisión | $\min(N,K)$, $K$ por θ p10 | equilibrio con oferta fiscal y corporativa | alta |
| Desempeño | TE ex post | TE, $d$, retribución/aporte con calendario y tope | media |
| Elección de pensión | proporción fija RV/RP | logit en tasas y saldos; aseguradoras como demandantes | media |
| Mortalidad | CMF 2020 con mejoramiento y shock | Lee–Carter estocástico | baja |
| Contrafactual MF | Cuadro A + cópula de cambio de fondo | hazard por afiliado + manada | baja |

---

## 12. Decisiones a consultar antes de construir

1. Corregir el calendario de cotizaciones: CRP 0,9% en ago-2026 a jul-2027 (seguro), y verificar en la ley si el
   tramo final parte en ago-2045 o ago-2046. ¿Se corrige ya en el modelo actual?
2. Edad de referencia de la asignación inicial: ¿31-12-2026 (ventanas 1986+5k) o 31-12-2027 (1987+5k), mientras no
   salga la NCG?
3. Interpolación trimestral de las bandas: ¿ancla en el inicio de etapa (actual) o en su centro?
4. Asignación estratégica: ¿punto medio proyectado, heterogénea por AFP, o la informada si se obtiene?
5. φ (gobierno CLP): ¿fijo, elegido para cumplir el corredor, o un escenario?
6. Tramos de los índices: ¿pasamos a tramos por duración (Res. 1.244)?
7. Forwards UF y NDF: ¿con carry y solo por el descalce vs la referencia?
8. Precios endógenos: ¿se incorpora el bloque de demanda/GIV (vínculo con el proyecto GIV) o se mantienen
   exógenos?
9. Oferta: ¿regla de forma reducida (actual) o modelo fiscal con balance primario del IFP?
10. Granularidad: ¿7 AFP o una agregada? ¿Rebalanceo mensual?
11. EME: ¿supuesto de 40 pb, VaR histórico, o esperar la NCG?
12. Primera reestructuración quinquenal: ¿01-04-2032 (actual)?

---

## 13. Fuentes

- Ley N° 21.735 (D.O. 26-03-2025): arts. 4° y 21° transitorios; art. 50 bis del D.L. 3.500.
- SP, Régimen de Inversión de los Fondos de Pensiones, Res. Ex. N° 1.195 (01-09-2026): II–IV, XII–XIV, Anexos 1–5,
  disposiciones transitorias (archivo del proyecto `articles-17129_recurso_1`).
- SP, Res. Ex. N° 1.244 (10-09-2026): índices de mercado, cobertura cambiaria (Anexos 1 y 2) y duraciones de
  referencia (archivo del proyecto `articles-17148_recurso_1`).
- SP, resolución de 30-10-2026: índices de gobierno en pesos (Res. Ex. N° 1.483 según el registro del proyecto;
  verificar).
- SP, NCG N° 373 (30-10-2026): recaudación de cotizaciones para FG, vigente el 01-04-2027.
- SP, Oficio N° 3.375 (13-02-2026): propuesta preliminar de estructura (reemplazada).
- SP / Ministerio de Hacienda: calendario de la cotización del empleador (art. 4° transitorio).
- SP, base de cambios de fondo 2014–2023 (manual del proyecto `manual_cambioFONDO`).
- Gabaix y Koijen (2024), *Granular Instrumental Variables*; Koijen y Yogo (2019), *A Demand System Approach to
  Asset Pricing*; Gârleanu y Pedersen (2013), *Dynamic Trading with Predictable Returns and Transaction Costs*;
  Adrian, Crump y Moench (2013), *Pricing the Term Structure with Linear Regressions*; Lee y Carter (1992).
