import signal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from app.main import app
from app import launcher
from app.runtime import source_revision


class RuntimeChecks(unittest.TestCase):
    def test_revision_changes_for_backend_source_but_not_user_data(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'app').mkdir()
            code = root / 'app' / 'engine.py'
            code.write_text('VERSION = 1\n')
            original = source_revision(root)
            (root / 'data').mkdir()
            (root / 'data' / 'draft.json').write_text('private draft')
            self.assertEqual(source_revision(root), original)
            code.write_text('VERSION = 2\n')
            self.assertNotEqual(source_revision(root), original)

    def test_endpoint_reports_loaded_code_and_detects_updates(self):
        with TestClient(app) as client:
            result = client.get('/api/runtime').json()
            self.assertEqual(result['source_revision'], result['disk_revision'])
            self.assertFalse(result['restart_required'])
            with patch('app.runtime.source_revision', return_value='updated-code'):
                stale = client.get('/api/runtime').json()
            self.assertTrue(stale['restart_required'])
            self.assertNotEqual(stale['source_revision'], stale['disk_revision'])


class LauncherChecks(unittest.TestCase):
    def setup_server(self, runtime=None, owner=None, title=None):
        patches = [
            patch('app.launcher.read_local_json', side_effect=[{'info': {'title': title or launcher.APP_TITLE}}, runtime]),
            patch('app.launcher.listener_pid', return_value=999999),
            patch('app.launcher.process_workspace', return_value=owner or launcher.PROJECT_ROOT),
            patch('app.launcher.source_revision', return_value='current-code'),
            patch('app.launcher.os.kill'),
        ]
        values = [p.start() for p in patches]
        for p in patches:
            self.addCleanup(p.stop)
        return values[-1]

    def test_current_server_is_reused_without_stopping_it(self):
        kill = self.setup_server(runtime={'source_revision': 'current-code', 'auto_reload': True})
        self.assertTrue(launcher.ensure_current_server())
        kill.assert_not_called()

    def test_pending_supervised_reload_is_not_interrupted_by_reopening_launcher(self):
        kill = self.setup_server(runtime={'source_revision': 'old-code', 'auto_reload': True, 'reload_state': 'waiting'})
        self.assertTrue(launcher.ensure_current_server())
        kill.assert_not_called()

    def test_legacy_and_outdated_servers_are_drained_with_one_graceful_signal(self):
        for runtime in (None, {'source_revision': 'old-code'}, {'source_revision': 'current-code'}):
            with self.subTest(runtime=runtime):
                with patch('app.launcher.read_local_json', side_effect=[{'info': {'title': launcher.APP_TITLE}}, runtime]), patch('app.launcher.listener_pid', return_value=999999), patch('app.launcher.process_workspace', return_value=launcher.PROJECT_ROOT), patch('app.launcher.source_revision', return_value='current-code'), patch('app.launcher.os.kill') as kill, patch('app.launcher.process_alive', side_effect=[True, False]), patch('app.launcher.time.sleep') as sleep:
                    self.assertFalse(launcher.ensure_current_server())
                    kill.assert_called_once_with(999999, signal.SIGTERM)
                    sleep.assert_called_once()

    def test_other_workspace_is_never_stopped(self):
        kill = self.setup_server(owner=Path('/tmp/another-workspace'))
        with self.assertRaisesRegex(RuntimeError, '不属于当前工作区'):
            launcher.ensure_current_server()
        kill.assert_not_called()

    def test_other_app_is_never_stopped(self):
        kill = self.setup_server(title='Unrelated service')
        with self.assertRaisesRegex(RuntimeError, '不是本工作台'):
            launcher.ensure_current_server()
        kill.assert_not_called()

    def test_timeout_does_not_force_kill_a_running_generation(self):
        kill = self.setup_server()
        with patch('app.launcher.process_alive', return_value=True), patch('app.launcher.time.monotonic', side_effect=[0, 2]):
            with self.assertRaisesRegex(RuntimeError, '未强制终止'):
                launcher.ensure_current_server(timeout=1)
        kill.assert_called_once_with(999999, signal.SIGTERM)

    def test_empty_port_can_start_without_signalling_any_process(self):
        with patch('app.launcher.read_local_json', return_value=None), patch('app.launcher.listener_pid', return_value=None), patch('app.launcher.os.kill') as kill:
            self.assertFalse(launcher.ensure_current_server())
            kill.assert_not_called()
