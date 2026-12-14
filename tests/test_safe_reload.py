import asyncio
import json
import unittest

import httpx

from app.safe_reload import ReloadController, SafeReloadProxy


class Worker:
    def __init__(self, revision):
        self.revision = revision
        self.url = 'http://' + revision
        self.stopped = False

    async def stop(self):
        self.stopped = True


class BlockingStream(httpx.AsyncByteStream):
    def __init__(self, started, release):
        self.started, self.release = started, release

    async def __aiter__(self):
        self.started.set()
        await self.release.wait()
        yield b'{"version":"old","result":"finished once"}'


class SafeReloadChecks(unittest.IsolatedAsyncioTestCase):
    async def make_controller(self):
        old, new = Worker('old'), Worker('new')
        workers = iter([old, new])
        async def factory():
            return next(workers)
        controller = ReloadController(factory, lambda: 'new')
        await controller.start()
        return controller, old, new

    async def test_running_response_finishes_once_and_new_request_waits_for_replacement(self):
        controller, old, new = await self.make_controller()
        started, release = asyncio.Event(), asyncio.Event()
        calls = []
        async def backend(request):
            calls.append((request.url.host, request.url.path))
            if request.url.path == '/generate':
                return httpx.Response(200, stream=BlockingStream(started, release))
            return httpx.Response(200, headers={'Content-Type': 'application/json'}, stream=httpx.ByteStream(json.dumps({'version': request.url.host}).encode()))
        async with httpx.AsyncClient(transport=httpx.MockTransport(backend)) as downstream:
            proxy = SafeReloadProxy(controller, downstream)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=proxy), base_url='http://studio') as client:
                generating = asyncio.create_task(client.post('/generate', json={'story': 'private prompt'}))
                await started.wait()
                replacing = asyncio.create_task(controller.replace('new'))
                await asyncio.sleep(0)
                self.assertEqual(controller.state, 'waiting')
                queued = asyncio.create_task(client.post('/save', json={'result': 'saved after response'}))
                await asyncio.sleep(0)
                self.assertFalse(queued.done())
                self.assertFalse(old.stopped)
                status = (await client.get('/api/runtime')).json()
                self.assertEqual(status['active_requests'], 1)
                self.assertTrue(status['auto_reload'])
                release.set()
                response = await generating
                await replacing
                saved = await queued
                self.assertEqual(response.json()['result'], 'finished once')
                self.assertEqual(saved.json()['version'], 'new')
                self.assertEqual(calls, [('old', '/generate'), ('new', '/save')])
                self.assertTrue(old.stopped)
                self.assertFalse(new.stopped)
                self.assertEqual(controller.active, 0)

    async def test_failed_new_code_keeps_the_old_backend_available(self):
        controller, old, _ = await self.make_controller()
        async def broken_factory():
            raise SyntaxError('incomplete edit')
        controller.worker_factory = broken_factory
        await controller.replace('new')
        self.assertEqual(controller.state, 'failed')
        self.assertIs(await controller.acquire(), old)
        self.assertFalse(old.stopped)
        await controller.release()
        self.assertEqual(controller.status()['source_revision'], 'old')

    async def test_every_parallel_request_finishes_before_switching_workers(self):
        controller, old, new = await self.make_controller()
        await controller.acquire()
        await controller.acquire()
        replacing = asyncio.create_task(controller.replace('new'))
        await asyncio.sleep(0)
        await controller.release()
        await asyncio.sleep(0)
        self.assertFalse(replacing.done())
        self.assertFalse(old.stopped)
        await controller.release()
        await replacing
        self.assertIs(controller.current, new)
        self.assertTrue(old.stopped)

    async def test_cancelling_a_queued_request_does_not_block_reload_or_replay_it(self):
        controller, _, new = await self.make_controller()
        await controller.acquire()
        replacing = asyncio.create_task(controller.replace('new'))
        await asyncio.sleep(0)
        queued = asyncio.create_task(controller.acquire())
        await asyncio.sleep(0)
        self.assertEqual(controller.queued, 1)
        queued.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await queued
        self.assertEqual(controller.queued, 0)
        await controller.release()
        await replacing
        self.assertIs(controller.current, new)
        self.assertEqual(controller.active, 0)

    async def test_edits_during_startup_discard_obsolete_candidate_without_stopping_current(self):
        controller, old, candidate = await self.make_controller()
        controller.revision_reader = lambda: 'newer'
        await controller.replace('new')
        self.assertIs(controller.current, old)
        self.assertFalse(old.stopped)
        self.assertTrue(candidate.stopped)
        self.assertFalse(controller.switching)

    async def test_rapid_saves_are_debounced_and_failed_revision_is_not_restarted_repeatedly(self):
        controller, old, new = await self.make_controller()
        revision = 'new'
        controller.revision_reader = lambda: revision
        await controller.poll(now=0)
        await controller.poll(now=0.3)
        self.assertIs(controller.current, old)
        revision = 'newer'
        await controller.poll(now=0.4)
        await controller.poll(now=1.0)
        self.assertIs(controller.current, old)
        # A candidate built from an intermediate edit is discarded.
        await controller.poll(now=1.3)
        self.assertIs(controller.current, old)
        self.assertTrue(new.stopped)

    async def test_forwarding_preserves_large_utf8_body_and_does_not_retry_network_failures(self):
        controller, _, _ = await self.make_controller()
        payload = {'story': '少年王鹏' * 20000}
        seen = []
        async def backend(request):
            seen.append(json.loads(await request.aread()))
            raise httpx.ReadError('backend connection failed', request=request)
        async with httpx.AsyncClient(transport=httpx.MockTransport(backend)) as downstream:
            proxy = SafeReloadProxy(controller, downstream)
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=proxy), base_url='http://studio') as client:
                response = await client.post('/generate', json=payload)
        self.assertEqual(response.status_code, 502)
        self.assertEqual(seen, [payload])
        self.assertEqual(controller.active, 0)
