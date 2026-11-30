---
name: idm-tour
description: Five-minute all-local tour of the inelastic dark matter server - describe it, check the 1.1 TeV / 350 keV inelastic higgsino against relic density, LZ, Fermi-LAT and CMB, show its recoil spectrum and annual modulation, scan the (m_chi, delta) plane and plot the combined constraints
---

# Inelastic dark matter tour (all local, < 1 min of compute)

Goal: one call per tool so a new user sees every capability and the
headline numbers for the benchmark the server is built around: a thermal
higgsino (m_chi = 1100 GeV) with an inelastic mass splitting delta = 350 keV,
as an explanation of the LZ 248 keV nuclear-recoil event. Every tool returns
a JSON string. Booleans inside some payloads are serialized as the strings
"True" / "False" - read them as booleans.

## 1. What the server does
`describe_tools()` -> the eight tools, physics references (Lewin & Smith,
Fan & Reece, LZ, Fermi-LAT, Planck) and the observational inputs (LZ event
248 +- 23 keV, Planck Omega h^2 = 0.1200 +- 0.0012, LZ exposure 2.84 t yr).

## 2. Relic density
`compute_relic_density(m_chi_GeV=1100)` -> Omega h^2 = 0.108, freeze-out
x_f = 24.6. `tension_sigma` (9.8) uses Planck's 1% error only;
`consistent_within_theory_err` (True) allows the ~15% semi-analytic
systematic. Quote both.

## 3. All constraints at once
`check_all_constraints(m_chi_GeV=1100, delta_keV=350)` -> N_expected_LZ =
1.97 (one event observed), Fermi-LAT and CMB not excluded (coannihilation is
frozen today, so sigma_v_today ~ 6e-42 cm^3/s), verdict VIABLE.
Contrast `delta_keV=0` (elastic): ~1e7 LZ events and Fermi/CMB excluded.

## 4. Recoil spectrum
`predict_recoil(m_chi_GeV=1100, delta_keV=350)` -> spectrum peaks at
E_R = 315 keV; v_min at 248 keV = 762 km/s, just below v_esc + v_E = 776
km/s (accessible); P(>= 1 event) = 0.86.
`plot_recoil_spectrum(m_chi_GeV=1100, delta_keV=350)` ->
`output/recoil_spectrum.png` (inelastic vs elastic, LZ ROI, efficiency panel).

## 5. Annual modulation
`predict_annual_modulation(m_chi_GeV=1100, delta_keV=350, E_R_keV=248)` ->
peak June 2, trough December 2, modulation fraction 0.985 (near-threshold
inelastic scattering is almost fully modulated); on the LZ event date
(September 1) the rate is 22% of the peak.

## 6. Parameter plane
`scan_mass_splitting()` (500-2000 GeV x 100-500 keV, 15 x 15) ->
`output/scan_idm.npz`; 45 / 225 points pass relic + indirect, 2 also predict
0.3-5 LZ events. `plot_constraint_summary()` (reads
`output/scan_idm.npz`) -> `output/constraint_summary.png`, best fit near
m_chi = 1250 GeV, delta = 357 keV.

## Report
Show both PNGs and the benchmark numbers, and state the caveats from the
`lz-event-inelastic-higgsino` recipe (single event, steep delta dependence,
semi-analytic relic density). Next: that recipe for a full analysis, and
`hpc-dispatch-handoff` for large scans.
