# Usage

## Dummy mode (recommended for first run)

```bash
python -m qp_model.pipeline --config configs/default.yaml --mode dummy
```

## Geant4 mode (local)

```bash
cmake -S geant4_module -B geant4_module/build -DUSE_GEANT4=ON
cmake --build geant4_module/build --config Release
python -m qp_model.pipeline --config configs/default.yaml --mode geant4
```

If Geant4 mode fails and `geant4_fallback_to_dummy=true`, the pipeline falls back to synthetic deposition generation.

## Outputs

- `geant4_output/edep_events.csv`
- `qp_output/Nqp_timeseries.csv`
- `qubit_output/T1_T2_timeseries.csv`
- `analysis_output/dt_scan_results.csv`
- `outputs/geometry_3d.html`
- `outputs/decoherence_surface.html`
- `outputs/correlation_surface.html`
