# muon-qubit-decoherence-sim

Hybrid Geant4 + QP burst + Lindblad model for muon-induced decoherence and correlated errors in superconducting qubits.

## Scope and assumptions

This repository targets a **generic transmon-like qubit platform** and uses a tunable research model:

- Muon/radiation events are represented as energy deposition pulses in a simplified chip/package geometry.
- Geant4/C++ handles **classical deposition event generation**.
- Python handles **QP burst dynamics** and **open quantum dynamics (decoherence)**.
- Statistical outputs emphasize reproducibility and hypothesis testing (dt scan, time-shift background, p-values).

한국어 요약:
- Geant4는 고전적 에너지 침적 이벤트를 생성하고,
- Python은 QP 버스트와 Lindblad 기반 시간가변 T1/T2 저하를 계산합니다.

## Repository structure

```text
muon-qubit-decoherence-sim/
├── geant4_module/
├── qp_model/
├── qubit_model/
├── analysis/
├── configs/
├── outputs/                # gitignored
├── plots/                  # gitignored
├── notebooks/
├── docs/
├── tests/
├── .github/workflows/
├── README.md
├── CITATION.cff
└── LICENSE
```

## Quickstart (dummy mode, no Geant4)

```bash
git clone https://github.com/kakaka79da/muon-qubit-decoherence-sim.git
cd muon-qubit-decoherence-sim
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python -m qp_model.pipeline --config configs/default.yaml --mode dummy
```

Key outputs:

- `geant4_output/edep_events.csv`
- `qp_output/Nqp_timeseries.csv`
- `qubit_output/T1_T2_timeseries.csv`
- `analysis_output/dt_scan_results.csv`
- `outputs/geometry_3d.html`
- `outputs/decoherence_surface.html`
- `outputs/correlation_surface.html`

## Full local run (Geant4 mode)

```bash
cmake -S geant4_module -B geant4_module/build -DUSE_GEANT4=ON
cmake --build geant4_module/build --config Release
python -m qp_model.pipeline --config configs/default.yaml --mode geant4
```

If Geant4 runtime is unavailable and `geant4_fallback_to_dummy=true`, the pipeline automatically uses synthetic deposition events.

## Correlation analysis outputs

- dt scan: `[2, 5, 10, 20, 50, 100, 200, 500, 1000] us` (configurable)
- time-shift background (`n_shifts=400` by default)
- z-score + Gaussian tail p-value + Poisson tail p-value
- burst metrics: cluster size, burst duration, multi-qubit coincidence

## Testing and lint

```bash
ruff check .
pytest
```

## How to cite

Please cite this project using the metadata in `CITATION.cff`.

## 👨‍🔬 Authors

**Byeongjin Kwon** (@kakaka79da)

**Minho Kang** (@kakaka79da)

Affiliation: Independent Research Project

This project is intended for research use and academic development.

## License

Apache-2.0 (`LICENSE`).
