#!/usr/bin/env python3
import os
import sys
import argparse
import threading
import time
import urllib.request
import webbrowser
import uvicorn

def main():
    parser = argparse.ArgumentParser(description="Start KomaBanana 3 Studio Web Application")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind to (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to listen on (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable safe automatic reload (already enabled by default)")
    parser.add_argument("--no-reload", action="store_true", help="Disable automatic backend updates")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--open-browser", action="store_true", help="Open the studio after the server is ready")
    args = parser.parse_args()

    root_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(root_dir)
    if args.worker:
        uvicorn.run("app.main:app", host=args.host, port=args.port, reload=False, timeout_graceful_shutdown=None)
        return

    print("=" * 64)
    print("🍌 KomaBanana 3 - 4-Panel Comic Generator Studio")
    print("   Powered by Nano Banana 3 / Gemini Platform Image API")
    print("=" * 64)
    print(f"👉 Local Access URL: http://{args.host}:{args.port}")
    print(f"👉 API Docs Swagger: http://{args.host}:{args.port}/docs")
    if not args.no_reload:
        print("后端自动更新已启用：已有请求完成后切换，新请求会等待；浏览器草稿保持不变。")
    print("=" * 64)

    if args.open_browser:
        url = f'http://{"127.0.0.1" if args.host == "0.0.0.0" else args.host}:{args.port}/'
        def open_when_ready():
            for _ in range(60):
                try:
                    with urllib.request.urlopen(url, timeout=1) as response:
                        if response.status == 200:
                            webbrowser.open(url)
                            return
                except OSError:
                    pass
                time.sleep(0.25)
        threading.Thread(target=open_when_ready, daemon=True).start()

    if args.no_reload:
        uvicorn.run("app.main:app", host=args.host, port=args.port, timeout_graceful_shutdown=None)
    else:
        from app.safe_reload import SafeReloadProxy
        uvicorn.run(SafeReloadProxy(), host=args.host, port=args.port, timeout_graceful_shutdown=None)

if __name__ == "__main__":
    main()
