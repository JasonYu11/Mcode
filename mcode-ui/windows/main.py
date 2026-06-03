from __future__ import annotations

import sys
from pathlib import Path

WINDOWS_DIR = Path(__file__).resolve().parent
if str(WINDOWS_DIR) not in sys.path:
    sys.path.insert(0, str(WINDOWS_DIR))

from backend_runner import choose_port, start_backend, startup_failure_html, wait_for_health
from paths import backend_dir, configure_runtime_env, frontend_dist_dir, is_frozen, logs_dir


def _validate_bundle() -> None:
    backend = backend_dir()
    frontend = frontend_dist_dir()
    index = frontend / "index.html"
    if not backend.exists():
        raise FileNotFoundError(f"找不到 backend 目录：{backend}")
    if not index.is_file():
        raise FileNotFoundError(f"找不到 frontend-dist/index.html：{index}")


def main() -> int:
    import webview

    configure_runtime_env()
    try:
        _validate_bundle()
    except FileNotFoundError as exc:
        _show_error("Mcode 启动失败", str(exc), webview)
        return 1

    port = choose_port()
    app_url = f"http://127.0.0.1:{port}/"
    log_path = logs_dir() / "backend.log"

    start_backend(port)
    if not wait_for_health(port):
        details = (
            f"backend 未能在 30 秒内启动。\n\n"
            f"URL：http://127.0.0.1:{port}/api/health\n"
            f"日志：{log_path}\n\n"
            f"{log_path.read_text(encoding='utf-8')[-4000:] if log_path.exists() else ''}"
        )
        _show_error("Mcode 启动失败", details, webview)
        return 1

    window = webview.create_window(
        "Mcode",
        app_url,
        width=1440,
        height=920,
        min_size=(960, 640),
        text_select=True,
    )
    webview.start(debug=not is_frozen(), gui="edgechromium")
    return 0


def _show_error(title: str, details: str, webview_module) -> None:
    html = startup_failure_html(title, details)
    webview_module.create_window(title, html=html, width=960, height=720, text_select=True)
    webview_module.start(gui="edgechromium")


if __name__ == "__main__":
    raise SystemExit(main())
