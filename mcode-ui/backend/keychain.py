from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


SERVICE = "local.mcode.app"
ACCOUNT = "DEEPSEEK_API_KEY"


def _secrets_path() -> Path:
    configured = os.environ.get("MCODE_APP_DATA_DIR", "").strip()
    if configured:
        base = Path(configured).expanduser()
    else:
        local = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA") or str(Path.home())
        base = Path(local) / "Mcode"
    return base / "secrets" / ACCOUNT


def available() -> bool:
    if sys.platform == "win32":
        return True
    return _run(["/usr/bin/security", "help"]).returncode == 0


def read_api_key() -> str:
    if sys.platform == "win32":
        path = _secrets_path()
        if not path.exists():
            return ""
        return path.read_text(encoding="utf-8").strip()
    result = _run(["/usr/bin/security", "find-generic-password", "-s", SERVICE, "-a", ACCOUNT, "-w"])
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def write_api_key(value: str) -> None:
    if sys.platform == "win32":
        path = _secrets_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value.strip(), encoding="utf-8")
        try:
            path.chmod(0o600)
        except OSError:
            pass
        return
    delete_api_key()
    result = _run(
        [
            "/usr/bin/security",
            "add-generic-password",
            "-U",
            "-s",
            SERVICE,
            "-a",
            ACCOUNT,
            "-w",
            value,
        ]
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "failed to write API key to Keychain")


def delete_api_key() -> None:
    if sys.platform == "win32":
        path = _secrets_path()
        if path.exists():
            path.unlink()
        return
    _run(["/usr/bin/security", "delete-generic-password", "-s", SERVICE, "-a", ACCOUNT])


def _run(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
