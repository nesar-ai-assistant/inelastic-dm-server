---
name: lz-event-inelastic-higgsino
description: Test whether an inelastic WIMP (default the thermal higgsino) explains the LZ 248 keV nuclear-recoil event - relic density vs Planck, expected LZ events vs mass splitting, Fermi-LAT and CMB, the allowed (m_chi, delta) window, recoil spectrum and annual-modulation signature, with the caveats to report
---

# LZ 248 keV event as inelastic dark matter

Question: does a WIMP that must up-scatter into a state delta keV heavier
explain one LZ nuclear recoil at 248 +- 23 keV while matching the relic
density and evading indirect detection? Units: m_chi in GeV, delta and
recoil energies in keV. Payload booleans may arrive as "True" / "False"
strings.

## 1. Fix the mass with the relic density
`compute_relic_density(m_chi_GeV=m)` for m in 1000, 1100, 1200 (higgsino
annihilation built in). Expect Omega h^2 = 0.090 / 0.108 / 0.129; only
~1.0-1.2 TeV is `consistent_within_theory_err`. For a non-higgsino WIMP pass
`is_higgsino=false` and `sigma_v_cm3_s` (0 means 3e-26).

## 2. Find the splitting window (the decisive step)
`check_all_constraints(m_chi_GeV=1100, delta_keV=d)` for several d. The
expected LZ count is extremely steep in delta because only the fastest halo
particles can up-scatter: at 1100 GeV, d = 300 -> ~745 events, 350 -> 1.97,
400 -> 0.00. Bracket the d range with 0.3 < `N_expected_LZ` < 5. Do NOT rely
on `verdict.all_constraints_pass` alone: it covers relic + Fermi-LAT + CMB,
not the LZ count; combine it with `direct_detection.consistent_with_1_event`.

## 3. Map the plane
`scan_mass_splitting(m_chi_min=900, m_chi_max=1500, delta_min=300,
delta_max=420, n_points=25)` (zoomed on the window; default range is
500-2000 GeV x 100-500 keV) then `plot_constraint_summary()` - it reads
`output/scan_idm.npz` written by the scan. Report `viable_points`,
`best_fit_region` and the `best_fit` (m_chi, delta) from the plot result.
Each new scan overwrites `output/scan_idm.npz`.

## 4. Signatures that test the hypothesis
- `predict_recoil(m_chi_GeV, delta_keV)`: E_R_peak (315 keV for 1100/350),
  v_min at 248 keV vs v_esc + v_E = 776 km/s (`lz_event_accessible`), and
  the Poisson probability of >= 1 event. `plot_recoil_spectrum` draws it
  against the elastic case.
- `predict_annual_modulation(m_chi_GeV, delta_keV, E_R_keV=248)`: near
  threshold the modulation fraction is ~1 (peak early June); give
  `lz_event_check.fraction_of_peak` for the September 1 event date.

## Caveats you must state
- One event: any rate within a factor of a few of 1 is "consistent";
  the steep delta dependence means the preferred delta window is narrow and
  shifts with the halo model (SHM: v_0 = 220, v_esc = 544, v_E = 232 km/s).
- Relic density is semi-analytic freeze-out (~15% theory error);
  `tension_sigma` vs Planck's 1% error is large even when the theory-error
  check passes.
- Higgsino sigma_n and annihilation channels are fixed by the model unless
  `is_higgsino=false`; elastic (delta = 0) higgsinos are excluded by LZ
  rates of ~1e7 and by Fermi-LAT / CMB.
- Indirect limits are tabulated Fermi-LAT dSph WW limits and a Planck
  p_ann bound; no astrophysical J-factor uncertainty is propagated.
