"""The project's settings (studio.toml) and folders."""
import tomllib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=1)
def settings() -> dict:
    return tomllib.loads((ROOT / "studio.toml").read_text())


def path(key: str) -> Path:
    """a folder of [paths] in studio.toml, absolute"""
    p = Path(settings()["paths"][key])
    return p if p.is_absolute() else ROOT / p


def backends() -> dict[str, dict]:
    return settings().get("backends", {})


def python() -> str:
    """the interpreter of the project's environment (.venv), for the conversion scripts"""
    p = ROOT / ".venv" / "bin" / "python"
    return str(p if p.exists() else "python3")
