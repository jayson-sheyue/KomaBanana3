"""Keep the local HTTP entry point alive while draining and replacing workers.

Requests already sent to a worker are never replayed or cancelled by a reload.
The replacement must be healthy before new requests are briefly queued for the
old responses to finish. A failed replacement leaves the old worker serving.
"""
import asyncio
from contextlib import suppress
import logging
import socket
import sys
import tempfile
import time
from uuid import uuid4

import httpx
from starlette.requests import Request
from starlette.responses import JSONResponse

from .runtime import APP_TITLE, PROJECT_ROOT, source_revision

logger = logging.getLogger(__name__)
HOP_HEADERS = {b'connection', b'keep-alive', b'proxy-authenticate', b'proxy-authorization',
               b'te', b'trailer', b'transfer-encoding', b'upgrade'}


class BackendWorker:
    def __init__(self, process, url, revision=''):
        self.process, self.url, self.revision = process, url, revision

    @classmethod
    async def start(cls, root=PROJECT_ROOT):
        with socket.socket() as reservation:
            reservation.bind(('127.0.0.1', 0))
            port = reservation.getsockname()[1]
        # Same-size edits can retain Python's timestamp-based .pyc validity.
        # A unique read prefix plus -B loads source directly without creating caches.
        cache_prefix = f'{tempfile.gettempdir()}/koma-worker-bytecode-{uuid4().hex}'
        process = await asyncio.create_subprocess_exec(
            sys.executable, '-B', '-X', f'pycache_prefix={cache_prefix}',
            str(root / 'run.py'), '--worker', '--port', str(port),
            cwd=str(root), start_new_session=True,
        )
        worker = cls(process, f'http://127.0.0.1:{port}')
        try:
            deadline = time.monotonic() + 25
            async with httpx.AsyncClient(trust_env=False, timeout=1) as client:
                while process.returncode is None and time.monotonic() < deadline:
                    try:
                        response = await client.get(worker.url + '/api/runtime')
                        response.raise_for_status()
                        worker.revision = response.json()['source_revision']
                        return worker
                    except (httpx.HTTPError, ValueError, KeyError):
                        await asyncio.sleep(0.1)
            raise RuntimeError('Replacement backend did not become ready.')
        except BaseException:
            await worker.stop()
            raise

    async def stop(self):
        if self.process.returncode is None:
            with suppress(ProcessLookupError):
                self.process.terminate()  # Uvicorn's unlimited graceful drain.
        await self.process.wait()


class ReloadController:
    def __init__(self, worker_factory=BackendWorker.start, revision_reader=source_revision):
        self.worker_factory = worker_factory
        self.revision_reader = revision_reader
        self.current = None
        self.workers = []
        self.condition = asyncio.Condition()
        self.active = 0
        self.queued = 0
        self.switching = False
        self.state = 'starting'
        self.failed_revision = None
        self.observed_revision = None
        self.changed_at = 0

    async def start(self):
        self.current = await self.worker_factory()
        self.workers.append(self.current)
        self.observed_revision = self.current.revision
        self.state = 'watching'

    async def acquire(self):
        async with self.condition:
            self.queued += 1
            try:
                await self.condition.wait_for(lambda: not self.switching and self.current is not None)
                self.active += 1
                return self.current
            finally:
                self.queued -= 1

    async def release(self):
        async with self.condition:
            self.active -= 1
            self.condition.notify_all()

    async def replace(self, revision):
        self.state = 'preparing'
        candidate = None
        try:
            candidate = await self.worker_factory()
            self.workers.append(candidate)
            # An editor may save more files while the replacement imports them.
            # Keep the old worker until one coherent latest revision is ready.
            if candidate.revision != revision or self.revision_reader() != revision:
                return
            old = self.current
            async with self.condition:
                self.switching = True
                self.state = 'waiting'
                try:
                    await self.condition.wait_for(lambda: self.active == 0)
                    self.current = candidate
                    self.failed_revision = None
                    self.state = 'watching'
                finally:
                    self.switching = False
                    self.condition.notify_all()
            # Disconnected browser clients may still have work in the worker.
            # Graceful shutdown waits for that work, with no forced timeout.
            await old.stop()
            self.workers.remove(old)
        except Exception:
            self.failed_revision = revision
            self.state = 'failed'
            logger.warning('新版后端加载失败，当前版本继续服务；修正代码后会自动重试。')
        finally:
            if candidate is not None and candidate is not self.current:
                await candidate.stop()
                self.workers.remove(candidate)
            if self.state == 'preparing':
                self.state = 'watching'

    async def poll(self, now=None):
        now = time.monotonic() if now is None else now
        revision = self.revision_reader()
        if revision != self.observed_revision:
            self.observed_revision, self.changed_at = revision, now
            return
        if revision == self.current.revision:
            self.failed_revision = None
            self.state = 'watching'
        elif revision != self.failed_revision and now - self.changed_at >= 0.8:
            await self.replace(revision)

    async def watch(self):
        while True:
            await asyncio.sleep(0.5)
            try:
                await self.poll()
            except OSError:
                # A file may briefly disappear during an editor's atomic save.
                continue

    def status(self):
        revision = self.current.revision if self.current else ''
        disk = self.revision_reader()
        return dict(app=APP_TITLE, source_revision=revision, disk_revision=disk,
                    restart_required=revision != disk, auto_reload=True,
                    reload_state=self.state, active_requests=self.active, queued_requests=self.queued)

    async def stop(self):
        await asyncio.gather(*(worker.stop() for worker in self.workers))


class SafeReloadProxy:
    def __init__(self, controller=None, client=None):
        self.controller = controller or ReloadController()
        self.client = client or httpx.AsyncClient(timeout=None, trust_env=False)

    async def __call__(self, scope, receive, send):
        if scope['type'] == 'lifespan':
            return await self.lifespan(receive, send)
        if scope['type'] != 'http':
            return
        if scope['path'] == '/api/runtime':
            return await JSONResponse(self.controller.status(), headers={'Cache-Control': 'no-store'})(scope, receive, send)
        worker = await self.controller.acquire()
        response = None
        started = False
        try:
            request = Request(scope, receive)
            path = scope.get('raw_path', scope['path'].encode()).decode('ascii')
            query = scope.get('query_string', b'').decode('ascii')
            url = worker.url + path + ('?' + query if query else '')
            headers = [(k, v) for k, v in scope['headers'] if k.lower() not in HOP_HEADERS]
            forwarded = self.client.build_request(scope['method'], url, headers=headers, content=request.stream())
            response = await self.client.send(forwarded, stream=True)
            await send({'type': 'http.response.start', 'status': response.status_code,
                        'headers': [(k, v) for k, v in response.headers.raw if k.lower() not in HOP_HEADERS]})
            started = True
            async for chunk in response.aiter_raw():
                await send({'type': 'http.response.body', 'body': chunk, 'more_body': True})
            await send({'type': 'http.response.body', 'body': b'', 'more_body': False})
        except httpx.HTTPError:
            if started:
                raise
            # Never replay a possibly accepted paid generation request.
            await JSONResponse({'detail': '后端连接异常，请保留输入并检查任务状态；本次请求未自动重试。'}, status_code=502)(scope, receive, send)
        finally:
            try:
                if response is not None:
                    await response.aclose()
            finally:
                await self.controller.release()

    async def lifespan(self, receive, send):
        watcher = None
        while True:
            event = await receive()
            if event['type'] == 'lifespan.startup':
                try:
                    await self.controller.start()
                except Exception:
                    await self.client.aclose()
                    await send({'type': 'lifespan.startup.failed', 'message': '后端启动失败，请检查终端输出。'})
                    return
                watcher = asyncio.create_task(self.controller.watch())
                await send({'type': 'lifespan.startup.complete'})
            elif event['type'] == 'lifespan.shutdown':
                if watcher:
                    watcher.cancel()
                    with suppress(asyncio.CancelledError):
                        await watcher
                await self.controller.stop()
                await self.client.aclose()
                await send({'type': 'lifespan.shutdown.complete'})
                return
