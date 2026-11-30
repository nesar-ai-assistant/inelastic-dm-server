"""Dispatchable compute kernels (pure functions: JSON-safe args -> JSON-safe dict).

Each kernel wraps the science function the local tool calls (tools/idm_tools.py,
built on tools/nuclear.py and tools/cosmology.py - numpy/scipy only), so a
dispatched run and a local run give the same numbers. On an HPC node the pack
is imported as the package ``tools`` (hep-genesis runner:
``from tools.idm.kernels import <fn>``). Never imports pydantic, matplotlib or
mcp itself.
"""

from __future__ import annotations

import numpy as np

from .. import idm_tools


def jsonable(obj):
    """Recursively turn numpy arrays / scalars / bools into plain python."""
    if isinstance(obj, dict):
        return {k: jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.generic):
        return obj.item()
    return obj


def _sigma(x):
    """0 / None -> None (automatic higgsino value), matching the MCP tools."""
    return float(x) if x else None


def scan_mass_splitting(m_chi_min: float = 500.0, m_chi_max: float = 2000.0, n_m: int = 15,
                        delta_min: float = 100.0, delta_max: float = 500.0, n_d: int = 15,
                        is_higgsino: bool = True) -> dict:
    """(m_chi, delta) grid: m_chi [n_m], delta [n_d]; M, D, N_lz, omega, viable as [n_d][n_m] lists."""
    grid = idm_tools.scan_mass_splitting_grid(float(m_chi_min), float(m_chi_max), int(n_m),
                                              float(delta_min), float(delta_max), int(n_d), bool(is_higgsino))
    return jsonable(grid)


def recoil_spectrum(m_chi_GeV: float = 1100.0, delta_keV: float = 350.0, sigma_n_cm2: float | None = None,
                    is_higgsino: bool = True, E_min: float = 10.0, E_max: float = 350.0,
                    n_points: int = 200) -> dict:
    """predict_recoil_spectrum: kinematics, expected LZ events and the full spectrum arrays."""
    return jsonable(idm_tools.predict_recoil_spectrum(float(m_chi_GeV), float(delta_keV), _sigma(sigma_n_cm2),
                                                      bool(is_higgsino), float(E_min), float(E_max),
                                                      int(n_points)))


def annual_modulation(m_chi_GeV: float = 1100.0, delta_keV: float = 350.0, sigma_n_cm2: float | None = None,
                      is_higgsino: bool = True, E_R_keV: float = 248.0) -> dict:
    """predict_annual_modulation_tool: peak / trough days, modulation fraction, daily rates."""
    return jsonable(idm_tools.predict_annual_modulation_tool(float(m_chi_GeV), float(delta_keV),
                                                             _sigma(sigma_n_cm2), bool(is_higgsino),
                                                             E_R_keV=float(E_R_keV)))


def relic_density(m_chi_GeV: float = 1100.0, is_higgsino: bool = True,
                  sigma_v_cm3_s: float | None = None) -> dict:
    """compute_relic_density_tool: freeze-out Omega h^2 vs Planck."""
    return jsonable(idm_tools.compute_relic_density_tool(float(m_chi_GeV), bool(is_higgsino),
                                                         _sigma(sigma_v_cm3_s)))


def check_constraints(m_chi_GeV: float = 1100.0, delta_keV: float = 350.0, sigma_n_cm2: float | None = None,
                      is_higgsino: bool = True) -> dict:
    """check_all_constraints_tool: relic + LZ + Fermi-LAT + CMB verdict."""
    return jsonable(idm_tools.check_all_constraints_tool(float(m_chi_GeV), float(delta_keV),
                                                         _sigma(sigma_n_cm2), bool(is_higgsino)))
