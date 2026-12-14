import base64
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from app.main import app
from app.models import ScriptRequest, ComicGenerateRequest
from app.script_engine import generate_script_llm
from app.comic_engine import build_comic_prompt


def panels():
    return [dict(panel_number=i, phase=f'phase-{i}', scene_description=f'scene-{i}', speech_bubble='小亮：继续走吧。') for i in range(1,5)]


def script():
    return dict(title='雨停之后',synopsis='小亮知道老许的秘密。',panels=panels())


class SeriesPersistence(unittest.TestCase):
    def setUp(self):
        self.directory = TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.env = patch.dict(os.environ, {'KOMA_DATA_DIR': self.directory.name})
        self.env.start(); self.addCleanup(self.env.stop)
        self.client = TestClient(app)

    def create(self, **fields):
        response = self.client.post('/api/series',json={'name':'校园故事',**fields})
        self.assertEqual(response.status_code,200,response.text)
        return response.json()

    def test_roundtrip_backup_keeps_photos_script_and_versions_without_credentials(self):
        image = 'data:image/png;base64,' + base64.b64encode(b'offline-image-placeholder').decode()
        project = self.create(characters=[dict(id='cast-1',name='小亮',image_base64=image,api_key='should-be-ignored')],api_key='not-a-project-field')
        episode = project['episodes'][0]
        episode.update(script=script(),ending='第二天去图书馆。',renders=[dict(id='v1',model='offline-model',result=dict(image_url=image,revised_prompt='drawing',panels_meta=panels()))],selected_render_id='v1')
        saved = self.client.put('/api/series/'+project['id'],json=project).json()
        self.assertEqual(saved['revision'],2)
        backup = self.client.get('/api/series/'+project['id']+'/export').json()
        restored = self.client.post('/api/series/import',json=backup)
        self.assertEqual(restored.status_code,200,restored.text)
        copy = restored.json()
        self.assertNotEqual(copy['id'],project['id'])
        self.assertEqual(copy['episodes'],saved['episodes'])
        self.assertEqual(copy['characters'][0]['image_base64'],image)
        self.assertNotIn('api_key',json.dumps(backup))
        self.assertNotIn('should-be-ignored',Path(self.directory.name,'series.sqlite3').read_bytes().decode('latin1'))
        self.assertEqual(len(self.client.get('/api/series').json()),2)

    def test_stale_window_cannot_overwrite_and_can_save_a_copy(self):
        project = self.create()
        stale = json.loads(json.dumps(project))
        project['name'] = '先保存的窗口'
        self.assertEqual(self.client.put('/api/series/'+project['id'],json=project).status_code,200)
        stale['name'] = '未保存的另一窗口'
        self.assertEqual(self.client.put('/api/series/'+project['id'],json=stale).status_code,409)
        self.assertEqual(self.client.get('/api/series/'+project['id']).json()['name'],'先保存的窗口')
        copy = self.client.post('/api/series/import',json={'schema_version':1,'project':stale})
        self.assertEqual(copy.status_code,200)
        self.assertEqual(copy.json()['name'],'未保存的另一窗口')

    def test_reordered_episodes_survive_reload_and_backup_with_content_intact(self):
        project = self.create(episodes=[dict(id='one', title='第一集'), dict(id='two', title='第二集', idea='手改故事', script=script()), dict(id='three', title='第三集')])
        original = {episode['id']: episode for episode in project['episodes']}
        project['episodes'] = [original['three'], original['one'], original['two']]
        response = self.client.put('/api/series/' + project['id'], json=project)
        self.assertEqual(response.status_code, 200, response.text)
        reloaded = self.client.get('/api/series/' + project['id']).json()
        backup = self.client.get('/api/series/' + project['id'] + '/export').json()
        restored = self.client.post('/api/series/import', json=backup).json()
        for saved in (reloaded, restored):
            self.assertEqual([episode['id'] for episode in saved['episodes']], ['three', 'one', 'two'])
            for episode in saved['episodes']:
                self.assertEqual(episode, original[episode['id']])

    def test_invalid_import_preserves_existing_work(self):
        project = self.create()
        for backup in ({'schema_version':99,'project':project}, {'schema_version':1,'project':{**project,'episodes':[]}}, {'project':{**project,'characters':[dict(id='c',name='X',image_base64='https://example.com/picture.png')]}}):
            response = self.client.post('/api/series/import',json=backup)
            self.assertEqual(response.status_code,422,response.text)
        self.assertEqual(len(self.client.get('/api/series').json()),1)
        self.assertEqual(self.client.get('/api/series/'+project['id']).json(),project)

    def test_missing_project_and_id_mismatch(self):
        self.assertEqual(self.client.get('/api/series/missing').status_code,404)
        project = self.create()
        self.assertEqual(self.client.put('/api/series/other',json=project).status_code,400)

    def test_delete_series_removes_project_and_returns_404_when_missing(self):
        project = self.create()
        deleted = self.client.delete('/api/series/' + project['id'])
        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(deleted.json()['deleted'], True)
        self.assertEqual(self.client.get('/api/series/' + project['id']).status_code, 404)
        self.assertEqual(self.client.delete('/api/series/' + project['id']).status_code, 404)

    def test_legacy_trash_snapshot_is_stripped_on_load_and_save(self):
        image = 'data:image/png;base64,' + base64.b64encode(b'offline-trash-fixture').decode()
        second = dict(id='two',title='待重写的第二页',idea='保留手改',cast_ids=['w'],script=script(),renders=[dict(id='v1',result=dict(image_url=image,revised_prompt='kept'))],selected_render_id='v1')
        project = self.create(characters=[dict(id='w',name='王鹏',image_base64=image)],episodes=[dict(id='one'),second])
        removed = project['episodes'].pop()
        project['deleted_episodes'] = [dict(episode=removed,original_index=1,previous_episode_id='one')]
        response = self.client.put('/api/series/'+project['id'],json=project)
        self.assertEqual(response.status_code,200,response.text)
        self.assertNotIn('deleted_episodes', response.json())
        reloaded = self.client.get('/api/series/'+project['id']).json()
        self.assertNotIn('deleted_episodes', reloaded)
        backup = self.client.get('/api/series/'+project['id']+'/export').json()
        copy = self.client.post('/api/series/import',json=backup).json()
        self.assertEqual(copy['characters'][0]['image_base64'],image)
        self.assertEqual(len(copy['episodes']), 1)

    def test_missing_reference_render_returns_422_and_preserves_episodes(self):
        project = self.create(episodes=[dict(id='one'),dict(id='two')])
        project['episodes'].pop()
        project['style_reference'] = dict(episode_id='two',render_id='missing')
        self.assertEqual(self.client.put('/api/series/'+project['id'],json=project).status_code,422)
        self.assertEqual(len(self.client.get('/api/series/'+project['id']).json()['episodes']),2)


class SeriesGeneration(unittest.TestCase):
    def test_custom_text_model_is_forwarded_to_the_sdk_without_replacement(self):
        client=MagicMock();client.models.generate_content.return_value.text=json.dumps({**script(), 'character_appearance_quotes': {}})
        with patch('app.client_factory.create_genai_client',return_value=(client,'test')):
            generate_script_llm(ScriptRequest(prompt='自定义模型编排分镜',api_key='offline-key',model='custom-storyboard-test'))
        self.assertEqual(client.models.generate_content.call_args.kwargs['model'],'custom-storyboard-test')

    def test_episode_prompt_and_cast_reach_script_model_without_series_bloat(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps({**script(), 'character_appearance_quotes': {}})
        with patch('app.client_factory.create_genai_client',return_value=(client,'enterprise')):
            result = generate_script_llm(ScriptRequest(
                prompt='两人在图书馆门口偶遇。',
                api_key='offline-key',
                characters=[dict(id='c',name='小亮',role_description='戴眼镜的男生')],
                series_context=dict(name='旧作',premise='SHOULD_NOT_BE_SENT',previous_episodes=[dict(number=1,title='OLD',ending='SHOULD_NOT_BE_SENT')]),
            ))
        text = client.models.generate_content.call_args.kwargs['contents'][0]
        direction = client.models.generate_content.call_args.kwargs['config'].system_instruction
        self.assertIn('两人在图书馆门口偶遇',text)
        self.assertIn('小亮',text)
        self.assertNotIn('SHOULD_NOT_BE_SENT',text)
        self.assertNotIn('Art style target',direction)
        self.assertNotIn('Kyoto Animation',direction)
        self.assertEqual(result.source,'live')

    def test_paid_script_failure_cannot_become_a_demo(self):
        with patch('app.client_factory.create_genai_client',side_effect=RuntimeError('denied offline-key')):
            with self.assertRaisesRegex(RuntimeError,'REDACTED'):
                generate_script_llm(ScriptRequest(prompt='继续',api_key='offline-key'))

    def test_reference_numbering_skips_characters_without_photos(self):
        req = ComicGenerateRequest(panels=panels(),characters=[dict(id='a',name='老许'),dict(id='b',name='小亮',image_base64='data:image/png;base64,AA==')])
        text = build_comic_prompt(req)
        self.assertIn('Character 1 (老许)',text)
        self.assertIn('[Ref 1] 小亮',text)
        self.assertIn('Reference Image 1',text)
        self.assertIn('Cast in this panel: 小亮 = [Ref 1]',text)
        self.assertIn('pointing to 小亮 [Ref 1]:',text)
        self.assertNotIn('[Ref 2]',text)

    def test_script_prompt_includes_ref_tags_for_characters_with_photos(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps({**script(), 'character_appearance_quotes': {}})
        with patch('app.client_factory.create_genai_client',return_value=(client,'test')):
            generate_script_llm(ScriptRequest(
                prompt='王鹏开会',
                api_key='offline-key',
                characters=[dict(id='a',name='路人甲'),dict(id='w',name='王鹏',image_base64='data:image/png;base64,AA==')],
            ))
        user_msg = client.models.generate_content.call_args.kwargs['contents'][0]
        sys_msg = client.models.generate_content.call_args.kwargs['config'].system_instruction
        self.assertIn('name=王鹏) [Ref 1]',user_msg)
        self.assertIn('[Ref N]',sys_msg)
        self.assertIn('sharp facial contours',sys_msg)
        self.assertIn('Dutch Angle',sys_msg)
        self.assertIn('chiaroscuro',sys_msg)


class SeriesImageGeneration(unittest.IsolatedAsyncioTestCase):
    async def test_actual_character_parts_are_audited_by_name_number_and_image_hash(self):
        import hashlib
        from app.comic_engine import generate_comic_image
        cast=[dict(id='c'+str(i),name=name,image_base64='data:image/png;base64,'+base64.b64encode(('photo-'+name).encode()).decode()) for i,name in enumerate(['王鹏','她','老周','小陈'],1)]
        client=MagicMock()
        client.models.generate_content.return_value=SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=b'output-image',mime_type='image/png'))]))])
        req=ComicGenerateRequest(api_key='offline-key',panels=panels(),characters=cast)
        with patch('app.client_factory.create_genai_client',return_value=(client,'test')):
            result=await generate_comic_image(req)
        xiaochen=result.reference_manifest[3]
        self.assertEqual(xiaochen.character_name,'小陈');self.assertEqual(xiaochen.reference_number,4)
        contents=client.models.generate_content.call_args.kwargs['contents']
        self.assertEqual(contents[8].inline_data.data,'photo-小陈'.encode())
        self.assertEqual(xiaochen.image_sha256,hashlib.sha256(contents[8].inline_data.data).hexdigest())

    async def test_a_broken_character_photo_blocks_generation_instead_of_being_silently_omitted(self):
        from app.comic_engine import generate_comic_image
        req=ComicGenerateRequest(api_key='offline-key',panels=panels(),characters=[dict(id='c',name='小陈',image_base64='data:image/png;base64,not-base64!')])
        with patch('app.client_factory.create_genai_client') as factory:
            with self.assertRaisesRegex(RuntimeError,'小陈'):await generate_comic_image(req)
            factory.assert_not_called()

    async def test_failed_image_call_does_not_replace_an_old_render_with_a_preview(self):
        from app.comic_engine import generate_comic_image
        client=MagicMock()
        client.models.generate_content.side_effect=RuntimeError('denied offline-key')
        with patch('app.client_factory.create_genai_client',return_value=(client,'enterprise')):
            with self.assertRaisesRegex(RuntimeError,'REDACTED'):
                await generate_comic_image(ComicGenerateRequest(api_key='offline-key',panels=panels()))
        client.close.assert_called_once()

    def test_project_size_limit_supports_1gb_and_reports_limit(self):
        from app import series_store
        self.assertEqual(series_store.MAX_PROJECT_BYTES, 1024 * 1024 * 1024)
        base = series_store.SeriesProject().model_dump()
        with patch.object(series_store, 'MAX_PROJECT_BYTES', 200):
            with self.assertRaisesRegex(ValueError, 'Project exceeds 0 MB'):
                series_store.SeriesProject.model_validate(base)
