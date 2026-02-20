# Geant4 Module (C++)

This folder provides a minimal C++ event generator scaffold for radiation energy deposition.

## Quick build (dummy backend)

```bash
cmake -S geant4_module -B geant4_module/build
cmake --build geant4_module/build --config Release
./geant4_module/build/muon_edep_sim --mode dummy --output geant4_output/edep_events.csv
```

## Build with Geant4 (local)

If Geant4 is installed and discoverable by CMake:

```bash
cmake -S geant4_module -B geant4_module/build -DUSE_GEANT4=ON
cmake --build geant4_module/build --config Release
./geant4_module/build/muon_edep_sim --mode geant4 --output geant4_output/edep_events.csv
```

Notes:
- CI does not require Geant4; it compile-checks the default (`USE_GEANT4=OFF`) mode.
- The current Geant4 branch is a minimal extension point and defaults to dummy-like generation unless fully extended with detector actions.
