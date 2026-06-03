"""PyInstaller runtime hook: hide subprocess console windows on Windows."""

import sys

if sys.platform == "win32":
    import subprocess

    _original_popen = subprocess.Popen
    _original_run = subprocess.run

    def _hide_window_kwargs(kwargs: dict) -> dict:
        startupinfo = kwargs.pop("startupinfo", None)
        if startupinfo is None:
            startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        kwargs["startupinfo"] = startupinfo
        flags = int(kwargs.pop("creationflags", 0))
        kwargs["creationflags"] = flags | subprocess.CREATE_NO_WINDOW
        return kwargs

    class _HiddenPopen(_original_popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **_hide_window_kwargs(kwargs))

    def _hidden_run(*popenargs, **kwargs):
        return _original_run(*popenargs, **_hide_window_kwargs(kwargs))

    subprocess.Popen = _HiddenPopen  # type: ignore[misc,assignment]
    subprocess.run = _hidden_run  # type: ignore[misc,assignment]
