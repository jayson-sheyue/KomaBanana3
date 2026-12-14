"""Reuse current local code, or gracefully replace this workspace's stale server."""
import argparse
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser

from .runtime import APP_TITLE, PROJECT_ROOT, source_revision


def read_local_json(path: str, port: int):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}', timeout=3) as response:
            return json.load(response)
    except (OSError, ValueError, urllib.error.URLError):
        return None


def listener_pid(port: int):
    result = subprocess.run(['lsof', '-nP', f'-iTCP:{port}', '-sTCP:LISTEN', '-t'], capture_output=True, text=True)
    pids = set(result.stdout.split())
    if len(pids) > 1:
        raise RuntimeError('端口被多个进程占用，未自动停止任何进程。')
    return int(next(iter(pids))) if pids else None


def process_workspace(pid: int):
    result = subprocess.run(['lsof', '-a', '-p', str(pid), '-d', 'cwd', '-Fn'], capture_output=True, text=True)
    return next((Path(line[1:]).resolve() for line in result.stdout.splitlines() if line.startswith('n')), None)


def process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


def ensure_current_server(port: int = 8000, timeout: float = 120) -> bool:
    """Return True to reuse, False to start; never stop another app/workspace."""
    spec = read_local_json('/openapi.json', port)
    pid = listener_pid(port)
    if pid is None:
        return False
    if not isinstance(spec, dict) or spec.get('info', {}).get('title') != APP_TITLE:
        raise RuntimeError(f'{port} 端口不是本工作台服务，未停止该进程。')
    if process_workspace(pid) != PROJECT_ROOT or pid == os.getpid():
        raise RuntimeError('该端口的服务不属于当前工作区，未停止该进程。')
    info = read_local_json('/api/runtime', port)
    # A supervised server finishes its own pending upgrade without interruption.
    # A current but unsupervised legacy server needs a one-time replacement.
    if isinstance(info, dict) and info.get('auto_reload'):
        return True
    print('检测到旧版工作台服务，正在等待已有请求完成并更新服务…', flush=True)
    os.kill(pid, signal.SIGTERM)  # Uvicorn drains accepted requests; never SIGKILL.
    deadline = time.monotonic() + timeout
    while process_alive(pid):
        if time.monotonic() >= deadline:
            raise RuntimeError('旧服务仍在结束已有任务，未强制终止。请等待任务结束后再次启动。')
        time.sleep(0.2)
    return False


def main():
    parser = argparse.ArgumentParser(description='Start the current local Comic Studio code')
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    try:
        reused = ensure_current_server()
    except (OSError, RuntimeError) as exc:
        print(f'启动未完成：{exc}', file=sys.stderr)
        return 1
    if reused:
        if not args.no_browser:
            webbrowser.open('http://127.0.0.1:8000/')
        return 0
    command = [sys.executable, str(PROJECT_ROOT / 'run.py')]
    if not args.no_browser:
        command.append('--open-browser')
    os.execv(sys.executable, command)


if __name__ == '__main__':
    raise SystemExit(main())
