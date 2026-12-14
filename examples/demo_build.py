"""Builds a runnable multilingual MedStory demo bundle into dist/demo/."""

import importlib.util
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parent.parent
_DEMO_MOD_PATH = _REPO_ROOT / "tests" / "test_readability_and_compiler.py"
_SPEC = importlib.util.spec_from_file_location("medstory_demo_source", _DEMO_MOD_PATH)
assert _SPEC and _SPEC.loader, f"Cannot load {_DEMO_MOD_PATH}"
_MOD = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MOD)

if __name__ == "__main__":
    out = Path("dist/demo")
    out.mkdir(parents=True, exist_ok=True)
    _MOD.test_end_to_end_v03_wave2_compile(out)
    print(f"MedStory golden demo built at: {out.resolve() / 'index.html'}")
