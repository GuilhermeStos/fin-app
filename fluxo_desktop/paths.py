from __future__ import annotations

import os
import sys
from pathlib import Path

from .constants import APP_DATA_DIRNAME, DATABASE_FILENAME


def project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def resource_path(*parts: str) -> Path:
    if hasattr(sys, "_MEIPASS"):
        base = Path(getattr(sys, "_MEIPASS"))
    else:
        base = project_root()
    return base.joinpath(*parts)


def app_data_dir() -> Path:
    appdata = os.getenv("APPDATA")
    if appdata:
        path = Path(appdata) / APP_DATA_DIRNAME
    else:
        path = Path.home() / ".fluxo602020"
    path.mkdir(parents=True, exist_ok=True)
    return path


def database_path() -> Path:
    return app_data_dir() / DATABASE_FILENAME

