"""CLI entrypoint (`revmacro` / `python -m revmacro`) with optional desktop pywebview window."""

from __future__ import annotations

import argparse
import threading
import time

import uvicorn


def main() -> None:
    parser = argparse.ArgumentParser(description="Open Revolution Macro — Open-Source AI Bee Swarm Simulator Macro (Credits: ARX)")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    parser.add_argument("--desktop", action="store_true", help="Open native pywebview window if installed")
    args = parser.parse_args()

    if args.desktop:
        try:
            import webview  # noqa: PLC0415
        except ImportError:
            print("pywebview not installed; install with `pip install -e .[desktop]`. Falling back to HTTP server.")
            args.desktop = False

    if args.desktop:
        import webview  # noqa: PLC0415

        t = threading.Thread(
            target=uvicorn.run,
            kwargs={"app": "revmacro.server:app", "host": args.host, "port": args.port, "log_level": "warning"},
            daemon=True,
        )
        t.start()
        time.sleep(1.0)
        webview.create_window("Open Revolution Macro Studio — by ARX", f"http://{args.host}:{args.port}", width=1400, height=880)
        webview.start()
    else:
        uvicorn.run("revmacro.server:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()
