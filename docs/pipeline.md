# Pipeline

## Data flow

1. `geant4_module/` generates `geant4_output/edep_events.csv`
2. `qp_model/qp_dynamics.py` computes `N_qp(t)`
3. `qubit_model/lindblad.py` computes `T1/T2(t)` and synthetic error events
4. `analysis/correlation.py` computes dt scan + background + burst metrics
5. `analysis/plotting.py` renders 2D/3D outputs and docs summary

## Scope / Assumptions

- Target platform: generic transmon-like superconducting qubit
- Radiation source: muon/cosmic-ray-like energy deposition pulses
- QP conversion and diffusion: parameterized (calibration-ready)
- Decoherence: time-varying Lindblad rates driven by QP load
- Goal: publication-ready exploratory figures/statistics with tunable parameters

한국어 요약:
- Geant4(또는 더미)로 고전적 에너지 침적을 만들고,
- Python에서 QP 동역학과 개방계 양자 동역학을 결합해 상관통계를 계산합니다.
