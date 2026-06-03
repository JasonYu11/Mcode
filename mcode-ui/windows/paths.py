from __future__ import annotations

import os
import sys
from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def bundle_root() -> Path:
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS"))
    return repo_root()


def backend_dir() -> Path:
    if is_frozen():
        return bundle_root() / "backend"
    return repo_root() / "mcode-ui" / "backend"


def frontend_dist_dir() -> Path:
    configured = os.environ.get("MCODE_FRONTEND_DIST", "").strip()
    if configured:
        return Path(configured).expanduser().resolve(strict=False)
    if is_frozen():
        return bundle_root() / "frontend-dist"
    return repo_root() / "mcode-ui" / "frontend" / "dist"


def runtime_root() -> Path:
    if is_frozen():
        return bundle_root()
    return repo_root()


def app_data_dir() -> Path:
    configured = os.environ.get("MCODE_APP_DATA_DIR", "").strip()
    if configured:
        path = Path(configured).expanduser()
    else:
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home())
        path = Path(base) / "Mcode"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    path = app_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def configure_runtime_env() -> None:
    root = runtime_root()
    if is_frozen():
        os.environ["MCODE_SUBPROCESS_HIDE_WINDOW"] = "1"
    os.environ["MCODE_RUNTIME_ROOT"] = str(root)
    os.environ["MCODE_FRONTEND_DIST"] = str(frontend_dist_dir())
    os.environ["MCODE_APP_DATA_DIR"] = str(app_data_dir())

    pythonpath = os.environ.get("PYTHONPATH", "")
    entries = [str(root), str(backend_dir())]
    for item in pythonpath.split(os.pathsep):
        if item and item not in entries:
            entries.append(item)
    os.environ["PYTHONPATH"] = os.pathsep.join(entries)

    for entry in entries:
        if entry not in sys.path:
            sys.path.insert(0, entry)
