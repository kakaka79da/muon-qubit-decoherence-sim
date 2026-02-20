# Muon-Qubit Decoherence Simulation

Hybrid simulation pipeline connecting:

1. Cosmic-ray / muon energy deposition (classical)
2. Quasiparticle burst dynamics (mesoscopic)
3. Lindblad open-quantum decoherence (quantum)
4. Correlated error statistics

한국어 요약:
- 이 프로젝트는 뮤온/복사선 에너지 침적이 초전도 큐빗의 T1/T2 저하와 오류 군집(burst)으로 이어지는 과정을 단계적으로 연결합니다.

## Quickstart

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt

# 빠른 더미 모드 (Geant4 불필요)
python -m qp_model.pipeline --config configs/default.yaml --mode dummy
```

Outputs are generated under `outputs/`, `plots/`, `qp_output/`, `qubit_output/`, and `analysis_output/`.
