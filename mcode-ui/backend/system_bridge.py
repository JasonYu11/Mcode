from __future__ import annotations

import os
import platform
import subprocess
from pathlib import Path
from typing import Any

from mini_agent_lab.platform_util import subprocess_kwargs


def pick_folder() -> dict[str, Any]:
    system = platform.system()
    if system == "Darwin":
        script = 'POSIX path of (choose folder with prompt "选择 Mcode 项目文件夹")'
        result = subprocess.run(
            ["osascript", "-e", script],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=120,
        )
        if result.returncode != 0:
            reason = result.stderr.strip() or "folder selection cancelled"
            return {"cancelled": True, "reason": reason}
        root = Path(result.stdout.strip()).expanduser().resolve(strict=False)
        if not root.exists() or not root.is_dir():
            return {"cancelled": True, "reason": f"selected path is not a directory: {root}"}
        return {"cancelled": False, "root_path": str(root), "name": root.name}

    if system == "Windows":
        try:
            import tkinter as tk
            from tkinter import filedialog
        except ImportError as exc:
            return {"cancelled": True, "reason": f"folder picker unavailable: {exc}"}
        root_widget = tk.Tk()
        root_widget.withdraw()
        root_widget.attributes("-topmost", True)
        selected = filedialog.askdirectory(title="选择 Mcode 项目文件夹")
        root_widget.destroy()
        if not selected:
            return {"cancelled": True, "reason": "folder selection cancelled"}
        folder = Path(selected).expanduser().resolve(strict=False)
        if not folder.exists() or not folder.is_dir():
            return {"cancelled": True, "reason": f"selected path is not a directory: {folder}"}
        return {"cancelled": False, "root_path": str(folder), "name": folder.name}

    return {"cancelled": True, "reason": "folder picker is only implemented for macOS and Windows"}


def open_file(path: Path, app_name: str = "cursor") -> dict[str, Any]:
    target = path.expanduser().resolve(strict=False)
    if not target.exists():
        return {"ok": False, "reason": f"file does not exist: {target}"}
    app = (app_name or "cursor").strip().lower()
    system = platform.system()
    if system == "Darwin":
        if app == "cursor":
            command = ["open", "-a", "Cursor", str(target)]
        elif app in {"vscode", "vs code", "visual studio code"}:
            command = ["open", "-a", "Visual Studio Code", str(target)]
        elif app in {"finder", "reveal"}:
            command = ["open", "-R", str(target)]
        elif app in {"system", "default"}:
            command = ["open", str(target)]
        else:
            command = ["open", "-a", app_name, str(target)]
    elif system == "Windows":
        if app == "cursor":
            command = ["cursor", str(target)]
        elif app in {"vscode", "vs code", "visual studio code"}:
            command = ["code", str(target)]
        elif app in {"explorer", "reveal", "finder"}:
            command = ["explorer", "/select,", str(target)]
        else:
            os.startfile(str(target))
            return {"ok": True, "command": ["startfile", str(target)], "reason": ""}
    else:
        command = ["xdg-open", str(target)]
    result = subprocess.run(
        command, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, **subprocess_kwargs()
    )
    return {
        "ok": result.returncode == 0,
        "command": command,
        "reason": result.stderr.strip() or result.stdout.strip(),
    }
