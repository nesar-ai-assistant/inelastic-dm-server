"""Science tests with assertions (test_benchmarks.py / test_cosmology.py are
print-style benchmark scripts; these pin the same benchmarks as pass/fail
checks, plus the MCP tools end to end with small inputs)."""

import json
import os

import pytest

os.environ.setdefault("MPLBACKEND", "Agg")

from tools import idm  # noqa: E402
from tools.cosmology import cmb_constraint, higgsino_indirect, higgsino_relic_density, relic_density, v_earth  # noqa: E402
from tools.nuclear import (  # noqa: E402
    AMU_GEV,
    E_R_peak,
    R_0_total,
    dRdER_inelastic,
    helm_form_factor_squared,
    higgsino_sigma_n,
    sigma_0_SI,
    v_min_inelastic,
)


# ------------------------------------------------------------------ nuclear physics
def test_elastic_si_benchmark_rate():
    """m_chi = 100 GeV, sigma_n = 1e-45 cm^2 on Xe-131: R_0 ~ 1.8e-3 evts/kg/day."""
    R0 = R_0_total(100.0, sigma_0_SI(1e-45, 100.0, 131, 54, f_p_over_f_n=1.0), 131)
    assert 1e-3 < R0 < 3e-3
    r10 = dRdER_inelastic(10.0, 100.0, 0.0, 1e-45, 131, 54, is_higgsino=False)
    r50 = dRdER_inelastic(50.0, 100.0, 0.0, 1e-45, 131, 54, is_higgsino=False)
    assert r10 / r50 > 10  # falling spectrum


def test_higgsino_cross_section():
    assert 6e-39 < higgsino_sigma_n(1000.0) < 9e-39


def test_inelastic_kinematics_reach_the_lz_event():
    m_N = 131 * AMU_GEV
    E_peak = E_R_peak(1100.0, 350.0)
    assert E_peak == pytest.approx(315.1, abs=0.5)
    assert v_min_inelastic(248.0, 1100.0, m_N, 350.0) < 776  # v_esc + v_E


def test_helm_form_factor():
    assert helm_form_factor_squared(0.1, 131) == pytest.approx(1.0, abs=0.01)
    assert helm_form_factor_squared(100.0, 131) < 0.2


# ------------------------------------------------------------------ cosmology
def test_canonical_thermal_relic():
    assert 0.05 < relic_density(100.0, 3.0e-26)["omega_h2"] < 0.25


def test_thermal_higgsino_mass():
    assert 0.08 < higgsino_relic_density(1100)["omega_h2"] < 0.16


def test_inelasticity_suppresses_indirect_and_cmb():
    elastic, inelastic = higgsino_indirect(1100.0, 0.0), higgsino_indirect(1100.0, 350.0)
    assert inelastic["sigma_v_today_cm3_s"] < 1e-6 * elastic["sigma_v_today_cm3_s"]
    assert not inelastic["excluded"]
    assert not cmb_constraint(1100.0, inelastic["sigma_v_today_cm3_s"], "WW")["excluded"]


def test_earth_velocity_peaks_in_june():
    assert v_earth(153) > v_earth(335)
    assert v_earth(153) - v_earth(335) == pytest.approx(30, abs=5)


# ------------------------------------------------------------------ MCP tools
def test_describe_tools():
    d = json.loads(idm.describe_tools())
    assert d["server"] == "inelastic-dm-server" and len(d["tools"]) == 8


def test_relic_and_constraints_tools():
    r = json.loads(idm.compute_relic_density(m_chi_GeV=1100.0))
    assert r["relic_density"]["omega_h2"] == pytest.approx(0.1083, abs=1e-4)
    c = json.loads(idm.check_all_constraints(m_chi_GeV=1100.0, delta_keV=350.0))
    assert c["verdict"]["all_constraints_pass"] is True
    assert c["direct_detection"]["N_expected_LZ"] == pytest.approx(1.965, abs=0.01)


def test_recoil_and_modulation_tools():
    r = json.loads(idm.predict_recoil())
    assert "spectrum" not in r  # arrays stripped from the MCP payload
    assert r["kinematics"]["E_R_peak_keV"] == pytest.approx(315.1, abs=0.5)
    m = json.loads(idm.predict_annual_modulation())
    assert m["modulation"]["peak_day"] == 153 and "daily_rates" not in m


def test_scan_and_plot_tools(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # the scan / plot tools write to ./output
    s = json.loads(idm.scan_mass_splitting(n_points=8))
    assert os.path.isfile(s["scan_file"])
    assert s["results_summary"]["total_points"] == 64
    assert 0 < s["results_summary"]["viable_points"] < 64
    p = json.loads(idm.plot_constraint_summary(scan_file=s["scan_file"]))
    assert os.path.isfile(p["plot_file"]) and p["plot_file"].endswith("constraint_summary.png")
    q = json.loads(idm.plot_recoil_spectrum(m_chi_GeV=1100.0, delta_keV=350.0))
    assert os.path.isfile(q["plot_file"])
