from __future__ import annotations

import json
import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

try:
    from scipy.stats import norm, poisson
except Exception:  # pragma: no cover - scipy fallback
    norm = None
    poisson = None


@dataclass
class DtScanResult:
    table: pd.DataFrame
    backgrounds: dict[float, np.ndarray]


def count_coincidences(muon_times: np.ndarray, error_times: np.ndarray, dt_s: float) -> int:
    mu = np.sort(muon_times)
    er = np.sort(error_times)

    count = 0
    j0 = 0
    n = len(er)

    for tm in mu:
        lo = tm - dt_s
        hi = tm + dt_s
        while j0 < n and er[j0] < lo:
            j0 += 1
        j = j0
        hit = False
        while j < n and er[j] <= hi:
            hit = True
            break
        if hit:
            count += 1
    return count


def _poisson_sf(k: int, lam: float) -> float:
    if lam <= 0:
        return 1.0 if k <= 0 else 0.0
    if poisson is not None:
        return float(poisson.sf(k - 1, lam))

    # scipy 미사용 시 수치적으로 안정한 근사 합
    terms = []
    for i in range(max(k, 0), max(k, 0) + 400):
        logp = -lam + i * math.log(lam) - math.lgamma(i + 1)
        terms.append(math.exp(logp))
        if terms[-1] < 1.0e-14:
            break
    return float(min(sum(terms), 1.0))


def _gaussian_sf(z: float) -> float:
    if norm is not None:
        return float(norm.sf(z))
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def run_dt_scan(
    muon_times: np.ndarray,
    error_times: np.ndarray,
    dt_scan_us: list[float],
    n_shifts: int,
    min_shift_s: float,
    max_shift_s: float,
) -> DtScanResult:
    shifts = np.linspace(min_shift_s, max_shift_s, n_shifts)
    shifts = np.concatenate([-shifts[::-1], shifts])

    rows = []
    bg_map: dict[float, np.ndarray] = {}

    for dt_us in dt_scan_us:
        dt_s = dt_us * 1.0e-6
        obs = count_coincidences(muon_times, error_times, dt_s)

        bg = []
        for s in shifts:
            bg.append(count_coincidences(muon_times, error_times + s, dt_s))
        bg_arr = np.asarray(bg, dtype=float)

        bg_mean = float(np.mean(bg_arr))
        bg_std = float(np.std(bg_arr, ddof=1)) if len(bg_arr) > 1 else 0.0
        z = (obs - bg_mean) / (bg_std + 1.0e-12)

        p_gauss = _gaussian_sf(z)
        p_poisson = _poisson_sf(obs, bg_mean)

        rows.append(
            {
                "dt_us": float(dt_us),
                "obs": float(obs),
                "bg_mean": bg_mean,
                "bg_std": bg_std,
                "z_score": float(z),
                "p_gaussian": float(p_gauss),
                "p_poisson": float(p_poisson),
            }
        )
        bg_map[float(dt_us)] = bg_arr

    return DtScanResult(table=pd.DataFrame(rows), backgrounds=bg_map)


def burst_metrics(
    error_df: pd.DataFrame,
    gap_us: float,
    mq_window_us: float,
) -> dict[str, float | int | list[float]]:
    if len(error_df) == 0:
        return {
            "n_errors": 0,
            "n_bursts": 0,
            "mean_cluster_size": 0.0,
            "mean_burst_duration_us": 0.0,
            "multi_qubit_coincidences": 0,
        }

    df = error_df.sort_values("t_s").reset_index(drop=True)
    gap_s = gap_us * 1.0e-6
    mq_window_s = mq_window_us * 1.0e-6

    clusters = []
    start = 0
    for i in range(1, len(df)):
        if (df.loc[i, "t_s"] - df.loc[i - 1, "t_s"]) > gap_s:
            clusters.append(df.iloc[start:i])
            start = i
    clusters.append(df.iloc[start:])

    sizes = [len(c) for c in clusters]
    durations_us = [float((c["t_s"].max() - c["t_s"].min()) * 1.0e6) for c in clusters]

    # 다중 큐빗 동시성: 서로 다른 qubit 이벤트가 window 내 존재하는 쌍 개수
    times = df["t_s"].to_numpy()
    qubits = df["qubit_id"].to_numpy()
    mq_count = 0
    j0 = 0
    for i in range(len(times)):
        while j0 < len(times) and times[j0] < times[i] - mq_window_s:
            j0 += 1
        j = max(j0, i + 1)
        while j < len(times) and times[j] <= times[i] + mq_window_s:
            if qubits[j] != qubits[i]:
                mq_count += 1
            j += 1

    return {
        "n_errors": int(len(df)),
        "n_bursts": int(len(clusters)),
        "mean_cluster_size": float(np.mean(sizes)),
        "median_cluster_size": float(np.median(sizes)),
        "mean_burst_duration_us": float(np.mean(durations_us)),
        "multi_qubit_coincidences": int(mq_count),
    }


def save_burst_metrics(path, payload: dict[str, float | int | list[float]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
