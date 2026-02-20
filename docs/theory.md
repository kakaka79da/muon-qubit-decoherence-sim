# Theory

## Physical chain

Muon / radiation event → energy deposition in package/substrate → phonon and quasiparticle burst → enhanced relaxation/dephasing rates → transient error bursts.

## QP model

For each deposition event with energy `Edep`:

- `N_qp0 = k_qp * Edep`
- `N_qp_event(t) = N_qp0 * exp(-(t-t0)/tau_qp)`

Optional diffusion/spatial weighting:

- `sigma(t) = sqrt(sigma0^2 + 2 D (t-t0))`
- weighted coupling to each qubit via Gaussian distance kernel.

## Open quantum model (Lindblad-inspired step map)

Time-varying rates:

- `Gamma1(t) = Gamma1_0 + alpha * N_qp(t)`
- `Gamma_phi(t) = Gamma_phi_0 + beta * N_qp(t)`

Then:

- `T1(t)=1/Gamma1(t)`
- `T2(t)=1/(Gamma1(t)/2 + Gamma_phi(t))`

## Correlation statistics

Given muon trigger times and error-event times:

- coincidence count in `±Delta t`
- time-shift background
- `z` score and `p`-value (Gaussian + Poisson tail)
- burst metrics (cluster size/duration, multi-qubit coincidence)

## Modeling caveat

This repository is a tunable research framework, not a detector-calibrated Geant4 production model.
