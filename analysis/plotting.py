from __future__ import annotations

# ruff: noqa: E402
import os
import tempfile
from pathlib import Path

cache_dir = Path(tempfile.gettempdir()) / "muon_qubit_matplotlib_cache"
cache_dir.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("MPLCONFIGDIR", str(cache_dir))
os.environ.setdefault("XDG_CACHE_HOME", str(cache_dir))

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

matplotlib.use("Agg")


def plot_qp_timeseries(path: Path, qp_df: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4), dpi=160)
    ax.plot(qp_df["t_s"] * 1e3, qp_df["N_qp_total"], color="#1d4ed8", lw=1.5)
    ax.set_xlabel("Time (ms)")
    ax.set_ylabel("N_qp_total")
    ax.set_title("Quasiparticle burst dynamics")
    ax.grid(alpha=0.3, linestyle="--")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def plot_t1_t2(path: Path, ts: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(8, 4), dpi=160)
    ax.plot(ts["t_s"] * 1e3, ts["T1_us"], label="T1", lw=1.4)
    ax.plot(ts["t_s"] * 1e3, ts["T2_us"], label="T2", lw=1.4)
    ax.set_xlabel("Time (ms)")
    ax.set_ylabel("Coherence time (us)")
    ax.set_title("Muon/QP-driven decoherence drops")
    ax.grid(alpha=0.3, linestyle="--")
    ax.legend()
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def plot_pvalue_vs_dt(path: Path, dt_scan: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=160)
    ax.plot(dt_scan["dt_us"], dt_scan["p_gaussian"], "o-", label="Gaussian tail")
    ax.plot(dt_scan["dt_us"], dt_scan["p_poisson"], "s--", label="Poisson tail")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Delta t (us)")
    ax.set_ylabel("p-value")
    ax.set_title("Correlation significance vs coincidence window")
    ax.grid(alpha=0.3, linestyle="--")
    ax.legend()
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    plt.close(fig)


def plot_background_hists(prefix: str | Path, backgrounds: dict[float, np.ndarray]) -> None:
    prefix = Path(prefix)
    prefix.parent.mkdir(parents=True, exist_ok=True)
    for dt_us, arr in backgrounds.items():
        fig, ax = plt.subplots(figsize=(6.2, 4.0), dpi=150)
        ax.hist(arr, bins=min(30, max(10, int(np.sqrt(len(arr))))), alpha=0.85, color="#0ea5e9")
        ax.set_title(f"Background coincidence histogram (dt={dt_us:g} us)")
        ax.set_xlabel("Coincidence count")
        ax.set_ylabel("Frequency")
        ax.grid(alpha=0.25, linestyle="--")
        fig.tight_layout()
        fig.savefig(prefix.parent / f"{prefix.name}_{int(dt_us)}us.png")
        plt.close(fig)


def save_geometry_3d(
    path: Path,
    edep_df: pd.DataFrame,
    geometry_cfg: dict[str, tuple[float, float, float]],
    n_points: int,
) -> None:
    rng = np.random.default_rng(0)
    idx = rng.choice(len(edep_df), size=min(n_points, len(edep_df)), replace=False)
    d = edep_df.iloc[idx].copy()

    chip = geometry_cfg["chip"]
    package = geometry_cfg["package"]

    fig = go.Figure()

    for name, dims, color, z0 in [
        ("chip", chip, "rgba(99,102,241,0.2)", 0.0),
        ("package", package, "rgba(16,185,129,0.15)", 0.0),
    ]:
        x = np.linspace(-dims[0] / 2.0, dims[0] / 2.0, 2)
        y = np.linspace(-dims[1] / 2.0, dims[1] / 2.0, 2)
        xx, yy = np.meshgrid(x, y)
        zz = np.full_like(xx, z0)
        fig.add_trace(
            go.Surface(
                x=xx,
                y=yy,
                z=zz,
                opacity=0.25,
                showscale=False,
                colorscale=[[0, color], [1, color]],
                name=name,
            )
        )

    fig.add_trace(
        go.Scatter3d(
            x=d["x_mm"],
            y=d["y_mm"],
            z=d["z_mm"],
            mode="markers",
            marker={
                "size": 3,
                "color": d["Edep_keV"],
                "colorscale": "Turbo",
                "colorbar": {"title": "Edep (keV)"},
            },
            name="deposition points",
        )
    )

    fig.update_layout(
        title="3D chip/package geometry with deposition points",
        scene={"xaxis_title": "x (mm)", "yaxis_title": "y (mm)", "zaxis_title": "z (mm)"},
        margin={"l": 0, "r": 0, "b": 0, "t": 35},
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(path), include_plotlyjs="cdn")


def save_decoherence_surface(path: Path, ts: pd.DataFrame, alpha_scales: list[float]) -> None:
    t_ms = ts["t_s"].to_numpy() * 1e3
    nqp = ts["N_qp_total"].to_numpy()
    g10 = float(np.median(ts["Gamma1_per_us"]))
    gp0 = float(np.median(ts["Gamma_phi_per_us"]))

    t1_surface = []
    t2_surface = []
    for s in alpha_scales:
        gamma1 = g10 + s * np.maximum(nqp, 0.0) * 1.0e-6
        gamma_phi = gp0 + s * np.maximum(nqp, 0.0) * 8.0e-7
        t1_surface.append(1.0 / np.maximum(gamma1, 1e-12))
        t2_surface.append(1.0 / np.maximum(gamma1 / 2.0 + gamma_phi, 1e-12))

    t1_surface = np.asarray(t1_surface)
    t2_surface = np.asarray(t2_surface)

    fig = make_subplots(
        rows=1,
        cols=2,
        specs=[[{"type": "surface"}, {"type": "surface"}]],
        subplot_titles=("T1 surface", "T2 surface"),
    )
    fig.add_trace(
        go.Surface(x=t_ms, y=alpha_scales, z=t1_surface, colorscale="Viridis", showscale=False),
        1,
        1,
    )
    fig.add_trace(
        go.Surface(x=t_ms, y=alpha_scales, z=t2_surface, colorscale="Plasma", showscale=False),
        1,
        2,
    )
    fig.update_layout(
        title="Decoherence surfaces vs time and coupling scale",
        scene={"xaxis_title": "time (ms)", "yaxis_title": "alpha scale", "zaxis_title": "T1 (us)"},
        scene2={"xaxis_title": "time (ms)", "yaxis_title": "alpha scale", "zaxis_title": "T2 (us)"},
        margin={"l": 0, "r": 0, "b": 0, "t": 35},
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(path), include_plotlyjs="cdn")


def save_correlation_surface(path: Path, sweep_df: pd.DataFrame) -> None:
    pivot = sweep_df.pivot(index="tau_scale", columns="dt_us", values="z_score")
    y = pivot.index.to_numpy(dtype=float)
    x = pivot.columns.to_numpy(dtype=float)
    z = pivot.to_numpy(dtype=float)

    fig = go.Figure(data=[go.Surface(x=x, y=y, z=z, colorscale="Cividis")])
    fig.update_layout(
        title="Correlation z-score surface (tau_qp scale vs delta t)",
        scene={"xaxis_title": "dt (us)", "yaxis_title": "tau_qp scale", "zaxis_title": "z-score"},
        margin={"l": 0, "r": 0, "b": 0, "t": 35},
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(path), include_plotlyjs="cdn")
