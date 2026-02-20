import numpy as np

from qp_model.config import AppConfig, BeamConfig, QPConfig
from qp_model.qp_dynamics import QPResult
from qubit_model.lindblad import _lindblad_step, simulate_qubit_dynamics


def test_lindblad_step_trace_is_one():
    rho = np.array([[0.5, 0.5], [0.5, 0.5]], dtype=np.complex128)
    out = _lindblad_step(rho, gamma1_per_us=0.01, gamma_phi_per_us=0.02, dt_s=1e-6)
    assert np.isclose(np.trace(out), 1.0)


def test_lindblad_step_positive_semidefinite():
    rho = np.array([[0.6, 0.2], [0.2, 0.4]], dtype=np.complex128)
    out = _lindblad_step(rho, gamma1_per_us=0.2, gamma_phi_per_us=0.1, dt_s=1e-6)
    eigs = np.linalg.eigvalsh(out)
    assert np.min(eigs) >= -1.0e-12


def test_simulation_outputs_finite_t1_t2():
    t = np.linspace(0.0, 4e-4, 401)
    nqp = np.linspace(0.0, 2e4, len(t))
    nqp_qubits = np.vstack([nqp, nqp * 0.9])

    qp = QPResult(t_s=t, nqp_total=nqp, nqp_by_qubit=nqp_qubits, qubit_labels=["q0", "q1"])
    cfg = AppConfig(
        beam=BeamConfig(total_time_s=4e-4),
        qp=QPConfig(dt_grid_us=1.0),
    )
    cfg.qubit.n_qubits = 2

    result = simulate_qubit_dynamics(qp, cfg)
    assert np.all(np.isfinite(result.timeseries["T1_us"]))
    assert np.all(np.isfinite(result.timeseries["T2_us"]))
