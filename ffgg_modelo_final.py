# -*- coding: utf-8 -*-
"""
ffgg_modelo_final.py
====================
Modelo final FFGG: simulacion mensual, flujos exogenos, cambios de fondos,
benchmark endogeno quant, optimizacion trimestral y full attribution.

Reglas cerradas por Ignacio:
- Cotizaciones: +700 US$MM/mes sistema.
- Pago pensiones PP: -200 US$MM/mes sistema.
- Renta vitalicia RV: -250 US$MM/mes sistema.
- PP y RV son montos sistema: NO se multiplican por numero de afiliados.
- El stock solo prorratea flujos.
- RV se prorratea con stock RV. Si no existe stock_rv, proxy = jubilados 60-70.
- Cambios de fondos desde copula son mensuales y neto cero.
- Simulacion mensual.
- Optimizacion/rebalanceo solo en meses 3, 6, 9, 12.
- EME tasa usa SOLO DV01 swap: EME = 40 * max(DV01_swap, 0).
- DV01 cash se reporta como diagnostico, pero NO consume LED/EME.

Entradas esperadas en base_dir:
- posiciones_activos_cierre_anio(1).csv  o activos_actual(1).xlsx
- posiciones_derivados_cierre_anio(1).csv o derivados_actual(1).xlsx
- parquet(1).xlsx  [en realidad puede ser parquet con extension xlsx]
- cambios_fondos(2).xlsx
- precio.xlsx

Autor: ChatGPT para Ignacio.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple
import math
import shutil
import zipfile

import numpy as np
import pandas as pd

try:
    from scipy.optimize import minimize
except Exception as exc:  # pragma: no cover
    minimize = None


FONDOS_DEFAULT = ["A", "B", "C", "D", "E"]
CATS_DEFAULT = ["AA", "RFC", "RFG", "RFHY", "RFIG", "RVE", "RVN"]

CAT_META_DEFAULT: Dict[str, Dict[str, float]] = {
    "RFG":  {"dur": 12.0, "w_liq": 0.80, "fx": 0.0, "es_rf": 1.0},
    "RFC":  {"dur": 12.0, "w_liq": 0.50, "fx": 0.0, "es_rf": 1.0},
    "RFIG": {"dur":  6.0, "w_liq": 0.80, "fx": 1.0, "es_rf": 1.0},
    "RFHY": {"dur":  4.0, "w_liq": 0.40, "fx": 1.0, "es_rf": 1.0},
    "RVE":  {"dur":  0.0, "w_liq": 0.60, "fx": 1.0, "es_rf": 0.0},
    "RVN":  {"dur":  0.0, "w_liq": 0.40, "fx": 0.0, "es_rf": 0.0},
    "AA":   {"dur":  0.0, "w_liq": 0.40, "fx": 0.5, "es_rf": 0.0},
}

PRICE_MAP_DEFAULT = {
    "AA": "AA_PROXY",
    "RFC": "RFC_12",
    "RFG": "RFG_12",
    "RFHY": "RFHY",
    "RFIG": "RFIG",
    "RVE": "RVE_PROXY",
    "RVN": "RVN",
}

OBJECTIVES = [
    "te_puro",
    "te_duracion",
    "te_fx_slippage",
    "retorno_m3",
]


@dataclass
class SimConfig:
    base_dir: str = "."
    output_dir: str = "outputs_ffgg"
    start_year: int = 2026
    n_months: int = 120
    seed: int = 20260708
    shock_bp: float = 40.0
    cotizacion_mensual_total: float = 700.0
    pp_mensual_total: float = 200.0
    rv_mensual_total: float = 250.0
    rebalance_months: Tuple[int, ...] = (3, 6, 9, 12)
    te_cap: float = 0.035 / math.sqrt(12.0)
    te_target_m3_ratio: float = 0.5
    lambda_te: float = 1.0
    lambda_dur: float = 5.0e-2
    lambda_fx: float = 5.0e-2
    lambda_slippage: float = 2.0e-3
    lambda_m3: float = 1.0e-1
    alpha_return: float = 2.0e-1
    slip_capacity_frac: float = 0.15
    min_weight: float = 0.0
    max_weight: float = 1.0
    bootstrap_returns: bool = True
    bootstrap_cambios: bool = True
    save_monthly: bool = True
    save_portfolios: bool = True
    eps: float = 1.0e-12


def norm_bucket(x) -> str:
    return str(x).strip().replace(" ", "")


def safe_num(s, fill: float = 0.0):
    return pd.to_numeric(s, errors="coerce").fillna(fill)


def read_any_table(path: Path) -> pd.DataFrame:
    """Lee CSV/XLSX/Parquet, incluyendo parquet con extension .xlsx."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(path)
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in (".xlsx", ".xls"):
        try:
            return pd.read_excel(path)
        except Exception:
            return pd.read_parquet(path)
    if suffix in (".parquet", ".pq"):
        return pd.read_parquet(path)
    raise ValueError(f"Formato no soportado: {path}")


def make_dirs(output_dir: Path, clean: bool = False) -> None:
    if clean and output_dir.exists():
        shutil.rmtree(output_dir)
    (output_dir / "tables").mkdir(parents=True, exist_ok=True)
    (output_dir / "figures").mkdir(parents=True, exist_ok=True)
    (output_dir / "paths").mkdir(parents=True, exist_ok=True)


def find_first_existing(base_dir: Path, names: Iterable[str]) -> Optional[Path]:
    for name in names:
        p = base_dir / name
        if p.exists():
            return p
    return None


def load_initial_assets(base_dir: Path,
                        fondos: List[str] = FONDOS_DEFAULT,
                        cats: List[str] = CATS_DEFAULT) -> np.ndarray:
    """Devuelve matriz A[fondo, categoria] en US$MM."""
    p = find_first_existing(base_dir, [
        "posiciones_activos_cierre_anio(1).csv",
        "posiciones_activos_cierre_anio.csv",
        "activos_actual(1).xlsx",
        "activos_actual.xlsx",
    ])
    if p is None:
        raise FileNotFoundError("No encuentro posiciones actuales de activos.")
    df = read_any_table(p)
    df.columns = [str(c).strip() for c in df.columns]
    if "fondo" not in df.columns:
        if "bucket" in df.columns:
            df["fondo"] = df["bucket"].astype(str).str.extract(r"([ABCDE])", expand=False).fillna("C")
        else:
            df["fondo"] = "C"
    if "categoria" not in df.columns:
        raise ValueError(f"{p.name} debe tener columna categoria")
    aum_col = next((c for c in ["aum", "aum_bucket", "valor", "monto", "posicion"] if c in df.columns), None)
    if aum_col is None:
        raise ValueError(f"{p.name} debe tener columna de monto: aum/aum_bucket/valor/monto/posicion")
    df["fondo"] = df["fondo"].astype(str).str.strip()
    df["categoria"] = df["categoria"].astype(str).str.strip()
    df["aum"] = safe_num(df[aum_col])
    g = df[df["categoria"].isin(cats)].groupby(["fondo", "categoria"])["aum"].sum()
    A = np.zeros((len(fondos), len(cats)), dtype=float)
    for i, f in enumerate(fondos):
        for j, c in enumerate(cats):
            A[i, j] = float(g.get((f, c), 0.0))
    return A


def load_initial_derivatives(base_dir: Path) -> pd.DataFrame:
    p = find_first_existing(base_dir, [
        "posiciones_derivados_cierre_anio(1).csv",
        "posiciones_derivados_cierre_anio.csv",
        "derivados_actual(1).xlsx",
        "derivados_actual.xlsx",
    ])
    if p is None:
        return pd.DataFrame({"categoria": ["Swap", "NDF"], "aum": [0.0, 0.0], "duracion": [1.0, 0.0], "dv01": [0.0, 0.0]})
    df = read_any_table(p)
    df.columns = [str(c).strip() for c in df.columns]
    if "categoria" not in df.columns:
        df["categoria"] = "Derivado"
    aum_col = next((c for c in ["aum", "aum_bucket", "valor", "monto", "posicion", "nocional"] if c in df.columns), None)
    if aum_col is None:
        df["aum"] = 0.0
    else:
        df["aum"] = safe_num(df[aum_col])
    if "duracion" not in df.columns:
        df["duracion"] = 1.0
    df["duracion"] = safe_num(df["duracion"], 1.0)
    df["categoria"] = df["categoria"].astype(str)
    g = df.groupby("categoria", as_index=False).agg(aum=("aum", "sum"), duracion=("duracion", "mean"))
    g["dv01"] = np.where(g["categoria"].str.contains("Swap", case=False, na=False), g["aum"] * g["duracion"] * 1e-4, 0.0)
    return g


def prepare_returns(base_dir: Path,
                    cats: List[str] = CATS_DEFAULT,
                    price_map: Dict[str, str] = PRICE_MAP_DEFAULT) -> pd.DataFrame:
    p = find_first_existing(base_dir, ["precio.xlsx", "precio.csv", "precios.xlsx", "precios.csv"])
    if p is None:
        raise FileNotFoundError("No encuentro precio.xlsx/precio.csv")
    df = read_any_table(p)
    if "fecha" not in df.columns:
        raise ValueError("precio debe tener columna fecha")
    df["fecha"] = pd.to_datetime(df["fecha"])
    df = df.sort_values("fecha").set_index("fecha")
    df = df.drop(columns=[c for c in df.columns if "Unnamed" in str(c)], errors="ignore")
    for c in df.columns:
        df[c] = safe_num(df[c], np.nan)
    df = df.replace(0.0, np.nan).ffill()

    if "RVE_PROXY" not in df.columns:
        cols = [c for c in ["RVED", "RVEE", "RVE"] if c in df.columns]
        if cols:
            rr = df[cols].pct_change(fill_method=None).mean(axis=1).fillna(0.0)
            df["RVE_PROXY"] = 100.0 * (1.0 + rr).cumprod()
        else:
            df["RVE_PROXY"] = 100.0
    if "AA_PROXY" not in df.columns:
        cols = [c for c in ["RVE_PROXY", "RFHY", "RFIG"] if c in df.columns]
        if cols:
            rr = df[cols].pct_change(fill_method=None).mean(axis=1).fillna(0.0)
            df["AA_PROXY"] = 100.0 * (1.0 + rr).cumprod()
        else:
            df["AA_PROXY"] = 100.0

    pm = df.resample("ME").last().ffill().replace(0.0, np.nan).ffill()
    R = pd.DataFrame(index=pm.index)
    for cat in cats:
        col = price_map.get(cat, cat)
        if col in pm.columns:
            R[cat] = pm[col].pct_change(fill_method=None)
        else:
            R[cat] = 0.0
    R = R.replace([np.inf, -np.inf], np.nan).dropna(how="all").fillna(0.0)
    for c in cats:
        lo, hi = R[c].quantile([0.005, 0.995])
        R[c] = R[c].clip(lo, hi)
    return R


def cov_shrinkage_simple(R: pd.DataFrame, ridge: float = 1.0e-8) -> np.ndarray:
    """Shrinkage simple hacia identidad escalada para estabilidad numerica."""
    X = R.to_numpy(float)
    if X.shape[0] < 3:
        return np.eye(X.shape[1]) * 1e-4
    S = np.cov(X, rowvar=False)
    m = np.trace(S) / S.shape[0]
    rho = min(0.40, max(0.05, 5.0 / max(len(R), 1)))
    Sigma = (1.0 - rho) * S + rho * m * np.eye(S.shape[0]) + ridge * np.eye(S.shape[0])
    return Sigma


def load_population(base_dir: Path) -> pd.DataFrame:
    p = find_first_existing(base_dir, ["parquet(1).xlsx", "parquet.xlsx", "muestra.parquet", "muestra.xlsx"])
    if p is None:
        raise FileNotFoundError("No encuentro parquet(1).xlsx/parquet.xlsx")
    df = read_any_table(p)
    df.columns = [str(c).strip() for c in df.columns]
    for col in ["fondo", "tipo", "bucket"]:
        if col not in df.columns:
            df[col] = "NA"
    if "stock" not in df.columns:
        df["stock"] = 1.0
    if "ingreso_imp" not in df.columns:
        df["ingreso_imp"] = 0.0
    df["bucket"] = df["bucket"].map(norm_bucket)
    df["fondo"] = df["fondo"].astype(str).str.strip()
    df["tipo"] = df["tipo"].astype(str).str.strip()
    df["stock"] = safe_num(df["stock"])
    df["ingreso_imp"] = safe_num(df["ingreso_imp"])
    return df


def normalize_weights(s: pd.Series, index: List[str], fallback: Optional[pd.Series] = None) -> pd.Series:
    s = s.reindex(index).fillna(0.0).astype(float)
    total = float(s.sum())
    if total > 0:
        return s / total
    if fallback is not None and float(fallback.sum()) > 0:
        f = fallback.reindex(index).fillna(0.0).astype(float)
        return f / float(f.sum())
    return pd.Series(np.ones(len(index)) / len(index), index=index)


def build_flow_weights(pop: pd.DataFrame, fondos: List[str] = FONDOS_DEFAULT) -> pd.DataFrame:
    """Pesos para prorratear cotizacion, PP y RV.

    Cotizacion: activos por ingreso_imp * stock.
    PP: jubilados por stock.
    RV: si existe stock_rv, usarlo. Si no, jubilados 60-70.
    """
    active = pop[pop["tipo"].eq("Activo")].copy()
    active["raw_cot"] = active["stock"] * active["ingreso_imp"]
    cot_raw = active.groupby("fondo")["raw_cot"].sum()

    jubilados = pop[pop["tipo"].eq("Jubilado")].copy()
    pp_raw = jubilados.groupby("fondo")["stock"].sum()

    if "stock_rv" in pop.columns:
        pop["stock_rv"] = safe_num(pop["stock_rv"])
        rv_raw = pop.groupby("fondo")["stock_rv"].sum()
    else:
        rv_base = jubilados[jubilados["bucket"].isin(["(60,65]", "(65,70]"])].copy()
        rv_raw = rv_base.groupby("fondo")["stock"].sum()

    fallback = pop.groupby("fondo")["stock"].sum()
    out = pd.DataFrame({
        "fondo": fondos,
        "cot_w": normalize_weights(cot_raw, fondos, fallback).values,
        "pp_w": normalize_weights(pp_raw, fondos, fallback).values,
        "rv_w": normalize_weights(rv_raw, fondos, pp_raw if float(pp_raw.sum()) > 0 else fallback).values,
    })
    return out


def load_cambios_fondos(base_dir: Path, fondos: List[str] = FONDOS_DEFAULT) -> Tuple[np.ndarray, np.ndarray]:
    p = find_first_existing(base_dir, ["cambios_fondos(2).xlsx", "cambios_fondos.xlsx", "cambios_fondos.csv"])
    if p is None:
        return np.array([pd.Timestamp("2000-01-31")]), np.zeros((1, len(fondos)))
    df = read_any_table(p)
    df.columns = [str(c).strip() for c in df.columns]
    if "fecha" not in df.columns:
        df["fecha"] = pd.Timestamp("2000-01-31")
    if "fondo" not in df.columns:
        raise ValueError("cambios_fondos debe tener columna fondo")
    val_col = next((c for c in ["pcje", "pct", "porcentaje", "flujo_pct", "cambio"] if c in df.columns), None)
    if val_col is None:
        raise ValueError("cambios_fondos debe tener pcje/pct/porcentaje/flujo_pct/cambio")
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["fondo"] = df["fondo"].astype(str).str.strip()
    df["pcje"] = safe_num(df[val_col])
    df = df[df["fondo"].isin(fondos)].copy()
    # Forzar neto cero por fecha: cambios entre fondos, no flujo sistema.
    df["pcje"] = df["pcje"] - df.groupby("fecha")["pcje"].transform("mean")
    dates = np.array(sorted(df["fecha"].unique()))
    M = np.zeros((len(dates), len(fondos)), dtype=float)
    for k, d in enumerate(dates):
        s = df[df["fecha"].eq(d)].set_index("fondo")["pcje"].reindex(fondos).fillna(0.0)
        s = s - s.mean()
        M[k, :] = s.values
    return dates, M


def row_weights(A: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    denom = A.sum(axis=1, keepdims=True)
    return np.divide(A, denom, out=np.ones_like(A) / A.shape[1], where=denom > eps)


def col_weights(A: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    denom = A.sum(axis=0, keepdims=True)
    return np.divide(A, denom, out=np.ones_like(A) / A.shape[0], where=denom > eps)


def apply_amounts_by_fund(A: np.ndarray, amounts_fund: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Aplica montos por fondo a categorias usando composicion actual del fondo."""
    W = row_weights(A)
    F = amounts_fund[:, None] * W
    # No dejar posiciones negativas por una salida puntual.
    F = np.maximum(F, -A)
    return A + F, F


def apply_fund_switches(A: np.ndarray, pcje: np.ndarray, vf_scale: Optional[float] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Aplica cambios de fondos de copula. Neto sistema cero."""
    vf = float(A.sum()) if vf_scale is None else float(vf_scale)
    amt = np.asarray(pcje, float) * vf
    amt = amt - amt.mean()
    fund_aum = A.sum(axis=1)
    amt = np.maximum(amt, -fund_aum)
    outflow = -float(amt[amt < 0.0].sum())
    pos = amt > 0.0
    if pos.any() and float(amt[pos].sum()) > 1e-12:
        amt[pos] = amt[pos] / float(amt[pos].sum()) * outflow
    else:
        amt[:] = 0.0
    return apply_amounts_by_fund(A, amt)


def cat_vectors(cats: List[str] = CATS_DEFAULT,
                meta: Dict[str, Dict[str, float]] = CAT_META_DEFAULT) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    dur = np.array([meta[c]["dur"] for c in cats], dtype=float)
    liq = np.array([meta[c]["w_liq"] for c in cats], dtype=float)
    fx = np.array([meta[c]["fx"] for c in cats], dtype=float)
    rf = np.array([meta[c]["es_rf"] for c in cats], dtype=float)
    return dur, liq, fx, rf


def portfolio_metrics(A: np.ndarray,
                      derivatives: pd.DataFrame,
                      config: SimConfig,
                      cats: List[str] = CATS_DEFAULT) -> Dict[str, float]:
    cat = A.sum(axis=0)
    vf = float(cat.sum())
    dur, liq, fx, _ = cat_vectors(cats)
    dv01_cash = float((cat * dur * 1e-4).sum())
    if derivatives is None or derivatives.empty:
        dv01_swap = 0.0
        ndf = 0.0
    else:
        dv01_swap = float(derivatives.loc[derivatives["categoria"].str.contains("Swap", case=False, na=False), "dv01"].sum())
        ndf = float(derivatives.loc[derivatives["categoria"].str.upper().eq("NDF"), "aum"].sum()) if "aum" in derivatives.columns else 0.0
    eme = float(config.shock_bp * max(dv01_swap, 0.0))
    alad = float((cat * liq).sum())
    fx_gross = float((cat * fx).sum())
    return {
        "VF": vf,
        "DV01_cash": dv01_cash,
        "DV01_swap": dv01_swap,
        "EME": eme,
        "LED": eme / vf if vf > config.eps else np.nan,
        "ALAD": alad,
        "RCL": alad / eme if eme > config.eps else np.inf,
        "FX_gross": fx_gross,
        "NDF": ndf,
        "FX_net": fx_gross + ndf,
    }


def hedge_minimum(cat_aum: np.ndarray,
                  bucket_age: float = 60.0,
                  cats: List[str] = CATS_DEFAULT) -> float:
    """Monto minimo de hedge FX como valor positivo. NDF objetivo = -hedge_min."""
    s = pd.Series(cat_aum, index=cats)
    if bucket_age > 55.0:
        return 0.80 * float(s.get("RFIG", 0.0) + s.get("RFHY", 0.0))
    return 0.50 * float(s.get("RFIG", 0.0))


def benchmark_regulatory_box(age: float,
                             cats: List[str] = CATS_DEFAULT) -> Tuple[np.ndarray, np.ndarray]:
    """Caja proxy de rangos regulatorios por edad. Si tienes rangos exactos, reemplazar aca."""
    if age <= 35:
        base = {"RFG": (0.03, 0.08), "RFC": (0.03, 0.08), "RFIG": (0.05, 0.20), "RFHY": (0.05, 0.18), "RVE": (0.25, 0.55), "RVN": (0.08, 0.22), "AA": (0.03, 0.15)}
    elif age <= 55:
        base = {"RFG": (0.10, 0.25), "RFC": (0.08, 0.22), "RFIG": (0.08, 0.25), "RFHY": (0.03, 0.14), "RVE": (0.15, 0.40), "RVN": (0.05, 0.18), "AA": (0.02, 0.12)}
    else:
        base = {"RFG": (0.28, 0.45), "RFC": (0.20, 0.35), "RFIG": (0.08, 0.25), "RFHY": (0.00, 0.10), "RVE": (0.04, 0.15), "RVN": (0.03, 0.10), "AA": (0.00, 0.08)}
    lo = np.array([base[c][0] for c in cats], dtype=float)
    hi = np.array([base[c][1] for c in cats], dtype=float)
    # Ajuste defensivo para factibilidad.
    if lo.sum() > 1.0:
        lo = lo / lo.sum() * 0.98
    if hi.sum() < 1.0:
        hi = hi / hi.sum() * 1.02
        hi = np.minimum(hi, 1.0)
    return lo, hi


def generate_benchmark_endogeno(mu: np.ndarray,
                                Sigma: np.ndarray,
                                age: float = 60.0,
                                cats: List[str] = CATS_DEFAULT) -> Dict[str, np.ndarray | float | bool | str]:
    """Genera benchmark endogeno b* dentro de rangos regulatorios.

    Modelo:
        max_{x,b} mu'(x-b)
        s.a. b en caja, sum(b)=1, x>=0, sum(x)=1, TE(x,b)<=tau.

    Para el simulador usamos b*. x* queda como cartera activa diagnostica.
    """
    if minimize is None:
        # Fallback: punto medio de la caja.
        lo, hi = benchmark_regulatory_box(age, cats)
        b = (lo + hi) / 2.0
        b = b / b.sum()
        return {"b_star": b, "x_star": b.copy(), "te": 0.0, "success": False, "message": "scipy no disponible"}

    n = len(cats)
    lo, hi = benchmark_regulatory_box(age, cats)
    tau = 0.035 / math.sqrt(12.0)
    mu = np.asarray(mu, float)
    Sigma = np.asarray(Sigma, float)
    z0 = np.r_[np.ones(n) / n, (lo + hi) / 2.0]
    z0[n:] = z0[n:] / z0[n:].sum()

    def unpack(z):
        return z[:n], z[n:]

    def te2(x, b):
        d = x - b
        return float(d @ Sigma @ d)

    def obj(z):
        x, b = unpack(z)
        # Maximizar alpha activo; pequenas regularizaciones para interior.
        return -float(mu @ (x - b)) + 1e-5 * float((x @ x) + (b @ b))

    cons = [
        {"type": "eq", "fun": lambda z: z[:n].sum() - 1.0},
        {"type": "eq", "fun": lambda z: z[n:].sum() - 1.0},
        {"type": "ineq", "fun": lambda z: tau * tau - te2(z[:n], z[n:])},
    ]
    bounds = [(0.0, 1.0)] * n + [(float(lo[i]), float(hi[i])) for i in range(n)]
    res = minimize(obj, z0, method="SLSQP", bounds=bounds, constraints=cons, options={"maxiter": 500, "ftol": 1e-12})
    x, b = unpack(res.x if res.success else z0)
    b = np.maximum(b, 0.0)
    b = b / b.sum()
    x = np.maximum(x, 0.0)
    x = x / x.sum()
    return {"b_star": b, "x_star": x, "te": math.sqrt(max(te2(x, b), 0.0)), "success": bool(res.success), "message": str(res.message)}


def objective_value(w: np.ndarray,
                    w0: np.ndarray,
                    b: np.ndarray,
                    Sigma: np.ndarray,
                    mu: np.ndarray,
                    config: SimConfig,
                    objective_name: str,
                    cats: List[str] = CATS_DEFAULT) -> float:
    d = w - b
    te2 = float(d @ Sigma @ d)
    dur, _, fx, _ = cat_vectors(cats)
    dur_gap = float((w - b) @ dur)
    fx_gap = float((w - b) @ fx)
    trade = w - w0
    cap = max(config.slip_capacity_frac, 1e-6)
    slippage = float(np.sum(np.abs(trade) * np.exp(np.minimum(np.abs(trade) / cap, 50.0))))
    te = math.sqrt(max(te2, 0.0))
    te_star = config.te_target_m3_ratio * config.te_cap

    if objective_name == "te_puro":
        return config.lambda_te * te2 + config.lambda_slippage * 0.2 * slippage
    if objective_name == "te_duracion":
        return config.lambda_te * te2 + config.lambda_dur * dur_gap * dur_gap + config.lambda_slippage * 0.5 * slippage
    if objective_name == "te_fx_slippage":
        return config.lambda_te * te2 + config.lambda_dur * dur_gap * dur_gap + config.lambda_fx * fx_gap * fx_gap + config.lambda_slippage * slippage
    if objective_name == "retorno_m3":
        return (config.lambda_te * te2
                + config.lambda_m3 * (te - te_star) ** 2
                + config.lambda_dur * 0.5 * dur_gap * dur_gap
                + config.lambda_fx * 0.5 * fx_gap * fx_gap
                + config.lambda_slippage * slippage
                - config.alpha_return * float(mu @ (w - b)))
    raise ValueError(f"Objetivo desconocido: {objective_name}")


def optimize_weights(w0: np.ndarray,
                     b: np.ndarray,
                     Sigma: np.ndarray,
                     mu: np.ndarray,
                     config: SimConfig,
                     objective_name: str) -> Dict[str, object]:
    """Optimizacion trimestral de pesos por categoria."""
    n = len(w0)
    w0 = np.asarray(w0, float)
    b = np.asarray(b, float)
    if minimize is None:
        return {"w_opt": b.copy(), "success": False, "message": "scipy no disponible", "fun": np.nan}

    bounds = [(config.min_weight, config.max_weight)] * n
    cons = [
        {"type": "eq", "fun": lambda w: w.sum() - 1.0},
        {"type": "ineq", "fun": lambda w: config.te_cap ** 2 - float((w - b) @ Sigma @ (w - b))},
    ]
    res = minimize(
        lambda w: objective_value(w, w0, b, Sigma, mu, config, objective_name),
        x0=np.clip(w0, config.min_weight, config.max_weight) / np.clip(w0, config.min_weight, config.max_weight).sum(),
        method="SLSQP",
        bounds=bounds,
        constraints=cons,
        options={"maxiter": 400, "ftol": 1e-12},
    )
    w = res.x if res.success else b.copy()
    w = np.maximum(w, 0.0)
    w = w / w.sum()
    return {"w_opt": w, "success": bool(res.success), "message": str(res.message), "fun": float(res.fun) if res.success else np.nan}


def rebalance_to_category_weights(A: np.ndarray, target_w: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    """Rebalance autofinanciado hacia target_w por categoria.

    La matriz de trades conserva el VF sistema. Dentro de cada categoria, los trades
    se asignan por peso actual de cada fondo en esa categoria.
    """
    vf = float(A.sum())
    current_cat = A.sum(axis=0)
    target_cat = target_w * vf
    delta_cat = target_cat - current_cat
    Wc = col_weights(A)
    F_reb = Wc * delta_cat[None, :]
    return A + F_reb, F_reb


def simulate_path(path_id: int,
                  A0: np.ndarray,
                  derivatives0: pd.DataFrame,
                  R: pd.DataFrame,
                  Sigma: np.ndarray,
                  benchmark_w: np.ndarray,
                  flow_weights: pd.DataFrame,
                  cambios_dates: np.ndarray,
                  cambios_M: np.ndarray,
                  config: SimConfig,
                  objective_name: str,
                  rng: np.random.Generator,
                  cats: List[str] = CATS_DEFAULT,
                  fondos: List[str] = FONDOS_DEFAULT) -> Dict[str, pd.DataFrame]:
    """Simula un path completo."""
    A = A0.copy().astype(float)
    derivatives = derivatives0.copy()
    mu = R.mean().reindex(cats).fillna(0.0).to_numpy(float)
    ret_idx = rng.integers(0, len(R), size=config.n_months) if config.bootstrap_returns else np.arange(config.n_months) % len(R)
    ch_idx = rng.integers(0, len(cambios_dates), size=config.n_months) if config.bootstrap_cambios else np.arange(config.n_months) % len(cambios_dates)

    cot_amt = config.cotizacion_mensual_total * flow_weights.set_index("fondo").reindex(fondos)["cot_w"].fillna(0.0).to_numpy(float)
    pp_amt = -config.pp_mensual_total * flow_weights.set_index("fondo").reindex(fondos)["pp_w"].fillna(0.0).to_numpy(float)
    rv_amt = -config.rv_mensual_total * flow_weights.set_index("fondo").reindex(fondos)["rv_w"].fillna(0.0).to_numpy(float)

    monthly_rows = []
    metric_rows = []
    opt_rows = []
    start = pd.Timestamp(config.start_year, 1, 31)

    for t in range(config.n_months):
        date = start + pd.offsets.MonthEnd(t)
        month = int(date.month)
        A_prev = A.copy()
        cat_prev = A.sum(axis=0)
        vf_prev = float(A_prev.sum())

        # 1) Rentabilidad mensual.
        r = R.iloc[int(ret_idx[t])].reindex(cats).fillna(0.0).to_numpy(float)
        pnl = A * r[None, :]
        A = A + pnl
        pnl_cat = pnl.sum(axis=0)

        # 2) Flujos exogenos: cot, PP, RV.
        A, F_cot = apply_amounts_by_fund(A, cot_amt)
        A, F_pp = apply_amounts_by_fund(A, pp_amt)
        A, F_rv = apply_amounts_by_fund(A, rv_amt)

        # 3) Cambios de fondos desde copula mensual.
        A, F_chg = apply_fund_switches(A, cambios_M[int(ch_idx[t])])

        # 4) Optimizacion/rebalanceo trimestral.
        F_reb = np.zeros_like(A)
        rebalance_flag = month in config.rebalance_months
        opt_success = np.nan
        opt_fun = np.nan
        opt_message = ""
        if rebalance_flag:
            vf_pre = float(A.sum())
            w0 = A.sum(axis=0) / max(vf_pre, config.eps)
            opt = optimize_weights(w0, benchmark_w, Sigma, mu, config, objective_name)
            w_opt = np.asarray(opt["w_opt"], float)
            A, F_reb = rebalance_to_category_weights(A, w_opt)
            opt_success = bool(opt["success"])
            opt_fun = float(opt["fun"]) if opt["fun"] == opt["fun"] else np.nan
            opt_message = str(opt["message"])
            opt_rows.append({
                "path": path_id,
                "fecha": date,
                "objective": objective_name,
                "success": opt_success,
                "fun": opt_fun,
                "message": opt_message,
                "trade_abs": float(np.abs(F_reb).sum()),
            })

        cat_close = A.sum(axis=0)
        vf_close = float(A.sum())
        for j, cat in enumerate(cats):
            row = {
                "path": path_id,
                "objective": objective_name,
                "fecha": date,
                "anio": int(date.year),
                "mes": month,
                "categoria": cat,
                "aum_prev": float(cat_prev[j]),
                "pnl_retornos": float(pnl_cat[j]),
                "flujo_cotizacion": float(F_cot[:, j].sum()),
                "flujo_pago_pension": float(F_pp[:, j].sum()),
                "flujo_renta_vitalicia": float(F_rv[:, j].sum()),
                "flujo_cambio_fondos": float(F_chg[:, j].sum()),
                "flujo_rebalanceo": float(F_reb[:, j].sum()),
                "aum_close": float(cat_close[j]),
                "rebalanceo_mes": bool(rebalance_flag),
                "ret_sample_idx": int(ret_idx[t]),
                "cambio_sample_fecha": pd.Timestamp(cambios_dates[int(ch_idx[t])]),
            }
            row["flujo_total_ex_retorno"] = row["flujo_cotizacion"] + row["flujo_pago_pension"] + row["flujo_renta_vitalicia"] + row["flujo_cambio_fondos"] + row["flujo_rebalanceo"]
            row["delta_aum"] = row["aum_close"] - row["aum_prev"]
            row["check"] = row["delta_aum"] - (row["pnl_retornos"] + row["flujo_total_ex_retorno"])
            monthly_rows.append(row)

        mt = portfolio_metrics(A, derivatives, config, cats)
        mt.update({
            "path": path_id,
            "objective": objective_name,
            "fecha": date,
            "anio": int(date.year),
            "mes": month,
            "vf_prev": vf_prev,
            "vf_close": vf_close,
            "pnl_total": float(pnl_cat.sum()),
            "cotizacion_total": float(F_cot.sum()),
            "pension_total": float(F_pp.sum()),
            "rv_total": float(F_rv.sum()),
            "cambio_fondos_total": float(F_chg.sum()),
            "rebalanceo_total": float(F_reb.sum()),
            "rebalanceo_mes": bool(rebalance_flag),
            "check_vf": vf_close - vf_prev - float(pnl_cat.sum() + F_cot.sum() + F_pp.sum() + F_rv.sum() + F_chg.sum() + F_reb.sum()),
        })
        metric_rows.append(mt)

    return {
        "monthly": pd.DataFrame(monthly_rows),
        "metrics": pd.DataFrame(metric_rows),
        "optimizations": pd.DataFrame(opt_rows),
    }


def summarize_path_outputs(monthly: pd.DataFrame, metrics: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    comp_cols = [
        "pnl_retornos", "flujo_cotizacion", "flujo_pago_pension", "flujo_renta_vitalicia",
        "flujo_cambio_fondos", "flujo_rebalanceo",
    ]
    full = monthly.groupby(["objective", "path", "categoria"], as_index=False)[comp_cols].sum()
    init = monthly.sort_values("fecha").groupby(["objective", "path", "categoria"]).head(1)[["objective", "path", "categoria", "aum_prev"]]
    final = monthly.sort_values("fecha").groupby(["objective", "path", "categoria"]).tail(1)[["objective", "path", "categoria", "aum_close"]]
    full = full.merge(init, on=["objective", "path", "categoria"]).merge(final, on=["objective", "path", "categoria"])
    full["flujo_total"] = full[comp_cols].sum(axis=1)
    full["delta_aum"] = full["aum_close"] - full["aum_prev"]
    full["check"] = full["delta_aum"] - full["flujo_total"]

    vf = metrics.groupby(["objective", "path"], as_index=False).agg(
        pnl_total=("pnl_total", "sum"),
        cotizacion_total=("cotizacion_total", "sum"),
        pension_total=("pension_total", "sum"),
        rv_total=("rv_total", "sum"),
        cambio_fondos_total=("cambio_fondos_total", "sum"),
        rebalanceo_total=("rebalanceo_total", "sum"),
        check_vf_sum=("check_vf", "sum"),
        vf_inicial=("vf_prev", "first"),
        vf_final=("VF", "last"),
    )
    vf["delta_vf"] = vf["vf_final"] - vf["vf_inicial"]
    vf["componentes"] = vf[["pnl_total", "cotizacion_total", "pension_total", "rv_total", "cambio_fondos_total", "rebalanceo_total"]].sum(axis=1)
    vf["check"] = vf["delta_vf"] - vf["componentes"]

    annual_portfolios = monthly.sort_values("fecha").groupby(["objective", "path", "anio", "categoria"]).tail(1)
    annual_metrics = metrics.sort_values("fecha").groupby(["objective", "path", "anio"]).tail(1)
    return {"full_attribution": full, "vf_attribution": vf, "annual_portfolios": annual_portfolios, "annual_metrics": annual_metrics}


def load_all_inputs(config: SimConfig) -> Dict[str, object]:
    base = Path(config.base_dir)
    A0 = load_initial_assets(base)
    derivatives = load_initial_derivatives(base)
    R = prepare_returns(base)
    Sigma = cov_shrinkage_simple(R[CATS_DEFAULT])
    pop = load_population(base)
    flow_weights = build_flow_weights(pop)
    cambios_dates, cambios_M = load_cambios_fondos(base)
    mu = R[CATS_DEFAULT].mean().to_numpy(float)
    bench = generate_benchmark_endogeno(mu, Sigma, age=60.0)
    return {
        "A0": A0,
        "derivatives": derivatives,
        "R": R,
        "Sigma": Sigma,
        "population": pop,
        "flow_weights": flow_weights,
        "cambios_dates": cambios_dates,
        "cambios_M": cambios_M,
        "benchmark": bench,
    }


def run_sequential(n_paths: int,
                   objectives: List[str],
                   config: SimConfig,
                   clean: bool = True) -> Dict[str, pd.DataFrame]:
    out = Path(config.output_dir)
    make_dirs(out, clean=clean)
    inputs = load_all_inputs(config)
    A0 = inputs["A0"]
    derivatives = inputs["derivatives"]
    R = inputs["R"]
    Sigma = inputs["Sigma"]
    flow_weights = inputs["flow_weights"]
    cambios_dates = inputs["cambios_dates"]
    cambios_M = inputs["cambios_M"]
    benchmark_w = np.asarray(inputs["benchmark"]["b_star"], float)

    flow_weights.to_csv(out / "tables" / "flow_weights.csv", index=False)
    pd.DataFrame({"categoria": CATS_DEFAULT, "benchmark_w": benchmark_w}).to_csv(out / "tables" / "benchmark_endogeno.csv", index=False)
    pd.DataFrame(A0, index=FONDOS_DEFAULT, columns=CATS_DEFAULT).to_csv(out / "tables" / "posicion_inicial.csv")
    derivatives.to_csv(out / "tables" / "derivados_iniciales.csv", index=False)
    R.to_csv(out / "tables" / "retornos_mensuales.csv")

    master = np.random.default_rng(config.seed)
    all_monthly = []
    all_metrics = []
    all_opts = []
    for objective in objectives:
        for path_id in range(n_paths):
            rng = np.random.default_rng(int(master.integers(0, 2**32 - 1)))
            res = simulate_path(path_id, A0, derivatives, R, Sigma, benchmark_w, flow_weights, cambios_dates, cambios_M, config, objective, rng)
            all_monthly.append(res["monthly"])
            all_metrics.append(res["metrics"])
            all_opts.append(res["optimizations"])
    monthly = pd.concat(all_monthly, ignore_index=True)
    metrics = pd.concat(all_metrics, ignore_index=True)
    opts = pd.concat(all_opts, ignore_index=True) if all_opts else pd.DataFrame()
    summaries = summarize_path_outputs(monthly, metrics)

    monthly.to_csv(out / "tables" / "flujos_mensuales_full_attribution.csv", index=False)
    metrics.to_csv(out / "tables" / "metricas_mensuales.csv", index=False)
    opts.to_csv(out / "tables" / "auditoria_optimizaciones.csv", index=False)
    for name, df in summaries.items():
        df.to_csv(out / "tables" / f"{name}.csv", index=False)

    readme = f"""# FFGG simulation outputs

Paths: {n_paths}
Objectives: {', '.join(objectives)}
Months: {config.n_months}

Flow rules:
- Cotizacion mensual sistema: {config.cotizacion_mensual_total}
- PP mensual sistema: {config.pp_mensual_total}
- RV mensual sistema: {config.rv_mensual_total}
- Neto mensual exogeno: {config.cotizacion_mensual_total - config.pp_mensual_total - config.rv_mensual_total}

Checks:
- max abs check mensual: {metrics['check_vf'].abs().max():.6e}
- max abs check full attribution: {summaries['full_attribution']['check'].abs().max():.6e}
- max abs check VF: {summaries['vf_attribution']['check'].abs().max():.6e}
"""
    (out / "README.md").write_text(readme, encoding="utf-8")
    return {"monthly": monthly, "metrics": metrics, "optimizations": opts, **summaries}


def zip_outputs(output_dir: str | Path, zip_path: str | Path) -> Path:
    output_dir = Path(output_dir)
    zip_path = Path(zip_path)
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for fp in output_dir.rglob("*"):
            if fp.is_file():
                z.write(fp, fp.relative_to(output_dir.parent))
    return zip_path


if __name__ == "__main__":
    cfg = SimConfig(base_dir=".", output_dir="outputs_ffgg_debug", n_months=36)
    run_sequential(n_paths=10, objectives=OBJECTIVES, config=cfg, clean=True)
