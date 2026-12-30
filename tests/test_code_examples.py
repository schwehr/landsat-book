"""Smoke and unit tests for reproducible Python examples in code/."""

from pathlib import Path
import importlib.util
import py_compile
import sys

ROOT = Path(__file__).resolve().parent.parent


def _load_module(rel_path: str, name: str):
    path = ROOT / rel_path
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_python_code_files_compile():
    code_dir = ROOT / "code"
    if not code_dir.exists():
        return
    for py_file in sorted(code_dir.rglob("*.py")):
        py_compile.compile(str(py_file), doraise=True)


def test_ch01_physics_and_orbits():
    mod = _load_module("code/ch01_physics_and_orbits.py", "ch01_physics_and_orbits")
    if hasattr(mod, "solve_sso_inclination"):
        inc_917 = mod.solve_sso_inclination(917.0)
        inc_705 = mod.solve_sso_inclination(705.0)
        inc_653 = mod.solve_sso_inclination(653.0)
        assert 99.0 < inc_917 < 99.2
        assert 98.1 < inc_705 < 98.3
        assert 97.9 < inc_653 < 98.1
    assert (ROOT / "figures" / "fig01_blackbody_windows.png").exists()
    assert (ROOT / "figures" / "fig01_sso_inclination.png").exists()


def test_ch03_policy_figures():
    assert (ROOT / "figures" / "fig03_scene_downloads_policy.png").exists()


def test_ch07_power_propulsion_budget():
    mod = _load_module("code/ch07_power_propulsion_budget.py", "ch07_power_propulsion_budget")
    bol_5yr = mod.solar_array_bol_power(4300.0, years=5.0, annual_degradation=0.0075)
    assert abs(mod.solar_array_eol_power(bol_5yr, years=5.0, annual_degradation=0.0075) - 4300.0) < 1e-6
    ecl_min = mod.max_eclipse_duration_s(705.0, beta_deg=22.0) / 60.0
    assert 33.5 < ecl_min < 34.5
    dod = mod.battery_dod_fraction(1500.0, ecl_min * 60.0, capacity_ah=125.0, bus_voltage_v=28.0)
    assert 0.24 < dod < 0.29
    dv = mod.tsiolkovsky_delta_v(2780.0, 386.0, isp_s=228.0)
    assert 330.0 < dv < 340.0
    assert mod.hohmann_transfer_delta_v(680.0, 705.0) > 10.0
    assert 60.0 < mod.deorbit_perigee_lower_dv(705.0, 450.0) < 75.0
    assert (ROOT / "figures" / "fig07_spacecraft_evolution.png").exists()
