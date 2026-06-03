from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from paths import backend_dir, configure_runtime_env, logs_dir


def choose_port(start: int = 18080, end: int = 18280) -> int:
    for port in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return start


def wait_for_health(port: int, timeout_seconds: float = 30.0) -> bool:
    url = f"http://127.0.0.1:{port}/api/health"
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=0.5) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, TimeoutError, OSError):
            pass
        time.sleep(0.25)
    return False


def start_backend(port: int, on_log: Optional[Callable[[str], None]] = None) -> threading.Thread:
    configure_runtime_env()
    backend = backend_dir()
    if not backend.exists():
        raise FileNotFoundError(f"backend directory not found: {backend}")

    log_path = logs_dir() / "backend.log"
    log_path.write_text("", encoding="utf-8")

    def emit(line: str) -> None:
        if on_log:
            on_log(line.rstrip())
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(line)

    class _LogHandler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            try:
                emit(self.format(record) + "\n")
            except Exception:
                pass

    def run() -> None:
        try:
            if str(backend) not in sys.path:
                sys.path.insert(0, str(backend))

            import uvicorn

            handler = _LogHandler()
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            logging.getLogger("uvicorn").addHandler(handler)
            logging.getLogger("uvicorn.error").addHandler(handler)
            logging.getLogger("uvicorn.access").addHandler(handler)

            log_config = {
                "version": 1,
                "disable_existing_loggers": False,
                "formatters": {
                    "generic": {"format": "%(asctime)s %(levelname)s %(message)s"},
                },
                "handlers": {
                    "default": {
                        "class": "logging.StreamHandler",
                        "formatter": "generic",
                        "stream": "ext://sys.stderr",
                    },
                },
                "loggers": {
                    "uvicorn": {"handlers": ["default"], "level": "INFO", "propagate": False},
                    "uvicorn.error": {"handlers": ["default"], "level": "INFO", "propagate": False},
                    "uvicorn.access": {"handlers": ["default"], "level": "INFO", "propagate": False},
                },
            }

            uvicorn.run(
                "app:app",
                host="127.0.0.1",
                port=port,
                log_level="info",
                access_log=True,
                log_config=log_config,
            )
        except Exception as exc:
            emit(f"backend failed: {exc}\n")
            raise

    thread = threading.Thread(target=run, name="mcode-backend", daemon=True)
    thread.start()
    return thread


def startup_failure_html(title: str, details: str) -> str:
    escaped_title = (
        title.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    escaped_details = (
        details.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{ font: 14px Segoe UI, sans-serif; margin: 42px; color: #1d1f1c; background: #f7f7f4; }}
    h1 {{ font-size: 22px; margin: 0 0 12px; }}
    pre {{ white-space: pre-wrap; background: #fff; border: 1px solid #deded8; border-radius: 8px; padding: 14px; }}
    button {{ margin-top: 16px; padding: 8px 14px; }}
  </style>
</head>
<body>
  <h1>{escaped_title}</h1>
  <pre>{escaped_details}</pre>
  <button onclick="window.location.reload()">Reload Window</button>
</body>
</html>"""
