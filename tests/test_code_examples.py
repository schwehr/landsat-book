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
