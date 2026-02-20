from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from qp_model.config import AppConfig
from qp_model.qp_dynamics import QPResult


@dataclass
class QubitResult:
    timeseries: pd.DataFrame
    error_events: pd.DataFrame


def _lindblad_step(
    rho: np.ndarray,
    gamma1_per_us: float,
    gamma_phi_per_us: float,
    dt_s: float,
) -> np.ndarray:
    """단일 스텝 CPTP 업데이트 (진폭 감쇠 + 순수 위상감쇠)."""
    dt_us = dt_s * 1.0e6
    p_ad = 1.0 - np.exp(-max(gamma1_per_us, 0.0) * dt_us)
    deph = np.exp(-max(gamma_phi_per_us, 0.0) * dt_us)

    rho00 = rho[0, 0] + p_ad * rho[1, 1]
    rho11 = (1.0 - p_ad) * rho[1, 1]
    coh = rho[0, 1] * np.sqrt(max(1.0 - p_ad, 0.0)) * deph

    out = np.array(
        [
            [rho00, coh],
            [np.conjugate(coh), rho11],
        ],
        dtype=np.complex128,
    )

    tr = np.real(np.trace(out))
    if tr > 1.0e-15:
        out /= tr
    return out


def _rates_from_qp(nqp: float, cfg: AppConfig) -> tuple[float, float, float, float]:
    q = cfg.qubit
    gamma1 = q.gamma1_0_per_us + q.alpha_per_qp_per_us * nqp
    gamma_phi = q.gamma_phi_0_per_us + q.beta_per_qp_per_us * nqp

    t1_us = np.inf if gamma1 <= 0 else 1.0 / gamma1
    t2_us = np.inf if (gamma1 / 2.0 + gamma_phi) <= 0 else 1.0 / (gamma1 / 2.0 + gamma_phi)
    return gamma1, gamma_phi, t1_us, t2_us


def simulate_qubit_dynamics(qp: QPResult, cfg: AppConfig) -> QubitResult:
    rng = np.random.default_rng(cfg.seed + 17)

    t = qp.t_s
    dt_s = float(np.median(np.diff(t)))
    n_t = len(t)
    n_q = cfg.qubit.n_qubits

    rho_list = [np.array([[0.5, 0.5], [0.5, 0.5]], dtype=np.complex128) for _ in range(n_q)]

    gamma1_mean = np.zeros(n_t)
    gamma_phi_mean = np.zeros(n_t)
    t1_mean = np.zeros(n_t)
    t2_mean = np.zeros(n_t)
    p_err_mean = np.zeros(n_t)

    err_rows: list[dict[str, float | str]] = []

    for i in range(n_t):
        per_q_rates = []
        per_q_err_prob = []

        for qid in range(n_q):
            nqp_local = float(qp.nqp_by_qubit[qid, i])
            nqp_global = float(qp.nqp_total[i])
            nqp_effective = 0.6 * nqp_local + 0.4 * nqp_global

            gamma1, gamma_phi, t1_us, t2_us = _rates_from_qp(nqp_effective, cfg)
            rho_list[qid] = _lindblad_step(rho_list[qid], gamma1, gamma_phi, dt_s)

            # 한국어 메모: p_err는 1us 기준률을 dt에 맞게 환산해서 샘플링.
            base_rate = cfg.qubit.p0_err_per_us + cfg.qubit.c1_err_per_qp_per_us * nqp_effective
            p_step = np.clip(base_rate * dt_s * 1.0e6, 0.0, 1.0)
            per_q_err_prob.append(p_step)
            if rng.random() < p_step:
                err_rows.append(
                    {
                        "t_s": float(t[i]),
                        "qubit_id": f"q{qid}",
                        "p_err": float(p_step),
                    }
                )

            per_q_rates.append((gamma1, gamma_phi, t1_us, t2_us))

        arr = np.array(per_q_rates, dtype=float)
        gamma1_mean[i] = float(np.mean(arr[:, 0]))
        gamma_phi_mean[i] = float(np.mean(arr[:, 1]))
        t1_mean[i] = float(np.mean(arr[:, 2]))
        t2_mean[i] = float(np.mean(arr[:, 3]))
        p_err_mean[i] = float(np.mean(per_q_err_prob))

    ts = pd.DataFrame(
        {
            "t_s": t,
            "N_qp_total": qp.nqp_total,
            "Gamma1_per_us": gamma1_mean,
            "Gamma_phi_per_us": gamma_phi_mean,
            "T1_us": t1_mean,
            "T2_us": t2_mean,
            "p_err_mean": p_err_mean,
        }
    )

    errors = pd.DataFrame(err_rows)
    if len(errors) == 0:
        errors = pd.DataFrame(columns=["t_s", "qubit_id", "p_err"])

    return QubitResult(timeseries=ts, error_events=errors)
