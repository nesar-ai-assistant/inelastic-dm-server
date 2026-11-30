---
name: hpc-dispatch-handoff
description: Run this server's kernels (idm.kernels.scan_mass_splitting for dense (m_chi, delta) scans, idm.kernels.recoil_spectrum, idm.kernels.annual_modulation, plus relic_density and check_constraints) on ALCF Polaris or NERSC Perlmutter through the hep-genesis IRI engine - client-side pack export (hosted) or server-side set_dispatch (own machine)
---

# HPC dispatch handoff

This server holds NO facility credentials, project, workdir or environment
settings. All facility access goes through IRI (job submission) and Globus /
the IRI filesystem API (staging) via the hep-genesis engine; nothing here
writes batch scripts or opens SSH sessions. Tool names `set_dispatch`,
`get_dispatch`, `auth_status`, `export_dispatch_pack` are a cross-server
convention matched by the hep-genesis harness.

## Is it worth it?
Locally a 15 x 15 scan takes well under a second and a recoil spectrum a few
seconds. Dispatch for facility campaigns: dense scans (n_points of 100+ per
axis, i.e. 1e4+ rate integrals), many halo / model variations in parallel,
or runs that must sit next to other facility jobs. Each job costs minutes of
staging and queueing.

## Kernels in this server
| kernel | backs the tool | dispatched server-side | duration_hint_s |
|---|---|---|---|
| `idm.kernels.scan_mass_splitting` | `scan_mass_splitting` | yes | 900 |
| `idm.kernels.recoil_spectrum` | `predict_recoil` | yes | 300 |
| `idm.kernels.annual_modulation` | `predict_annual_modulation` | yes | 300 |
| `idm.kernels.relic_density` | `compute_relic_density` | no (instant) | 300 |
| `idm.kernels.check_constraints` | `check_all_constraints` | no (instant) | 300 |

Args (JSON), e.g. scan: `{"m_chi_min": 500, "m_chi_max": 2000, "n_m": 100,
"delta_min": 100, "delta_max": 500, "n_d": 100, "is_higgsino": true}` ->
`m_chi`, `delta` and the [n_d][n_m] lists `M`, `D`, `N_lz`, `omega`,
`viable` (the same arrays the local scan saves to `scan_idm.npz`). Recoil:
`{"m_chi_GeV": 1100, "delta_keV": 350, "sigma_n_cm2": null, "is_higgsino":
true, "E_min": 10, "E_max": 350, "n_points": 200}` -> kinematics, expected
events and the full spectrum arrays. pip_deps: numpy, scipy, pydantic (the
family package is imported on the node). Kernels return the same numbers as
the local tools (unit-tested).

## Client-side (hosted servers - recommended)
1. `export_dispatch_pack` -> the client saves `files` locally (do NOT echo
   their contents) and reads `kernels`: each has `function`, `args_shape`,
   `pip_deps`, `duration_hint_s`, `returns`.
2. On the client's facility server call
   `run_pack_kernel(pack=<saved>/tools, function="idm.kernels.scan_mass_splitting",
   args={...}, pip_deps=["numpy","scipy","pydantic"], duration>=900,
   artifact_dir=<run dir>)`.
3. Several scans (e.g. halo variations): one job each with `wait=False`, then
   `find_dispatched_jobs` / `collect_dispatched_job(record=...)`.
4. To plot a returned scan, save its arrays with `numpy.savez` under the
   same keys and pass the file to `plot_constraint_summary(scan_file=...)`.

## Server-side (server runs on the user's own machine)
1. `auth_status` -> IRI + transfer tokens must be "available".
2. `set_dispatch("perlmutter" | "polaris")`. `scan_mass_splitting`,
   `predict_recoil` and `predict_annual_modulation` now run their kernel as
   one facility job; the scan still writes `output/scan_idm.npz` locally, so
   `plot_constraint_summary` works unchanged. Every other tool stays local.
   `set_dispatch("local")` to undo.
3. Never blind-retry a failed dispatch: surface the error. A walltime
   rejection may be resubmitted ONCE with a shorter duration.
