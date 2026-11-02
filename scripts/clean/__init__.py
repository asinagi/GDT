# scripts/clean package
import importlib.util
from pathlib import Path

_HERE = Path(__file__).parent


def load(stem: str):
    """숫자로 시작하는 단계 스크립트(01_clean_tourapi 등)를 모듈로 불러온다."""
    spec = importlib.util.spec_from_file_location(stem, _HERE / f"{stem}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
