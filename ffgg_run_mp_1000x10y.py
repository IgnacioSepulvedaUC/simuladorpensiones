# -*- coding: utf-8 -*-
"""
ffgg_run_mp_1000x10y.py
=======================
Runner multiprocessing para el modelo FFGG final.

Objetivo de corrida default:
- 40 workers
- 1000 paths
- 10 años = 120 meses
- 4 funciones objetivo:
    1. te_puro
    2. te_duracion
    3. te_fx_slippage
    4. retorno_m3
- Guarda portafolios y full attribution de flujos para cada objetivo.

Uso:
    python ffgg_run_mp_1000x10y.py \
        --base-dir . \
        --output-dir outputs_ffgg_mp \
        --n-paths 1000 \
        --n-years 10 \
        --workers 40

Requiere que ffgg_modelo_final.py este en el mismo directorio o en PYTHONPATH.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List
import json
import os
import shutil
import traceback

import numpy as np
import pandas as pd

import ffgg_modelo_final as model


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="FFGG multiprocessing runner: 1000 paths x 10 years x 4 objectives")
    p.add_argument("--base-dir", default=".", help="Carpeta con inputs")
    p.add_argument("--output-dir", default="outputs_ffgg_mp", help="Carpeta de salida")
    p.add_argument("--n-paths", type=int, default=1000)
    p.add_argument("--n-years", type=int, default=10)
    p.add_argument("--workers", type=int, default=40)
    p.add_argument("--seed", type=int, default=20260708)
    p.add_argument("--start-year", type=int, default=2026)
    p.add_argument("--objectives", nargs="+", default=model.OBJECTIVES)
    p.add_argument("--clean-output", action="store_true")
    p.add_argument("--write-monthly", action="store_true", help="Guarda mensual path a path. Pesado para 1000 paths.")
    p.add_argument("--no-parquet", action="store_true", help="Usa csv en vez de parquet")
    return p.parse_args()


def save_df(df: pd.DataFrame, path_no_ext: Path, no_parquet: bool = False) -> Path:
    path_no_ext.parent.mkdir(parents=True, exist_ok=True)
    if no_parquet:
        p = path_no_ext.with_suffix(".csv")
        df.to_csv(p, index=False)
        return p
    try:
        p = path_no_ext.with_suffix(".parquet")
        df.to_parquet(p, index=False)
        return p
    except Exception:
        p = path_no_ext.with_suffix(".csv")
        df.to_csv(p, index=False)
        return p


def run_one_job(job: Dict) -> Dict:
    """Corre un path para un objetivo. Se ejecuta dentro de cada proceso."""
    objective = job["objective"]
    path_id = int(job["path_id"])
    cfg_dict = job["config"]
    write_monthly = bool(job["write_monthly"])
    no_parquet = bool(job["no_parquet"])
    out_root = Path(job["out_root"])
    seed = int(job["seed"])

    cfg = model.SimConfig(**cfg_dict)
    try:
        inputs = model.load_all_inputs(cfg)
        rng = np.random.default_rng(seed)
        res = model.simulate_path(
            path_id=path_id,
            A0=inputs["A0"],
            derivatives0=inputs["derivatives"],
            R=inputs["R"],
            Sigma=inputs["Sigma"],
            benchmark_w=np.asarray(inputs["benchmark"]["b_star"], float),
            flow_weights=inputs["flow_weights"],
            cambios_dates=inputs["cambios_dates"],
            cambios_M=inputs["cambios_M"],
            config=cfg,
            objective_name=objective,
            rng=rng,
        )
        summaries = model.summarize_path_outputs(res["monthly"], res["metrics"])
        path_dir = out_root / "paths" / objective / f"path_{path_id:04d}"
        path_dir.mkdir(parents=True, exist_ok=True)

        files = {}
        files["metrics"] = str(save_df(res["metrics"], path_dir / "metricas_mensuales", no_parquet))
        files["optimizations"] = str(save_df(res["optimizations"], path_dir / "auditoria_optimizaciones", no_parquet))
        files["full_attribution"] = str(save_df(summaries["full_attribution"], path_dir / "full_attribution", no_parquet))
        files["vf_attribution"] = str(save_df(summaries["vf_attribution"], path_dir / "vf_attribution", no_parquet))
        files["annual_portfolios"] = str(save_df(summaries["annual_portfolios"], path_dir / "portafolios_cierre_anio", no_parquet))
        files["annual_metrics"] = str(save_df(summaries["annual_metrics"], path_dir / "metricas_cierre_anio", no_parquet))
        if write_monthly:
            files["monthly"] = str(save_df(res["monthly"], path_dir / "flujos_mensuales_full_attribution", no_parquet))

        vf = summaries["vf_attribution"].iloc[0].to_dict()
        status = {
            "objective": objective,
            "path_id": path_id,
            "ok": True,
            "vf_inicial": float(vf["vf_inicial"]),
            "vf_final": float(vf["vf_final"]),
            "delta_vf": float(vf["delta_vf"]),
            "check_vf": float(vf["check"]),
            "max_check_mensual": float(res["metrics"]["check_vf"].abs().max()),
            "files": files,
        }
        (path_dir / "status.json").write_text(json.dumps(status, indent=2, default=str), encoding="utf-8")
        return status
    except Exception as exc:
        err = {
            "objective": objective,
            "path_id": path_id,
            "ok": False,
            "error": str(exc),
            "traceback": traceback.format_exc(),
        }
        err_dir = out_root / "paths" / objective / f"path_{path_id:04d}"
        err_dir.mkdir(parents=True, exist_ok=True)
        (err_dir / "error.json").write_text(json.dumps(err, indent=2), encoding="utf-8")
        return err


def read_many_status_outputs(status: pd.DataFrame, key: str) -> pd.DataFrame:
    frames = []
    for _, row in status[status["ok"]].iterrows():
        files = row.get("files")
        if isinstance(files, str):
            try:
                files = json.loads(files.replace("'", '"'))
            except Exception:
                files = None
        if not isinstance(files, dict) or key not in files:
            continue
        p = Path(files[key])
        try:
            if p.suffix == ".parquet":
                frames.append(pd.read_parquet(p))
            else:
                frames.append(pd.read_csv(p))
        except Exception:
            continue
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def consolidate_outputs(out_root: Path, statuses: List[Dict], no_parquet: bool = False) -> None:
    cons = out_root / "consolidado"
    cons.mkdir(parents=True, exist_ok=True)
    status = pd.DataFrame(statuses)
    # Convertir dict files a JSON string para CSV.
    status_csv = status.copy()
    if "files" in status_csv.columns:
        status_csv["files"] = status_csv["files"].apply(lambda x: json.dumps(x, default=str) if isinstance(x, dict) else x)
    status_csv.to_csv(cons / "status_paths.csv", index=False)

    for key in ["vf_attribution", "full_attribution", "annual_portfolios", "annual_metrics"]:
        df = read_many_status_outputs(status, key)
        if df.empty:
            continue
        save_df(df, cons / key, no_parquet)
        if key == "vf_attribution":
            summ = df.groupby("objective").agg(
                n_paths=("path", "nunique"),
                vf_inicial_mean=("vf_inicial", "mean"),
                vf_final_mean=("vf_final", "mean"),
                delta_vf_mean=("delta_vf", "mean"),
                delta_vf_p5=("delta_vf", lambda x: x.quantile(0.05)),
                delta_vf_p95=("delta_vf", lambda x: x.quantile(0.95)),
                check_abs_max=("check", lambda x: x.abs().max()),
            ).reset_index()
            summ.to_csv(cons / "vf_attribution_resumen_por_objetivo.csv", index=False)
        if key == "full_attribution":
            comp_cols = [
                "pnl_retornos", "flujo_cotizacion", "flujo_pago_pension", "flujo_renta_vitalicia",
                "flujo_cambio_fondos", "flujo_rebalanceo", "flujo_total", "delta_aum",
            ]
            cols = [c for c in comp_cols if c in df.columns]
            summ = df.groupby(["objective", "categoria"])[cols].agg(["mean", "std", "min", "max"]).reset_index()
            summ.to_csv(cons / "full_attribution_resumen_por_objetivo_categoria.csv", index=False)

    readme = f"""# Consolidado MP FFGG

Jobs: {len(status)}
OK: {int(status['ok'].sum()) if 'ok' in status.columns else 0}
Fail: {int((~status['ok']).sum()) if 'ok' in status.columns else 0}

Archivos principales:
- status_paths.csv
- vf_attribution.parquet/csv
- full_attribution.parquet/csv
- annual_portfolios.parquet/csv
- annual_metrics.parquet/csv
- vf_attribution_resumen_por_objetivo.csv
- full_attribution_resumen_por_objetivo_categoria.csv
"""
    (cons / "README.md").write_text(readme, encoding="utf-8")


def main() -> None:
    args = parse_args()
    out_root = Path(args.output_dir)
    if args.clean_output and out_root.exists():
        shutil.rmtree(out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    cfg = model.SimConfig(
        base_dir=args.base_dir,
        output_dir=args.output_dir,
        start_year=args.start_year,
        n_months=int(args.n_years) * 12,
        seed=args.seed,
        save_monthly=args.write_monthly,
    )
    (out_root / "config.json").write_text(json.dumps({**model.asdict(cfg), "objectives": args.objectives, "n_paths": args.n_paths, "workers": args.workers}, indent=2, default=str), encoding="utf-8")

    master = np.random.default_rng(args.seed)
    jobs = []
    for objective in args.objectives:
        for path_id in range(args.n_paths):
            jobs.append({
                "objective": objective,
                "path_id": path_id,
                "config": model.asdict(cfg),
                "out_root": str(out_root),
                "seed": int(master.integers(0, 2**32 - 1)),
                "write_monthly": bool(args.write_monthly),
                "no_parquet": bool(args.no_parquet),
            })

    statuses = []
    print(f"Running {len(jobs)} jobs with {args.workers} workers", flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(run_one_job, job) for job in jobs]
        for k, fut in enumerate(as_completed(futs), start=1):
            st = fut.result()
            statuses.append(st)
            if k % max(1, min(50, len(jobs) // 20)) == 0 or k == len(jobs):
                ok = sum(1 for x in statuses if x.get("ok"))
                print(f"{k}/{len(jobs)} done | ok={ok} fail={k-ok}", flush=True)

    consolidate_outputs(out_root, statuses, no_parquet=args.no_parquet)
    print(f"DONE -> {out_root / 'consolidado'}", flush=True)


if __name__ == "__main__":
    main()
