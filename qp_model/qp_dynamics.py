from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .config import AppConfig


@dataclass
class QPResult:
    t_s: np.ndarray
    nqp_total: np.ndarray
    nqp_by_qubit: np.ndarray
    qubit_labels: list[str]


def make_time_grid(total_time_s: float, dt_grid_us: float) -> np.ndarray:
    dt_s = dt_grid_us * 1.0e-6
    n = max(2, int(np.ceil(total_time_s / dt_s)) + 1)
    return np.linspace(0.0, total_time_s, n)


def _event_to_qubit_weight(
    event_xyz: tuple[float, float, float],
    qubit_xyz: tuple[float, float, float],
    sigma_mm: np.ndarray,
) -> np.ndarray:
    dx = event_xyz[0] - qubit_xyz[0]
    dy = event_xyz[1] - qubit_xyz[1]
    dz = event_xyz[2] - qubit_xyz[2]
    dist2 = dx * dx + dy * dy + dz * dz
    safe_sigma = np.maximum(sigma_mm, 1.0e-6)
    return np.exp(-dist2 / (2.0 * safe_sigma * safe_sigma))


def simulate_qp_timeseries(edep_df: pd.DataFrame, cfg: AppConfig) -> QPResult:
    qp = cfg.qp
    qubit_cfg = cfg.qubit

    t_s = make_time_grid(cfg.beam.total_time_s, qp.dt_grid_us)
    n_t = len(t_s)

    nqp_total = np.zeros(n_t, dtype=float)
    n_qubits = qubit_cfg.n_qubits
    nqp_by_qubit = np.zeros((n_qubits, n_t), dtype=float)

    tau_us = max(qp.tau_qp_us, 1.0e-9)

    for row in edep_df.itertuples(index=False):
        t0 = float(row.t0_s)
        mask = t_s >= t0
        if not np.any(mask):
            continue

        dt_us = (t_s[mask] - t0) * 1.0e6
        nqp0 = qp.k_qp_per_keV * float(row.Edep_keV)

        temporal = nqp0 * np.exp(-dt_us / tau_us)
        nqp_total[mask] += temporal

        sigma_mm = np.sqrt(
            np.maximum(qp.sigma0_mm**2 + 2.0 * qp.diffusion_mm2_per_us * dt_us, 1.0e-12)
        )
        e_xyz = (float(row.x_mm), float(row.y_mm), float(row.z_mm))

        for iq in range(n_qubits):
            q_xyz = qubit_cfg.qubit_positions_mm[iq % len(qubit_cfg.qubit_positions_mm)]
            spatial_weight = _event_to_qubit_weight(e_xyz, q_xyz, sigma_mm)
            nqp_by_qubit[iq, mask] += temporal * spatial_weight

    labels = [f"q{i}" for i in range(n_qubits)]
    return QPResult(t_s=t_s, nqp_total=nqp_total, nqp_by_qubit=nqp_by_qubit, qubit_labels=labels)


def save_qp_csv(path, result: QPResult) -> None:
    df = pd.DataFrame({"t_s": result.t_s, "N_qp_total": result.nqp_total})
    for i, name in enumerate(result.qubit_labels):
        df[f"N_qp_{name}"] = result.nqp_by_qubit[i]
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
