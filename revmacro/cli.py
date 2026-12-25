"""CLI entrypoint (`revmacro` / `python -m revmacro` / frozen executable)."""

from __future__ import annotations

import argparse
import io
import json
import multiprocessing
import socket
import sys
import threading
import time
import traceback
import webbrowser
from datetime import datetime, timezone


def _ensure_stdio() -> None:
    """Guarantee stdout/stderr exist so frozen GUI binaries never crash on .isatty()."""
    if sys.stdout is None:
        sys.stdout = io.StringIO()
    if sys.stderr is None:
        sys.stderr = io.StringIO()


_ensure_stdio()

import uvicorn  # noqa: E402

from revmacro import __version__  # noqa: E402


def pick_free_port(host: str, preferred: int) -> int:
    """Return `preferred` if bindable on `host`, else the first free port in [preferred, preferred + 20]."""
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    for port in range(preferred, preferred + 21):
        if port < 1 or port > 65535:
            continue
        with socket.socket(family, socket.SOCK_STREAM) as sock:
            try:
                sock.bind((host, port))
                return port
            except OSError:
                continue
    raise RuntimeError(f"No free TCP port found on {host} in range {preferred}-{preferred + 20}")


def _connect_host_for(bind_host: str) -> str:
    if bind_host in ("0.0.0.0", ""):
        return "127.0.0.1"
    if bind_host == "::":
        return "::1"
    return bind_host


def _format_url(connect_host: str, port: int) -> str:
    host_part = f"[{connect_host}]" if ":" in connect_host and not connect_host.startswith("[") else connect_host
    return f"http://{host_part}:{port}"


def _wait_for_port(connect_host: str, port: int, timeout_sec: float = 15.0) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((connect_host, port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.15)
    return False


def _open_browser_when_ready(connect_host: str, port: int, timeout_sec: float = 15.0) -> None:
    if _wait_for_port(connect_host, port, timeout_sec=timeout_sec):
        webbrowser.open(_format_url(connect_host, port))


def _print_banner(url: str, preferred_port: int, actual_port: int) -> None:
    if actual_port != preferred_port:
        print(f"[Open Revolution Macro] Port {preferred_port} is busy; using free port {actual_port}.")
    print("=" * 64)
    print(f"  Open Revolution Macro v{__version__}  (Credits: ARX)")
    print(f"  Studio URL : {url}")
    print("  Hotkeys    : F1 = Start/Pause   |   F3 = Emergency Stop")
    print("  Keep this window open while the macro is running.")
    print("=" * 64, flush=True)


def _run_self_test() -> None:
    from revmacro.server import WEB_DIR, app, orchestrator  # noqa: PLC0415

    if app is None:
        raise RuntimeError("FastAPI app failed to initialize")
    index_path = WEB_DIR / "index.html"
    if not index_path.is_file():
        raise RuntimeError(f"Missing Studio UI asset: {index_path}")
    profiles = orchestrator.store.list_profiles()
    if len(profiles) < 4:
        raise RuntimeError(f"Expected at least 4 profiles, found {len(profiles)}")
    payload = {
        "app": "Open Revolution Macro",
        "version": __version__,
        "credits": "ARX",
        "frozen": bool(getattr(sys, "frozen", False)),
        "status": "ok",
    }
    print(json.dumps(payload), flush=True)


def _write_crash_log(tb_text: str) -> str:
    try:
        from pathlib import Path  # noqa: PLC0415

        try:
            from revmacro.core.config import default_user_data_dir  # noqa: PLC0415

            log_dir = default_user_data_dir()
        except Exception:
            log_dir = Path.home() / ".open-revolution-macro"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "launch.log"
        stamp = datetime.now(timezone.utc).isoformat()
        with log_path.open("a", encoding="utf-8") as fh:
            fh.write(f"\n[{stamp}] Open Revolution Macro v{__version__} launch error\n{tb_text}\n")
        return str(log_path)
    except Exception:
        return "(unable to write launch.log)"


def _run_cli(args: argparse.Namespace) -> None:
    if args.self_test:
        _run_self_test()
        return

    from revmacro.server import app  # noqa: PLC0415

    port = pick_free_port(args.host, args.port)
    connect_host = _connect_host_for(args.host)
    url = _format_url(connect_host, port)

    if args.desktop:
        try:
            import webview  # noqa: PLC0415
        except ImportError:
            print("pywebview not installed; install with `pip install -e .[desktop]`. Falling back to HTTP server.")
            args.desktop = False

    _print_banner(url, args.port, port)

    if args.desktop:
        import webview  # noqa: PLC0415

        t = threading.Thread(
            target=uvicorn.run,
            kwargs={"app": app, "host": args.host, "port": port, "log_level": "warning"},
            daemon=True,
        )
        t.start()
        _wait_for_port(connect_host, port, timeout_sec=15.0)
        webview.create_window("Open Revolution Macro Studio — by ARX", url, width=1400, height=880)
        webview.start()
    else:
        if not args.no_browser:
            threading.Thread(
                target=_open_browser_when_ready,
                args=(connect_host, port),
                daemon=True,
            ).start()
        uvicorn.run(app, host=args.host, port=port)


def main() -> None:
    _ensure_stdio()
    multiprocessing.freeze_support()

    parser = argparse.ArgumentParser(
        description="Open Revolution Macro — Open-Source AI Bee Swarm Simulator Macro (Credits: ARX)"
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    parser.add_argument("--desktop", action="store_true", help="Open native pywebview window if installed")
    parser.add_argument("--no-browser", action="store_true", help="Do not automatically open a web browser")
    parser.add_argument("--self-test", action="store_true", help="Verify bundled UI/profiles and print JSON status")
    parser.add_argument("--non-interactive", action="store_true", help="Do not wait for Enter after fatal errors")
    args = parser.parse_args()

    try:
        _run_cli(args)
    except Exception as exc:
        log_path = _write_crash_log(traceback.format_exc())
        print(f"\n[ERROR] Open Revolution Macro failed to start: {exc}", file=sys.stderr)
        print(f"[ERROR] Full traceback saved to: {log_path}", file=sys.stderr, flush=True)
        if sys.platform == "win32" and not args.self_test and not args.non_interactive:
            try:
                input("Press Enter to close...")
            except (EOFError, OSError):
                pass
        sys.exit(1)


if __name__ == "__main__":
    main()
