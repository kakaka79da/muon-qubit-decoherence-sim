from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from analysis.correlation import DtScanResult, burst_metrics, run_dt_scan, save_burst_metrics
from analysis.plotting import (
    plot_background_hists,
    plot_pvalue_vs_dt,
    plot_qp_timeseries,
    plot_t1_t2,
    save_correlation_surface,
    save_decoherence_surface,
    save_geometry_3d,
)
from qubit_model.lindblad import simulate_qubit_dynamics

from .config import AppConfig, load_config
from .geant4_bridge import ensure_edep_csv
from .qp_dynamics import save_qp_csv, simulate_qp_timeseries


def _resolve(repo_root: Path, rel: str) -> Path:
    return repo_root / rel


def _write_results_doc(
    path: Path,
    cfg: AppConfig,
    dt_scan: pd.DataFrame,
    burst: dict[str, float | int],
) -> None:
    best = dt_scan.sort_values("p_poisson").iloc[0]
    lines = [
        "# Results (Auto-generated)",
        "",
        "## Key Summary",
        "",
        f"- Best significance at dt = {best['dt_us']:.0f} us",
        f"- z-score = {best['z_score']:.3f}",
        f"- p (Poisson tail) = {best['p_poisson']:.3e}",
        f"- Total errors = {burst['n_errors']}",
        f"- Number of bursts = {burst['n_bursts']}",
        "",
        "## Notes",
        "",
        "- This is a tunable research simulation, not a direct calibrated detector model.",
        "- Multiple-hypothesis caution: dt scan evaluates multiple windows.",
        "",
        "## Figures",
        "",
        "- ../plots/qp_timeseries_examples.png",
        "- ../plots/T1_T2_drops.png",
        "- ../plots/pvalue_vs_dt.png",
        "- ../outputs/geometry_3d.html",
        "- ../outputs/decoherence_surface.html",
        "- ../outputs/correlation_surface.html",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _run_tau_sweep(
    cfg: AppConfig,
    edep_df: pd.DataFrame,
    muon_times: np.ndarray,
    error_times: np.ndarray,
) -> pd.DataFrame:
    rows = []
    for tau_scale in cfg.visualization.correlation_tau_scale:
        # 분석용 surface: tau_qp 스케일 변화에 따른 z-score 맵
        qp_cfg = replace(cfg.qp, tau_qp_us=cfg.qp.tau_qp_us * tau_scale)
        cfg_i = replace(cfg, qp=qp_cfg)
        qp_i = simulate_qp_timeseries(edep_df, cfg_i)
        qubit_i = simulate_qubit_dynamics(qp_i, cfg_i)
        err_i = (
            qubit_i.error_events["t_s"].to_numpy()
            if len(qubit_i.error_events)
            else np.array([])
        )
        if len(err_i) == 0:
            err_i = error_times

        scan_i = run_dt_scan(
            muon_times=muon_times,
            error_times=err_i,
            dt_scan_us=cfg.analysis.dt_scan_us,
            n_shifts=cfg.analysis.n_shifts,
            min_shift_s=cfg.analysis.min_shift_s,
            max_shift_s=cfg.analysis.max_shift_s,
        )

        for row in scan_i.table.itertuples(index=False):
            rows.append(
                {
                    "tau_scale": float(tau_scale),
                    "dt_us": float(row.dt_us),
                    "z_score": float(row.z_score),
                }
            )

    return pd.DataFrame(rows)


def run_pipeline(cfg: AppConfig, repo_root: Path, mode: str | None = None) -> None:
    mode = (mode or cfg.mode).lower()

    edep_csv = ensure_edep_csv(cfg, repo_root, mode=mode)
    edep_df = pd.read_csv(edep_csv)

    qp_res = simulate_qp_timeseries(edep_df, cfg)
    qp_csv = _resolve(repo_root, cfg.paths.qp_csv)
    save_qp_csv(qp_csv, qp_res)
    qp_df = pd.read_csv(qp_csv)

    qubit_res = simulate_qubit_dynamics(qp_res, cfg)
    qubit_csv = _resolve(repo_root, cfg.paths.qubit_csv)
    error_csv = _resolve(repo_root, cfg.paths.error_csv)
    qubit_csv.parent.mkdir(parents=True, exist_ok=True)
    qubit_res.timeseries.to_csv(qubit_csv, index=False)
    qubit_res.error_events.to_csv(error_csv, index=False)

    muon_times = np.sort(edep_df["t0_s"].to_numpy())
    error_times = (
        np.sort(qubit_res.error_events["t_s"].to_numpy())
        if len(qubit_res.error_events)
        else np.array([])
    )

    dt_scan: DtScanResult = run_dt_scan(
        muon_times=muon_times,
        error_times=error_times,
        dt_scan_us=cfg.analysis.dt_scan_us,
        n_shifts=cfg.analysis.n_shifts,
        min_shift_s=cfg.analysis.min_shift_s,
        max_shift_s=cfg.analysis.max_shift_s,
    )
    dt_csv = _resolve(repo_root, cfg.paths.dt_scan_csv)
    dt_csv.parent.mkdir(parents=True, exist_ok=True)
    dt_scan.table.to_csv(dt_csv, index=False)

    burst = burst_metrics(
        qubit_res.error_events,
        gap_us=cfg.analysis.burst_gap_us,
        mq_window_us=cfg.analysis.multi_qubit_window_us,
    )
    save_burst_metrics(_resolve(repo_root, cfg.paths.burst_json), burst)

    # 2D plots
    plot_qp_timeseries(_resolve(repo_root, cfg.paths.qp_plot), qp_df)
    plot_t1_t2(_resolve(repo_root, cfg.paths.t1t2_plot), qubit_res.timeseries)
    plot_pvalue_vs_dt(_resolve(repo_root, cfg.paths.pvalue_plot), dt_scan.table)
    plot_background_hists(
        _resolve(repo_root, cfg.paths.background_hist_prefix),
        dt_scan.backgrounds,
    )

    # interactive 3D
    save_geometry_3d(
        _resolve(repo_root, cfg.paths.geometry_html),
        edep_df,
        {
            "chip": cfg.beam.chip_size_mm,
            "package": cfg.beam.package_size_mm,
        },
        cfg.visualization.geometry_points,
    )
    save_decoherence_surface(
        _resolve(repo_root, cfg.paths.decoherence_html),
        qubit_res.timeseries,
        cfg.visualization.decoherence_alpha_scale,
    )

    sweep_df = _run_tau_sweep(cfg, edep_df, muon_times, error_times)
    sweep_csv = _resolve(repo_root, cfg.paths.sweep_csv)
    sweep_csv.parent.mkdir(parents=True, exist_ok=True)
    sweep_df.to_csv(sweep_csv, index=False)
    save_correlation_surface(_resolve(repo_root, cfg.paths.correlation_html), sweep_df)

    _write_results_doc(_resolve(repo_root, cfg.paths.results_doc), cfg, dt_scan.table, burst)

    print(f"[ok] mode={mode}")
    print(f"[ok] Edep CSV: {edep_csv}")
    print(f"[ok] QP CSV: {_resolve(repo_root, cfg.paths.qp_csv)}")
    print(f"[ok] Qubit CSV: {_resolve(repo_root, cfg.paths.qubit_csv)}")
    print(f"[ok] Error CSV: {_resolve(repo_root, cfg.paths.error_csv)}")
    print(f"[ok] DT scan: {_resolve(repo_root, cfg.paths.dt_scan_csv)}")
    print(f"[ok] Geometry HTML: {_resolve(repo_root, cfg.paths.geometry_html)}")
    print(f"[ok] Decoherence HTML: {_resolve(repo_root, cfg.paths.decoherence_html)}")
    print(f"[ok] Correlation HTML: {_resolve(repo_root, cfg.paths.correlation_html)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Muon -> QP -> Lindblad decoherence pipeline")
    parser.add_argument("--config", default="configs/default.yaml")
    parser.add_argument("--mode", default=None, choices=["dummy", "geant4"], help="Run mode")
    return parser


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parents[1]
    cfg = load_config(args.config)
    run_pipeline(cfg, repo_root, mode=args.mode)


if __name__ == "__main__":
    main()
