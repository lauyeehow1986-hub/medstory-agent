"""Builds a runnable v0.3 multilingual Wave 2 MedStory demo bundle into dist/demo/."""
from pathlib import Path

from tests.test_readability_and_compiler import test_end_to_end_v03_wave2_compile

if __name__ == "__main__":
    out = Path("dist/demo")
    out.mkdir(parents=True, exist_ok=True)
    test_end_to_end_v03_wave2_compile(out)
    print(f"MedStory v0.3 golden demo built at: {out.resolve() / 'index.html'}")
