"""Inelastic dark matter tools exposed over MCP.

Thin wrappers over tools/idm_tools.py (which combines tools/nuclear.py and
tools/cosmology.py). Names, arguments and the JSON-string results are the
server's original interface and are kept as is. Units: m_chi in GeV,
delta and recoil energies in keV, sigma_n in cm^2, sigma_v in cm^3/s.

The scan, the recoil spectrum and the annual modulation are dispatchable:
with an HPC site set (mcp_server.dispatch.set_dispatch) they run the
matching kernel in tools/idm/kernels.py on the facility.
"""

from __future__ import annotations

import json

from pydantic import validate_call

from ..idm_tools import (
    check_all_constraints_tool,
    compute_relic_density_tool,
    describe_idm_tools,
    plot_constraint_summary_tool,
    plot_recoil_spectrum_tool,
    predict_annual_modulation_tool,
    predict_recoil_spectrum,
    scan_mass_splitting_tool,
)

__all__ = [
    "describe_tools",
    "predict_recoil",
    "compute_relic_density",
    "check_all_constraints",
    "scan_mass_splitting",
    "predict_annual_modulation",
    "plot_recoil_spectrum",
    "plot_constraint_summary",
]

_PIP = ["numpy", "scipy", "pydantic"]  # pydantic: the family __init__ is imported on the node

DISPATCH_KERNELS = {
    "scan_mass_splitting": {
        "function": "idm.kernels.scan_mass_splitting",
        "args_shape": "{'m_chi_min': float, 'm_chi_max': float, 'n_m': int, 'delta_min': float, "
                      "'delta_max': float, 'n_d': int, 'is_higgsino': bool}",
        "pip_deps": _PIP,
        "duration_hint_s": 900,
        "returns": "m_chi [n_m], delta [n_d]; M, D, N_lz, omega, viable as [n_d][n_m] nested lists",
    },
    "predict_recoil": {
        "function": "idm.kernels.recoil_spectrum",
        "args_shape": "{'m_chi_GeV': float, 'delta_keV': float, 'sigma_n_cm2': float|None (None/0 = higgsino "
                      "value), 'is_higgsino': bool, 'E_min': float, 'E_max': float, 'n_points': int}",
        "pip_deps": _PIP,
        "duration_hint_s": 300,
        "returns": "parameters, kinematics, expected_events, spectrum {E_R_keV, dRdER_inelastic, dRdER_elastic, "
                   "lz_efficiency}, interpretation",
    },
    "predict_annual_modulation": {
        "function": "idm.kernels.annual_modulation",
        "args_shape": "{'m_chi_GeV': float, 'delta_keV': float, 'sigma_n_cm2': float|None, 'is_higgsino': bool, "
                      "'E_R_keV': float}",
        "pip_deps": _PIP,
        "duration_hint_s": 300,
        "returns": "parameters, modulation {peak_day, trough_day, modulation_fraction, ...}, lz_event_check, "
                   "daily_rates {days, dRdER}, interpretation",
    },
    "compute_relic_density": {
        "function": "idm.kernels.relic_density",
        "args_shape": "{'m_chi_GeV': float, 'is_higgsino': bool, 'sigma_v_cm3_s': float|None}",
        "pip_deps": _PIP,
        "duration_hint_s": 300,
        "returns": "parameters, relic_density {omega_h2, tension_sigma, consistent_within_theory_err}, freeze_out",
    },
    "check_all_constraints": {
        "function": "idm.kernels.check_constraints",
        "args_shape": "{'m_chi_GeV': float, 'delta_keV': float, 'sigma_n_cm2': float|None, 'is_higgsino': bool}",
        "pip_deps": _PIP,
        "duration_hint_s": 300,
        "returns": "relic_density, direct_detection, indirect_detection, cmb_energy_injection, verdict",
    },
}


def _remote():
    from mcp_server.dispatch import remote_site, run_kernel  # lazy: server-only
    return remote_site(), run_kernel


def _dispatch(run_kernel, tool: str, args: dict) -> dict:
    k = DISPATCH_KERNELS[tool]
    return run_kernel(k["function"], args, pip_deps=k["pip_deps"], duration=k["duration_hint_s"])["result"]


@validate_call
def describe_tools() -> str:
    """Describe this server's capabilities, the physics, and the observational data it uses. Call this first."""
    return json.dumps(describe_idm_tools(), indent=2, default=str)


@validate_call
def predict_recoil(
    m_chi_GeV: float = 1100.0,
    delta_keV: float = 350.0,
    sigma_n_cm2: float = 0.0,
    is_higgsino: bool = True,
) -> str:
    """Predict the differential recoil spectrum for (in)elastic DM on xenon.

    Parameters:
        m_chi_GeV: WIMP mass [GeV] (default: 1100 for thermal higgsino)
        delta_keV: Mass splitting [keV] (default: 350, set 0 for elastic)
        sigma_n_cm2: Per-nucleon cross section [cm^2] (0 = auto for higgsino)
        is_higgsino: If true, use Z-exchange couplings and auto sigma_n
    """
    sig = sigma_n_cm2 if sigma_n_cm2 > 0 else None
    site, run_kernel = _remote()
    if site:
        result = _dispatch(run_kernel, "predict_recoil", {"m_chi_GeV": m_chi_GeV, "delta_keV": delta_keV,
                                                          "sigma_n_cm2": sig, "is_higgsino": is_higgsino})
    else:
        result = predict_recoil_spectrum(m_chi_GeV, delta_keV, sig, is_higgsino)
    # Remove the large array data from JSON response (keep it compact)
    result.pop("spectrum", None)
    return json.dumps(result, indent=2, default=str)


@validate_call
def compute_relic_density(
    m_chi_GeV: float = 1100.0,
    is_higgsino: bool = True,
    sigma_v_cm3_s: float = 0.0,
) -> str:
    """Compute thermal relic density and compare to Planck measurement.

    Parameters:
        m_chi_GeV: DM mass [GeV]
        is_higgsino: If true, use higgsino annihilation channels
        sigma_v_cm3_s: Annihilation cross section [cm^3/s] (0 = auto)
    """
    sv = sigma_v_cm3_s if sigma_v_cm3_s > 0 else None
    return json.dumps(compute_relic_density_tool(m_chi_GeV, is_higgsino, sv),
                      indent=2, default=str)


@validate_call
def check_all_constraints(
    m_chi_GeV: float = 1100.0,
    delta_keV: float = 350.0,
    is_higgsino: bool = True,
) -> str:
    """Run all constraints simultaneously: relic density + LZ + Fermi-LAT + Planck CMB.

    Parameters:
        m_chi_GeV: DM mass [GeV]
        delta_keV: Mass splitting [keV]
        is_higgsino: If true, use higgsino model
    """
    return json.dumps(check_all_constraints_tool(m_chi_GeV, delta_keV,
                      is_higgsino=is_higgsino), indent=2, default=str)


@validate_call
def scan_mass_splitting(
    m_chi_min: float = 500.0,
    m_chi_max: float = 2000.0,
    delta_min: float = 100.0,
    delta_max: float = 500.0,
    n_points: int = 15,
) -> str:
    """Scan the (m_chi, delta) parameter plane checking all constraints.

    Parameters:
        m_chi_min/max: WIMP mass range [GeV]
        delta_min/max: Mass splitting range [keV]
        n_points: Grid points per axis (n_points x n_points grid)
    """
    site, run_kernel = _remote()
    grid = None
    if site:
        grid = _dispatch(run_kernel, "scan_mass_splitting", {
            "m_chi_min": m_chi_min, "m_chi_max": m_chi_max, "n_m": n_points,
            "delta_min": delta_min, "delta_max": delta_max, "n_d": n_points, "is_higgsino": True})
    return json.dumps(scan_mass_splitting_tool(
        m_chi_min, m_chi_max, n_points,
        delta_min, delta_max, n_points,
        grid=grid,
    ), indent=2, default=str)


@validate_call
def predict_annual_modulation(
    m_chi_GeV: float = 1100.0,
    delta_keV: float = 350.0,
    E_R_keV: float = 248.0,
) -> str:
    """Predict annual modulation signal for inelastic DM at a given recoil energy.

    Parameters:
        m_chi_GeV: WIMP mass [GeV]
        delta_keV: Mass splitting [keV]
        E_R_keV: Recoil energy [keV] (default: 248 for LZ event)
    """
    site, run_kernel = _remote()
    if site:
        result = _dispatch(run_kernel, "predict_annual_modulation",
                           {"m_chi_GeV": m_chi_GeV, "delta_keV": delta_keV, "E_R_keV": E_R_keV})
    else:
        result = predict_annual_modulation_tool(m_chi_GeV, delta_keV, E_R_keV=E_R_keV)
    result.pop("daily_rates", None)
    return json.dumps(result, indent=2, default=str)


@validate_call
def plot_recoil_spectrum(
    m_chi_GeV: float = 1100.0,
    delta_keV: float = 350.0,
) -> str:
    """Generate a recoil spectrum plot comparing inelastic vs elastic. Returns PNG path.

    Parameters:
        m_chi_GeV: WIMP mass [GeV]
        delta_keV: Mass splitting [keV]
    """
    return json.dumps(plot_recoil_spectrum_tool(m_chi_GeV, delta_keV),
                      indent=2, default=str)


@validate_call
def plot_constraint_summary(scan_file: str = "output/scan_idm.npz") -> str:
    """Plot the combined constraint summary from a parameter space scan. Returns PNG path.

    Call scan_mass_splitting first to generate the scan data.
    """
    return json.dumps(plot_constraint_summary_tool(scan_file),
                      indent=2, default=str)


# Dispatchable compute: serialized + heartbeated by the server wrapper.
for _fn in (predict_recoil, scan_mass_splitting, predict_annual_modulation):
    _fn.weight = "heavy"
del _fn
