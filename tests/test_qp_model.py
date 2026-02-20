import numpy as np
import pandas as pd

from qp_model.config import AppConfig, BeamConfig, QPConfig
from qp_model.qp_dynamics import simulate_qp_timeseries


def test_qp_decay_monotonic_after_single_event():
    cfg = AppConfig(
        beam=BeamConfig(total_time_s=0.0005, n_events=1),
        qp=QPConfig(k_qp_per_keV=10.0, tau_qp_us=50.0, dt_grid_us=5.0),
    )

    edep = pd.DataFrame(
        {
            "event_id": [0],
            "t0_s": [0.0],
            "x_mm": [0.0],
            "y_mm": [0.0],
            "z_mm": [0.0],
            "Edep_keV": [100.0],
        }
    )

    res = simulate_qp_timeseries(edep, cfg)
    assert np.isclose(res.nqp_total[0], 1000.0)
    assert np.all(np.diff(res.nqp_total[:20]) <= 1.0e-12)


def test_qp_decay_ratio_matches_tau():
    cfg = AppConfig(
        beam=BeamConfig(total_time_s=0.0006, n_events=1),
        qp=QPConfig(k_qp_per_keV=1.0, tau_qp_us=100.0, dt_grid_us=10.0),
    )
    edep = pd.DataFrame(
        {
            "event_id": [0],
            "t0_s": [0.0],
            "x_mm": [0.0],
            "y_mm": [0.0],
            "z_mm": [0.0],
            "Edep_keV": [200.0],
        }
    )
    res = simulate_qp_timeseries(edep, cfg)

    i0 = 0
    i1 = int(100.0 / cfg.qp.dt_grid_us)
    ratio = res.nqp_total[i1] / res.nqp_total[i0]
    assert np.isclose(ratio, np.exp(-1.0), atol=0.05)
