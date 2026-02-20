from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from .config import AppConfig


def generate_dummy_edep_csv(path: Path, cfg: AppConfig) -> Path:
    """빠른 검증용 synthetic Edep 생성기 (Geant4 미설치 환경 대응)."""
    rng = np.random.default_rng(cfg.seed)
    n = cfg.beam.n_events

    t0 = np.sort(rng.random(n) * cfg.beam.total_time_s)

    chip_x, chip_y, _ = cfg.beam.chip_size_mm
    _, _, package_z = cfg.beam.package_size_mm

    x = rng.uniform(-chip_x / 2.0, chip_x / 2.0, size=n)
    y = rng.uniform(-chip_y / 2.0, chip_y / 2.0, size=n)
    z = rng.uniform(-package_z / 2.0, package_z / 2.0, size=n)

    edep = np.clip(
        rng.normal(cfg.beam.mean_edep_keV, cfg.beam.sigma_edep_keV, size=n),
        0.5,
        None,
    )

    df = pd.DataFrame(
        {
            "event_id": np.arange(n, dtype=int),
            "t0_s": t0,
            "x_mm": x,
            "y_mm": y,
            "z_mm": z,
            "Edep_keV": edep,
        }
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path


def _build_cpp(repo_root: Path) -> None:
    build_dir = repo_root / "geant4_module" / "build"
    build_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["cmake", "-S", str(repo_root / "geant4_module"), "-B", str(build_dir)],
        check=True,
    )
    subprocess.run(["cmake", "--build", str(build_dir), "--config", "Release"], check=True)


def _run_cpp_generator(repo_root: Path, cfg: AppConfig, mode: str, out_csv: Path) -> Path:
    exe = repo_root / cfg.beam.geant4_binary
    if not exe.exists() and cfg.beam.auto_build_cpp:
        _build_cpp(repo_root)

    cmd = [
        str(exe),
        "--mode",
        mode,
        "--output",
        str(out_csv),
        "--n-events",
        str(cfg.beam.n_events),
        "--total-time-s",
        str(cfg.beam.total_time_s),
        "--chip-x-mm",
        str(cfg.beam.chip_size_mm[0]),
        "--chip-y-mm",
        str(cfg.beam.chip_size_mm[1]),
        "--package-z-mm",
        str(cfg.beam.package_size_mm[2]),
        "--mean-edep-keV",
        str(cfg.beam.mean_edep_keV),
        "--sigma-edep-keV",
        str(cfg.beam.sigma_edep_keV),
        "--theta-sigma-deg",
        str(cfg.beam.muon_theta_sigma_deg),
        "--seed",
        str(cfg.seed),
    ]

    subprocess.run(cmd, check=True)
    return out_csv


def ensure_edep_csv(cfg: AppConfig, repo_root: Path, mode: str | None = None) -> Path:
    out_csv = repo_root / cfg.paths.edep_csv
    mode = (mode or cfg.mode).lower()

    if mode == "dummy":
        return generate_dummy_edep_csv(out_csv, cfg)

    try:
        return _run_cpp_generator(repo_root, cfg, mode="geant4", out_csv=out_csv)
    except Exception:
        if cfg.beam.geant4_fallback_to_dummy:
            return generate_dummy_edep_csv(out_csv, cfg)
        raise
