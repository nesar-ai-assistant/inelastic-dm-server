"""HPC dispatch: the export_dispatch_pack handoff and the idm kernels.

The pack must be stageable by any hep-genesis client that receives it
(sanitized relative paths, engine size caps, a manifest naming kernel entry
points and node-side pip requirements), and every kernel must give the same
numbers as the local tool path.
"""

import json
import subprocess
import sys

import numpy as np
import pytest

from mcp_server.dispatch import _PACK_MAX_BYTES, _PACK_MAX_FILES, export_dispatch_pack
from tools import idm
from tools.idm import DISPATCH_KERNELS, kernels
from tools.idm_tools import compute_relic_density_tool, predict_annual_modulation_tool, scan_mass_splitting_grid


def test_pack_shape_and_caps():
    pack = export_dispatch_pack()["dispatch_pack"]
    assert pack["name"] == "tools"
    assert pack["server"] == "inelastic-dm-server"
    assert 0 < pack["file_count"] <= _PACK_MAX_FILES
    assert 0 < pack["bytes"] <= _PACK_MAX_BYTES
    assert pack["file_count"] == len(pack["files"])
    json.dumps(pack)  # serializable as one JSON tool result


def test_paths_are_safe_and_rooted():
    files = export_dispatch_pack()["dispatch_pack"]["files"]
    for rel in files:
        assert rel.startswith("tools/"), rel
        assert not rel.startswith("/"), rel
        parts = rel.split("/")
        assert all(p and p != ".." and not p.startswith(".") for p in parts), rel
        assert "__pycache__" not in rel, rel
    for rel in ("tools/__init__.py", "tools/idm_tools.py", "tools/nuclear.py", "tools/cosmology.py",
                "tools/idm/__init__.py", "tools/idm/kernels.py"):
        assert rel in files, rel


def test_manifest_matches_kernels():
    pack_kernels = export_dispatch_pack()["dispatch_pack"]["kernels"]
    assert pack_kernels == DISPATCH_KERNELS
    # the five kernels of the original dispatch branch are all still offered
    assert set(pack_kernels) == {"scan_mass_splitting", "predict_recoil", "predict_annual_modulation",
                                 "compute_relic_density", "check_all_constraints"}
    assert set(pack_kernels) <= set(idm.__all__)
    for key, k in pack_kernels.items():
        assert k["function"].startswith("idm.kernels."), key
        assert {"numpy", "scipy"} <= set(k["pip_deps"]), key
        assert callable(getattr(kernels, k["function"].rsplit(".", 1)[1])), key


def test_scan_kernel_matches_local_grid():
    res = kernels.scan_mass_splitting(800, 1400, 4, 200, 400, 3)
    json.dumps(res)
    ref = scan_mass_splitting_grid(800, 1400, 4, 200, 400, 3)
    for key, arr in ref.items():
        np.testing.assert_array_equal(np.asarray(res[key]), arr)
    assert np.asarray(res["N_lz"]).shape == (3, 4)


def test_small_kernels_are_json_safe_and_match():
    rel = kernels.relic_density(1100.0)
    assert json.dumps(rel)
    assert rel["relic_density"]["omega_h2"] == compute_relic_density_tool(1100.0)["relic_density"]["omega_h2"]
    assert isinstance(rel["relic_density"]["consistent_within_theory_err"], bool)
    mod = kernels.annual_modulation(1100.0, 350.0)
    assert mod["modulation"] == predict_annual_modulation_tool(1100.0, 350.0)["modulation"]
    con = kernels.check_constraints(1100.0, 350.0)
    assert con["verdict"]["all_constraints_pass"] is True
    rec = kernels.recoil_spectrum(1100.0, 350.0, n_points=20)
    assert len(rec["spectrum"]["E_R_keV"]) == 20 and json.dumps(rec)


def test_scan_tool_uses_kernel_result_when_dispatched(tmp_path, monkeypatch):
    """With a remote site set, scan_mass_splitting routes through run_kernel
    and writes the same NPZ it writes locally (engine replaced by the kernel)."""
    import mcp_server.dispatch as dispatch

    monkeypatch.chdir(tmp_path)
    local = json.loads(idm.scan_mass_splitting(800, 1400, 200, 400, 4))
    local_npz = dict(np.load(local["scan_file"]))
    calls = []

    def fake_run_kernel(function, args, pip_deps=None, duration=600, **kw):
        calls.append(function)
        fn = getattr(kernels, function.rsplit(".", 1)[1])
        return {"status": "success", "result": json.loads(json.dumps(fn(**args))), "host": "fake-node"}

    monkeypatch.setitem(dispatch._state, "site", "polaris")
    monkeypatch.setattr(dispatch, "run_kernel", fake_run_kernel)
    remote = json.loads(idm.scan_mass_splitting(800, 1400, 200, 400, 4))
    assert calls == ["idm.kernels.scan_mass_splitting"]
    assert remote == local
    for key, arr in np.load(remote["scan_file"]).items():
        np.testing.assert_array_equal(arr, local_npz[key])


def test_kernel_imports_from_a_bare_pack(tmp_path):
    """On a node the pack is imported as the package ``tools`` from the job dir
    (hep-genesis runner: ``from tools.idm.kernels import <fn>``)."""
    for rel, text in export_dispatch_pack()["dispatch_pack"]["files"].items():
        dest = tmp_path / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text)
    code = ("import json, sys; sys.path.insert(0, '.'); "
            "from tools.idm.kernels import relic_density; "
            "print(json.dumps(relic_density(1100.0)['relic_density']['omega_h2']))")
    out = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, check=True)
    assert float(out.stdout.strip()) == pytest.approx(0.1083, abs=1e-4)
