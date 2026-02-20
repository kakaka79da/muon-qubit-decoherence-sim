from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class PathsConfig:
    edep_csv: str = "geant4_output/edep_events.csv"
    qp_csv: str = "qp_output/Nqp_timeseries.csv"
    qubit_csv: str = "qubit_output/T1_T2_timeseries.csv"
    error_csv: str = "qubit_output/error_events.csv"
    dt_scan_csv: str = "analysis_output/dt_scan_results.csv"
    burst_json: str = "analysis_output/burst_metrics.json"
    sweep_csv: str = "analysis_output/correlation_surface_grid.csv"
    geometry_html: str = "outputs/geometry_3d.html"
    decoherence_html: str = "outputs/decoherence_surface.html"
    correlation_html: str = "outputs/correlation_surface.html"
    qp_plot: str = "plots/qp_timeseries_examples.png"
    t1t2_plot: str = "plots/T1_T2_drops.png"
    pvalue_plot: str = "plots/pvalue_vs_dt.png"
    background_hist_prefix: str = "plots/background_hist"
    results_doc: str = "docs/results.md"


@dataclass
class BeamConfig:
    n_events: int = 600
    total_time_s: float = 0.02
    chip_size_mm: tuple[float, float, float] = (10.0, 10.0, 0.5)
    substrate_size_mm: tuple[float, float, float] = (20.0, 20.0, 0.8)
    package_size_mm: tuple[float, float, float] = (30.0, 30.0, 4.0)
    mean_edep_keV: float = 250.0
    sigma_edep_keV: float = 80.0
    muon_theta_sigma_deg: float = 12.0
    geant4_binary: str = "geant4_module/build/muon_edep_sim"
    auto_build_cpp: bool = True
    geant4_fallback_to_dummy: bool = True


@dataclass
class QPConfig:
    k_qp_per_keV: float = 80.0
    tau_qp_us: float = 140.0
    sigma0_mm: float = 0.35
    diffusion_mm2_per_us: float = 0.002
    dt_grid_us: float = 1.0


@dataclass
class QubitConfig:
    n_qubits: int = 4
    qubit_positions_mm: list[tuple[float, float, float]] = field(
        default_factory=lambda: [
            (-3.0, -3.0, 0.0),
            (3.0, -3.0, 0.0),
            (-3.0, 3.0, 0.0),
            (3.0, 3.0, 0.0),
        ]
    )
    gamma1_0_per_us: float = 1.0 / 120.0
    gamma_phi_0_per_us: float = 1.0 / 150.0
    alpha_per_qp_per_us: float = 1.5e-6
    beta_per_qp_per_us: float = 1.2e-6
    p0_err_per_us: float = 1.0e-4
    c1_err_per_qp_per_us: float = 2.0e-8


@dataclass
class AnalysisConfig:
    dt_scan_us: list[float] = field(
        default_factory=lambda: [2, 5, 10, 20, 50, 100, 200, 500, 1000]
    )
    n_shifts: int = 400
    min_shift_s: float = 0.002
    max_shift_s: float = 0.050
    burst_gap_us: float = 60.0
    multi_qubit_window_us: float = 20.0


@dataclass
class VisualizationConfig:
    geometry_points: int = 350
    decoherence_alpha_scale: list[float] = field(default_factory=lambda: [0.5, 1.0, 1.5, 2.0, 3.0])
    correlation_tau_scale: list[float] = field(default_factory=lambda: [0.5, 1.0, 1.5, 2.0, 3.0])


@dataclass
class AppConfig:
    seed: int = 2026
    mode: str = "dummy"
    paths: PathsConfig = field(default_factory=PathsConfig)
    beam: BeamConfig = field(default_factory=BeamConfig)
    qp: QPConfig = field(default_factory=QPConfig)
    qubit: QubitConfig = field(default_factory=QubitConfig)
    analysis: AnalysisConfig = field(default_factory=AnalysisConfig)
    visualization: VisualizationConfig = field(default_factory=VisualizationConfig)


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def _as_tuple3(value: Any, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return fallback
    return (float(value[0]), float(value[1]), float(value[2]))


def load_config(path: str | Path) -> AppConfig:
    path = Path(path)
    user_data = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}

    defaults = {
        "seed": 2026,
        "mode": "dummy",
        "paths": PathsConfig().__dict__,
        "beam": BeamConfig().__dict__,
        "qp": QPConfig().__dict__,
        "qubit": QubitConfig().__dict__,
        "analysis": AnalysisConfig().__dict__,
        "visualization": VisualizationConfig().__dict__,
    }

    merged = _merge(defaults, user_data or {})

    beam = BeamConfig(
        **{
            **merged["beam"],
            "chip_size_mm": _as_tuple3(
                merged["beam"].get("chip_size_mm"),
                BeamConfig().chip_size_mm,
            ),
            "substrate_size_mm": _as_tuple3(
                merged["beam"].get("substrate_size_mm"),
                BeamConfig().substrate_size_mm,
            ),
            "package_size_mm": _as_tuple3(
                merged["beam"].get("package_size_mm"),
                BeamConfig().package_size_mm,
            ),
        }
    )

    qubit_positions = [
        _as_tuple3(pos, (0.0, 0.0, 0.0)) for pos in merged["qubit"].get("qubit_positions_mm", [])
    ]
    qubit = QubitConfig(**{**merged["qubit"], "qubit_positions_mm": qubit_positions})

    return AppConfig(
        seed=int(merged["seed"]),
        mode=str(merged["mode"]),
        paths=PathsConfig(**merged["paths"]),
        beam=beam,
        qp=QPConfig(**merged["qp"]),
        qubit=qubit,
        analysis=AnalysisConfig(**merged["analysis"]),
        visualization=VisualizationConfig(**merged["visualization"]),
    )
