from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def is_windows() -> bool:
    return sys.platform == "win32"


def should_hide_subprocess_window() -> bool:
    if not is_windows():
        return False
    if os.environ.get("MCODE_SUBPROCESS_SHOW_WINDOW", "").strip().lower() in {"1", "true", "yes", "on"}:
        return False
    return True


def subprocess_kwargs(**extra: Any) -> dict[str, Any]:
    """Return kwargs that hide console windows for subprocess calls on Windows."""
    kwargs = dict(extra)
    if not should_hide_subprocess_window():
        return kwargs
    startupinfo = kwargs.pop("startupinfo", None)
    if startupinfo is None:
        startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE
    kwargs["startupinfo"] = startupinfo
    flags = int(kwargs.pop("creationflags", 0))
    kwargs["creationflags"] = flags | subprocess.CREATE_NO_WINDOW
    return kwargs


def default_shell() -> str:
    if is_windows():
        for name in ("pwsh.exe", "powershell.exe"):
            found = shutil.which(name)
            if found:
                return found
        comspec = os.environ.get("ComSpec", "").strip()
        if comspec and Path(comspec).exists():
            return comspec
        return r"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
    return os.environ.get("SHELL", "/bin/zsh")


def shell_invocation(shell_executable: str, command: str) -> list[str]:
    shell_path = Path(shell_executable)
    name = shell_path.name.lower()
    if name in {"powershell.exe", "pwsh.exe"}:
        return [str(shell_path), "-NoProfile", "-NonInteractive", "-Command", command]
    if name == "cmd.exe":
        return [str(shell_path), "/d", "/s", "/c", command]
    if is_windows() and name in {"bash.exe", "sh.exe"}:
        return [str(shell_path), "-lc", command]
    return [str(shell_path), "-lc", command]


def project_venv_python_paths(root: Path) -> tuple[Path, ...]:
    if is_windows():
        return (
            root / ".venv" / "Scripts" / "python.exe",
            root / "venv" / "Scripts" / "python.exe",
            root / "env" / "Scripts" / "python.exe",
        )
    return (
        root / ".venv" / "bin" / "python",
        root / "venv" / "bin" / "python",
        root / "env" / "bin" / "python",
    )


def is_executable_python(path: Path) -> bool:
    if not path.exists() or not path.is_file():
        return False
    if is_windows():
        return path.suffix.lower() in {".exe", ".cmd", ".bat"} or path.name.lower().startswith("python")
    return os.access(path, os.X_OK)


def conda_python_candidates() -> tuple[str, ...]:
    if is_windows():
        home = Path.home()
        return (
            str(home / "anaconda3" / "python.exe"),
            str(home / "miniconda3" / "python.exe"),
            str(home / "AppData" / "Local" / "anaconda3" / "python.exe"),
            str(home / "AppData" / "Local" / "miniconda3" / "python.exe"),
            r"C:\ProgramData\anaconda3\python.exe",
            r"C:\ProgramData\miniconda3\python.exe",
        )
    return (
        "/Applications/anaconda3/bin/python",
        "/Applications/miniconda3/bin/python",
        "/opt/homebrew/anaconda3/bin/python",
        "/opt/homebrew/miniconda3/bin/python",
        "/opt/homebrew/Caskroom/miniconda/base/bin/python",
        str(Path.home() / "anaconda3" / "bin" / "python"),
        str(Path.home() / "miniconda3" / "bin" / "python"),
    )


def default_conda_executable() -> str:
    found = shutil.which("conda")
    if found:
        return found
    if is_windows():
        for candidate in (
            Path.home() / "anaconda3" / "Scripts" / "conda.exe",
            Path.home() / "miniconda3" / "Scripts" / "conda.exe",
            Path(r"C:\ProgramData\anaconda3\Scripts\conda.exe"),
        ):
            if candidate.exists():
                return str(candidate)
        return "conda"
    return "/Applications/anaconda3/bin/conda"
