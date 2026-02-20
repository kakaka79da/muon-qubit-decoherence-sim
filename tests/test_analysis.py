import numpy as np
import pandas as pd

from analysis.correlation import burst_metrics, run_dt_scan


def test_dt_scan_reproducibility_fixed_inputs():
    mu = np.array([0.001, 0.003, 0.005, 0.007])
    err = np.array([0.001001, 0.003004, 0.0069])

    a = run_dt_scan(mu, err, [5, 20, 100], n_shifts=40, min_shift_s=0.01, max_shift_s=0.02)
    b = run_dt_scan(mu, err, [5, 20, 100], n_shifts=40, min_shift_s=0.01, max_shift_s=0.02)

    assert np.allclose(a.table["obs"], b.table["obs"])
    assert np.allclose(a.table["bg_mean"], b.table["bg_mean"])


def test_burst_metrics_nonzero():
    df = pd.DataFrame(
        {
            "t_s": [1e-3, 1.01e-3, 1.03e-3, 2e-3],
            "qubit_id": ["q0", "q1", "q0", "q2"],
            "p_err": [0.1, 0.2, 0.1, 0.3],
        }
    )
    m = burst_metrics(df, gap_us=50.0, mq_window_us=30.0)
    assert m["n_errors"] == 4
    assert m["n_bursts"] >= 1
