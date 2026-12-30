"""Smoke and unit tests for reproducible Python examples in code/."""

from pathlib import Path
import py_compile


def test_python_code_files_compile():
    code_dir = Path(__file__).resolve().parent.parent / "code"
    if not code_dir.exists():
        return
    for py_file in sorted(code_dir.rglob("*.py")):
        py_compile.compile(str(py_file), doraise=True)
