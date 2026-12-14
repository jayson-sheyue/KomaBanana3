"""Opt-in real HTTP/process check; uses a disposable app and zero model calls.

KOMA_LIVE_RELOAD_TEST=1 python3 -m unittest discover -s tests -p test_safe_reload_live.py
"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import py_compile
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
import urllib.request


APP = '''import asyncio
from pathlib import Path
from fastapi import FastAPI
from app.runtime import runtime_info
app = FastAPI()
VERSION = 'v1'
ROOT = Path(__file__).resolve().parent.parent
@app.get('/api/runtime')
def runtime():
    return runtime_info()
@app.post('/probe/generate')
async def generate():
    version = VERSION
    with (ROOT / 'calls.log').open('a') as log:
        log.write('called\\n')
    (ROOT / 'started').write_text('yes')
    while not (ROOT / 'release').exists():
        await asyncio.sleep(0.05)
    return {'version': version, 'result': 'generation finished'}
@app.post('/probe/save')
def save():
    return {'version': VERSION, 'saved': True}
'''


@unittest.skipUnless(os.getenv('KOMA_LIVE_RELOAD_TEST') == '1', 'Explicit local-network process test')
class LiveReloadChecks(unittest.TestCase):
    def test_running_generation_survives_reload_and_bad_code_rolls_back(self):
        source = Path(__file__).resolve().parent.parent
        with TemporaryDirectory(prefix='koma-safe-reload-') as directory:
            root = Path(directory)
            (root / 'app').mkdir()
            (root / 'app' / '__init__.py').write_text('')
            for filename in ['runtime.py', 'safe_reload.py']:
                shutil.copy2(source / 'app' / filename, root / 'app' / filename)
            shutil.copy2(source / 'run.py', root / 'run.py')
            (root / 'requirements.txt').write_text('')
            main = root / 'app' / 'main.py'
            main.write_text(APP)
            with socket.socket() as reservation:
                reservation.bind(('127.0.0.1', 0))
                port = reservation.getsockname()[1]
            base = f'http://127.0.0.1:{port}'
            def call(path, post=False):
                request = urllib.request.Request(base + path, data=b'{}' if post else None,
                                                 headers={'Content-Type': 'application/json'})
                with urllib.request.urlopen(request, timeout=30) as response:
                    return json.load(response)
            def wait_for(predicate, timeout=20):
                deadline = time.monotonic() + timeout
                while time.monotonic() < deadline:
                    try:
                        value = predicate()
                        if value:
                            return value
                    except (OSError, ValueError):
                        pass
                    time.sleep(0.1)
                self.fail('Timed out waiting for the expected live reload state.')
            with (root / 'server.log').open('w') as log:
                process = subprocess.Popen([sys.executable, str(root / 'run.py'), '--port', str(port)],
                                           cwd=root, stdout=log, stderr=subprocess.STDOUT)
                try:
                    initial = wait_for(lambda: call('/api/runtime'))
                    self.assertTrue(initial['auto_reload'])
                    with ThreadPoolExecutor(max_workers=2) as pool:
                        generation = pool.submit(call, '/probe/generate', True)
                        wait_for(lambda: (root / 'started').exists())
                        main.write_text(APP.replace("VERSION = 'v1'", "VERSION = 'v2'"))
                        wait_for(lambda: call('/api/runtime')['reload_state'] == 'waiting')
                        saving = pool.submit(call, '/probe/save', True)
                        wait_for(lambda: call('/api/runtime')['queued_requests'] == 1)
                        self.assertFalse(generation.done())
                        self.assertFalse(saving.done())
                        (root / 'release').write_text('yes')
                        self.assertEqual(generation.result(timeout=10)['version'], 'v1')
                        self.assertEqual(saving.result(timeout=10)['version'], 'v2')
                    self.assertEqual((root / 'calls.log').read_text().splitlines(), ['called'])
                    second = call('/api/runtime')
                    self.assertNotEqual(initial['source_revision'], second['source_revision'])
                    self.assertIsNone(process.poll())
                    main.write_text('def unfinished(\n')
                    wait_for(lambda: call('/api/runtime')['reload_state'] == 'failed')
                    self.assertEqual(call('/probe/save', True)['version'], 'v2')
                    main.write_text(APP.replace("VERSION = 'v1'", "VERSION = 'v3'"))
                    wait_for(lambda: call('/api/runtime')['source_revision'] != second['source_revision'])
                    self.assertEqual(call('/probe/save', True)['version'], 'v3')
                    # Editors can produce equal-size changes within one timestamp
                    # tick. The source hash must not hide stale Python bytecode.
                    third = call('/api/runtime')
                    py_compile.compile(str(main), doraise=True)
                    timestamp = main.stat()
                    main.write_text(APP.replace("VERSION = 'v1'", "VERSION = 'v4'"))
                    os.utime(main, ns=(timestamp.st_atime_ns, timestamp.st_mtime_ns))
                    wait_for(lambda: call('/api/runtime')['source_revision'] != third['source_revision'])
                    self.assertEqual(call('/probe/save', True)['version'], 'v4')
                finally:
                    (root / 'release').write_text('yes')
                    process.terminate()
                    try:
                        process.wait(timeout=20)
                    except subprocess.TimeoutExpired:
                        process.kill()  # Only this disposable, model-free test parent.
                        process.wait()
                        self.fail('The disposable test supervisor did not stop gracefully.')
