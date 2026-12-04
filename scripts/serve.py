#!/usr/bin/env python3
"""本地开发服务器：只用 Python 标准库，零依赖。

用法:
    python scripts/serve.py            # 默认 8000 端口，自动开浏览器
    python scripts/serve.py -p 8080    # 指定端口
    python scripts/serve.py --no-browser
"""
import argparse
import http.server
import os
import socketserver
import threading
import webbrowser


def main() -> None:
    parser = argparse.ArgumentParser(description="Judys-bizarre-adventure local server")
    parser.add_argument("-p", "--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()

    # 以项目根目录为站点根
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.chdir(root)

    handler = http.server.SimpleHTTPRequestHandler
    with socketserver.TCPServer(("", args.port), handler) as httpd:
        url = f"http://localhost:{args.port}/"
        print(f"[serve] root = {root}")
        print(f"[serve] open  = {url}")
        print("[serve] Ctrl+C to stop")
        if not args.no_browser:
            threading.Timer(0.8, lambda: webbrowser.open(url)).start()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[serve] stopped")


if __name__ == "__main__":
    main()
