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


def test_ch10_radiometric_calibration():
    import math
    mod = _load_module("code/ch10_radiometric_calibration.py", "ch10_radiometric_calibration")
    lut = mod.mss_decompression_lut()
    assert len(lut) == 64
    assert lut[0] == 0 and lut[-1] == 127
    assert all(lut[i] <= lut[i + 1] for i in range(63))
    assert abs(mod.c2_l2_surface_reflectance(20000) - (0.0000275 * 20000 - 0.2)) < 1e-12
    assert math.isnan(mod.c2_l2_surface_reflectance(0))
    assert abs(mod.c2_l2_surface_temperature_k(44178) - (0.00341802 * 44178 + 149.0)) < 1e-9
    k1, k2 = 774.8853, 1321.0789
    rad = mod.brightness_temp_to_radiance(300.0, k1, k2)
    assert abs(mod.toa_radiance_to_brightness_temp_k(rad, k1, k2) - 300.0) < 1e-9
    l_sen = mod.single_channel_rte_sensor_radiance(305.0, 0.97, 0.82, 1.2, 1.9, k1, k2)
    t_inv = mod.single_channel_lst_invert(l_sen, 0.97, 0.82, 1.2, 1.9, k1, k2)
    assert abs(t_inv - 305.0) < 1e-9
    rho_oli = mod.apply_sbaf_linear(0.35, 1.028, -0.0032)
    assert abs(mod.invert_sbaf_linear(rho_oli, 1.028, -0.0032) - 0.35) < 1e-12
    assert (ROOT / "figures" / "fig10_spectral_bands_all_gens.png").exists()
