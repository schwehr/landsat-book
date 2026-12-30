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


def test_ch12_qa_pixel_and_wrs2():
    mod = _load_module("code/ch12_qa_pixel_and_wrs2.py", "ch12_qa_pixel_and_wrs2")
    qa = mod.decode_qa_pixel(21824, sensor="L8-9")
    assert qa["clear"] is True
    assert mod.is_clear_pixel(21824, sensor="L8-9") is True
    encoded = mod.encode_qa_pixel(
        clear=True,
        water=False,
        cloud_conf=1,
        shadow_conf=1,
        snow_conf=1,
        cirrus_conf=1,
    )
    assert encoded == 21824
    assert mod.decode_qa_pixel(encoded, sensor="L8-9")["clear"] is True
    rs_l8 = mod.decode_qa_radsat(0b00000010, sensor="L8-9")
    assert rs_l8["any_flag_set"] is True and len(rs_l8["active_flags"]) == 1
    assert any("b2" in f.lower() or "band_2" in f.lower() for f in rs_l8["active_flags"])
    rs_l5 = mod.decode_qa_radsat(0b00000011, sensor="L4-7")
    assert len(rs_l5["active_flags"]) == 2
    for p in range(1, 234):
        assert mod.wrs2_path_for_orbit(mod.wrs2_orbit_in_cycle(p)) == p
    assert abs(mod.wrs2_days_between_paths(1, 2) - (102 * 16 / 233)) < 1e-9
    assert abs(mod.wrs2_days_between_paths(2, 1) - (131 * 16 / 233)) < 1e-9
    pid = mod.parse_landsat_id("LC08_L2SP_044034_20210815_20210824_02_T1")
    eid = mod.parse_landsat_id("LC80440342021227LGN00")
    assert pid.wrs_path == eid.wrs_path == 44
    assert pid.wrs_row == eid.wrs_row == 34
    assert pid.acquisition_date == eid.acquisition_date
    # LSDS-2082 Table 6-4 SR_QA_AEROSOL: valid low aerosol = bit1 (2) | level=1<<6 (64) = 66
    aer = mod.decode_sr_qa_aerosol(66)
    assert aer["valid_aerosol_retrieval"] is True and aer["fill"] is False
    assert aer["aerosol_level"] == 1 and aer["aerosol_level_label"] == "Low"
    aer_water_high = mod.decode_sr_qa_aerosol((3 << 6) | (1 << 5) | (1 << 2))
    assert aer_water_high["water"] is True and aer_water_high["interpolated_aerosol"] is True
    assert aer_water_high["aerosol_level_label"] == "High"


def test_ch13_geolocation_raycast():
    import math
    import numpy as np
    mod = _load_module("code/ch13_geolocation_raycast.py", "ch13_geolocation_raycast")
    q = mod.quat_from_axis_angle(np.array([0.0, 0.0, 1.0]), math.pi / 2.0)
    v_rot = mod.quat_rotate_vector(q, np.array([1.0, 0.0, 0.0]))
    assert np.allclose(v_rot, [0.0, 1.0, 0.0], atol=1e-12)
    q_mid = mod.quat_slerp(np.array([1.0, 0.0, 0.0, 0.0]), q, 0.5)
    assert np.allclose(mod.quat_rotate_vector(q_mid, np.array([1.0, 0.0, 0.0])),
                       [math.sqrt(0.5), math.sqrt(0.5), 0.0], atol=1e-12)
    t_s = np.linspace(0.0, 10.0, 11)
    pos = np.column_stack([t_s**2, 2.0 * t_s, np.full_like(t_s, 705000.0)])
    coeffs, t_min, t_max = mod.fit_legendre_ephemeris(t_s, pos, degree=3)
    assert np.allclose(mod.eval_legendre_ephemeris(5.0, coeffs, t_min, t_max), [25.0, 10.0, 705000.0], atol=1e-9)
    hit, rho = mod.intersect_ray_wgs84(np.array([7083137.0, 0.0, 0.0]), np.array([-1.0, 0.0, 0.0]))
    assert np.allclose(hit, [6378137.0, 0.0, 0.0], atol=1e-6)
    assert abs(rho - 705000.0) < 1e-6
    _, theta_view = mod.view_zenith_from_cross_track(92500.0, 705000.0)
    dr = mod.relief_displacement(3000.0, theta_view)
    assert 435.0 < dr < 440.0
    assert (ROOT / "figures" / "fig13_geolocation_relief_displacement.png").exists()


def test_ch14_cloud_access_examples():
    mod = _load_module("code/ch14_cloud_access_examples.py", "ch14_cloud_access_examples")
    pid = "LC08_L2SP_044034_20210815_20210824_02_T1"
    parsed = mod.parse_c2_product_id(pid)
    assert parsed.wrs_path == 44 and parsed.wrs_row == 34
    prefix = mod.resolve_usgs_s3_prefix(pid)
    assert prefix.startswith("s3://usgs-landsat/collection02/level-2/standard/oli-tirs/2021/044/034/")
    urls = mod.resolve_cog_urls(pid, "SR_B4.TIF")
    assert mod.landsatlook_http_to_s3(urls["https_landsatlook_url"]) == urls["s3_uri"]
    assert mod.s3_to_landsatlook_http(urls["s3_uri"]) == urls["https_landsatlook_url"]
    assert abs(mod.scale_surface_reflectance(14545) - 0.1999875) < 1e-6
    assert abs(mod.scale_surface_temperature_k(44180) - 300.0081236) < 1e-5
    assert mod.qa_pixel_is_clear_l89(21824) is True
    assert mod.qa_pixel_is_clear_l89(22280) is False
    ratio = mod.estimate_cog_transfer_ratio()
    assert ratio["reduction_factor"] > 100.0
    assert (ROOT / "code" / "gee" / "landsat_c2_composite.js").exists()


def test_ch15_indices_and_ccdc():
    import numpy as np
    mod = _load_module("code/ch15_indices_and_ccdc.py", "ch15_indices_and_ccdc")
    nir = np.array([0.42, 0.05])
    red = np.array([0.04, 0.06])
    green = np.array([0.05, 0.12])
    blue = np.array([0.03, 0.08])
    swir1 = np.array([0.15, 0.03])
    swir2 = np.array([0.08, 0.02])
    assert mod.ndvi(nir, red)[0] > 0.8
    assert np.all(np.isfinite(mod.evi(nir, red, blue)))
    assert np.all(np.isfinite(mod.savi(nir, red)))
    assert mod.ndwi(green, nir)[1] > 0.0
    assert mod.mndwi(green, swir1)[1] > 0.0
    assert mod.nbr(nir, swir2)[0] > 0.6
    assert mod.ndsi(green, swir1)[1] > 0.5
    tm_stack = np.vstack([blue, green, red, nir, swir1, swir2])
    tct_tm = mod.tasseled_cap_tm(tm_stack)
    assert {"brightness", "greenness", "wetness"} <= set(tct_tm.keys())
    tct_oli = mod.tasseled_cap_oli(tm_stack)
    assert {"brightness", "greenness", "wetness"} <= set(tct_oli.keys())
    t, y, true_break = mod.make_synthetic_forest_ndvi(seed=42)
    res = mod.detect_change_break(t, y)
    assert abs(res["break_year"] - true_break) < 0.25
    assert (ROOT / "figures" / "fig15_ccdc_change_detection.png").exists()


def test_appA_link_budget_and_ccsds():
    import numpy as np
    mod = _load_module("code/appA_link_budget_and_ccsds.py", "appA_link_budget_and_ccsds")
    g_over_t = mod.g_over_t_db_k(11.3, 8.2005e9, t_sys_k=150.0, aperture_eff=0.60)
    assert 35.5 < g_over_t < 36.0
    sweep = mod.compute_link_budget_sweep(
        np.array([11.3]),
        freq_hz=8.2005e9,
        eirp_dbw=19.42,
        bit_rate_bps=384e6,
        required_ebn0_db=6.0,
        t_sys_k=150.0,
    )
    assert 11.0 < sweep["margin_db"][0] < 12.0
    hdr = mod.encode_space_packet_header(apid=42, seq_count=7, data_field_bytes=100)
    dec = mod.decode_space_packet_header(hdr)
    assert dec.apid == 42 and dec.seq_count == 7 and dec.data_length_minus_1 == 99
    cadu = mod.wrap_cadu_with_asm(b"\xAA" * 16)
    offsets = mod.find_asm_offsets(b"\x00\x01\x02" + cadu, max_bit_errors=0)
    assert offsets == [3]
    assert (ROOT / "figures" / "figA_link_budget_doppler.png").exists()


def test_appB_orbit_propagator():
    mod = _load_module("code/appB_orbit_propagator.py", "appB_orbit_propagator")
    satcat = mod.load_satcat()
    assert len(satcat["records"]) == 8
    tles = mod.parse_tle_file()
    assert len(tles) == 7
    l9 = [r for r in tles if r.norad_id == 49260][0]
    raan_dot, _ = mod.j2_secular_rates(l9.semi_major_axis_km, l9.ecc, l9.inc_deg)
    assert 0.98 < raan_dot < 0.995
    assert (ROOT / "figures" / "figB_orbital_altitudes_history.png").exists()


def test_gcmd_tools_and_snapshot():
    mod = _load_module("scripts/gcmd_tools.py", "gcmd_tools")
    snap_path = ROOT / "data" / "gcmd_used_concepts.json"
    assert snap_path.exists()
    orig_cwd = Path.cwd()
    import os
    try:
        os.chdir(ROOT)
        errs = mod.validate_repo(snap_path)
    finally:
        os.chdir(orig_cwd)
    assert errs == [], f"GCMD validation errors: {errs}"


def test_glossary_links_snapshot():
    mod = _load_module("scripts/glossary_links.py", "glossary_links")
    snap_path = ROOT / "data" / "glossary_links_snapshot.json"
    assert snap_path.exists()
    import os
    orig_cwd = Path.cwd()
    try:
        os.chdir(ROOT)
        errs = mod.validate_glossary_links()
    finally:
        os.chdir(orig_cwd)
    assert errs == [], f"Glossary link validation errors: {errs}"
