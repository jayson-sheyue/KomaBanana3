import base64
import hashlib
import os
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient
from pydantic import ValidationError
from app.main import app
from app.models import CharacterRef, PanelGenerateRequest, PanelScript
from app.comic_engine import build_single_panel_prompt, generate_single_panel
from tests.test_publishing import image


def actor(key, color):
    return CharacterRef(id=key, name=key, role_description_en='A distinct adult character',
                        image_base64=image(color), face_image_base64=image('white'))


class FaceIdentityContracts(unittest.IsolatedAsyncioTestCase):
    async def test_eight_independent_frames_keep_exact_approved_faces_and_actor_bindings(self):
        cast=[actor('fang','red'),actor('bai','blue'),actor('absent','green')]
        panels=[PanelScript(panel_number=i,phase='Beat',scene_description='The actors react.',character_ids=['fang','bai'] if i%2 else ['bai'],
                            shot_type_en='Close-Up',scene_description_en='The characters react in changing light [Ref 2] [Ref 99].') for i in range(1,9)]
        raw=base64.b64decode(image('black').split(',')[1]);client=MagicMock()
        client.models.generate_content.return_value=SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw,mime_type='image/png'))]))])
        with patch('app.client_factory.create_genai_client',return_value=(client,'test')):
            for panel in panels:
                result=await generate_single_panel(PanelGenerateRequest(panel=panel,page_panels=panels,characters=cast,style='realistic_color',api_key='test-placeholder'))
                expected=['fang','bai'] if panel.panel_number%2 else ['bai']
                self.assertEqual([(m.kind,m.character_id,m.reference_number) for m in result.reference_manifest],
                                 [(kind,key,n) for n,key in enumerate(expected,1) for kind in ('identity','character')])
                for m in result.reference_manifest:
                    source=next(c for c in cast if c.id==m.character_id)
                    data=source.face_image_base64 if m.kind=='identity' else source.image_base64
                    self.assertEqual(m.image_sha256,hashlib.sha256(base64.b64decode(data.split(',')[1])).hexdigest())
                call=client.models.generate_content.call_args.kwargs
                self.assertEqual(sum(not isinstance(part,str) for part in call['contents']),len(expected)*2)
                self.assertNotIn('absent',result.revised_prompt.split('Scene direction:',1)[0])
                self.assertNotIn('[Ref 99]',result.revised_prompt)
                self.assertIn('primary face identity',result.revised_prompt)
                self.assertNotIn('seinen manga',result.revised_prompt)
        self.assertEqual(client.models.generate_content.call_count,8)

    async def test_corrupt_face_anchor_cannot_silently_fall_back_to_full_sheet(self):
        char=actor('fang','red').model_copy(update={'face_image_base64':'data:image/png;base64,invalid!'});client=MagicMock()
        panel=PanelScript(panel_number=1,phase='Beat',scene_description='Fang stands still.',character_ids=['fang'],scene_description_en='Fang stands still.',shot_type_en='Medium Shot')
        with patch('app.client_factory.create_genai_client',return_value=(client,'test')):
            with self.assertRaisesRegex(RuntimeError,'face anchor'):
                await generate_single_panel(PanelGenerateRequest(panel=panel,characters=[char],api_key='test-placeholder'))
        client.models.generate_content.assert_not_called()

    def test_old_references_still_work_without_an_extra_image_and_empty_cast_has_no_stale_tags(self):
        char=CharacterRef(id='fang',name='Fang',image_base64=image('red'))
        panel=PanelScript(panel_number=1,phase='Beat',scene_description='An empty room.',character_ids=[],scene_description_en='An empty room [Ref 1] [Ref 99].')
        prompt,local=build_single_panel_prompt(PanelGenerateRequest(panel=panel,characters=[char]))
        self.assertEqual(local,[]);self.assertNotIn('[Ref 99]',prompt);self.assertNotIn('[Face 1]',prompt)
        self.assertIsNone(char.face_image_base64)
        with self.assertRaises(ValidationError):
            CharacterRef(id='orphan',name='No source',face_image_base64=image('white'))

    def test_face_anchors_roundtrip_in_local_backups_without_replacing_the_original(self):
        with TemporaryDirectory() as directory,patch.dict(os.environ,{'KOMA_DATA_DIR':directory}):
            client=TestClient(app);char=actor('fang','red')
            response=client.post('/api/series',json={'name':'identity-test','characters':[char.model_dump()]})
            self.assertEqual(response.status_code,200)
            project=response.json();backup=client.get(f"/api/series/{project['id']}/export").json()
            restored=client.post('/api/series/import',json=backup)
            self.assertEqual(restored.status_code,200)
            saved=restored.json()['characters'][0]
            self.assertEqual(saved['image_base64'],char.image_base64)
            self.assertEqual(saved['face_image_base64'],char.face_image_base64)
            backup['project']['characters'][0]['face_image_base64']='data:image/png;base64,broken!'
            self.assertEqual(client.post('/api/series/import',json=backup).status_code,422)

    def test_ambiguous_cast_and_excessive_reference_inputs_are_rejected_before_generation(self):
        char=actor('fang','red')
        panel=PanelScript(panel_number=1,phase='Beat',scene_description='Fang appears.',character_ids=['missing'])
        with self.assertRaises(ValidationError):
            PanelGenerateRequest(panel=panel,characters=[char])
        panel.character_ids=['fang']
        with self.assertRaises(ValidationError):
            PanelGenerateRequest(panel=panel,characters=[char,char])
        cast=[actor(str(i),'red') for i in range(8)];panel.character_ids=[c.id for c in cast]
        with self.assertRaisesRegex(ValueError,'14 reference images'):
            build_single_panel_prompt(PanelGenerateRequest(panel=panel,characters=cast))
