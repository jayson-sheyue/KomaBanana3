import json
import os
import re
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch, AsyncMock
from PIL import Image
from pydantic import ValidationError
from fastapi.testclient import TestClient
from app.main import app
from app.models import ComicGenerateRequest
from app.series_store import SeriesProject, SeriesBackup, ImageReference, get_project, save_project
from app.comic_engine import build_comic_prompt
from app.publishing import CoverRequest, BookRequest, generate_cover, decode_image, png_url, book_pages, export_book


def image(color='white', size=(100, 120)):
    return png_url(Image.new('RGB', size, color))


def version(id, color='white', status='success'):
    return dict(id=id, result=dict(status=status, image_url=image(color), revised_prompt='private-prompt'))


def project():
    return SeriesProject(
        name='Test <book>',
        chapters=[
            dict(id='a', title='Chapter A', cover=dict(renders=[version('ca')], selected_render_id='ca')),
            dict(id='b', title='Chapter B'),
        ],
        episodes=[
            dict(id='a1', chapter_id='a', title='Page A', renders=[version('old', 'red'), version('new', 'blue')], selected_render_id='new'),
            dict(id='a2', chapter_id='a', title='Draft'),
            dict(id='b1', chapter_id='b', title='Page B', renders=[version('b1')], selected_render_id='b1'),
        ],
    )


class CoverAndPublishing(unittest.IsolatedAsyncioTestCase):
    async def test_cover_typesets_title_after_art_generation(self):
        req = CoverRequest(title='Chapter One', subtitle='A new beginning', prompt='A young protagonist', api_key='test-placeholder')
        with patch('app.publishing.visual_call', new_callable=AsyncMock, return_value=Image.new('RGB', (400, 600), 'red')) as call:
            result = await generate_cover(req)
        self.assertEqual(decode_image(result.image_url).size, (1024, 1365))
        self.assertIn('No lettering', call.call_args.args[1])
        self.assertIn('Typeset title: Chapter One', result.revised_prompt)
        self.assertNotEqual(decode_image(result.image_url).getpixel((60, 40)), (255, 0, 0, 255))

    async def test_cover_only_attaches_character_photos(self):
        req = CoverRequest(
            title='Cover',
            prompt='Main character on street',
            api_key='offline-placeholder',
            characters=[dict(id='w', name='王鹏', image_base64=image('red'))],
        )
        client = MagicMock()
        client.models.generate_content.side_effect = RuntimeError('denied offline-placeholder')
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            with self.assertRaisesRegex(RuntimeError, 'REDACTED'):
                await generate_cover(req)
        contents = client.models.generate_content.call_args.kwargs['contents']
        self.assertEqual(sum(not isinstance(item, str) for item in contents), 1)
        client.close.assert_called_once()

    async def test_cover_full_bleed_placement_modes_and_reletter_endpoint(self):
        with patch('app.publishing._translate_fields', return_value={}), patch('app.publishing.visual_call', new_callable=AsyncMock, return_value=Image.new('RGB', (400, 600), 'red')):
            top_res = await generate_cover(CoverRequest(title='第一集封面', subtitle='开篇', prompt='场景', title_placement='overlay_top', api_key='test-placeholder'))
        self.assertEqual(len(top_res.panel_artworks), 1)
        self.assertEqual(decode_image(top_res.image_url).size, (1024, 1365))
        # Bottom stays full-bleed red when title sits at top (allowing JPEG tolerance).
        r, g, b, _ = decode_image(top_res.image_url).getpixel((512, 1200))
        self.assertTrue(r > 230 and g < 20 and b < 20)

        client = TestClient(app)
        bottom_resp = client.post('/api/cover/compose', json={
            'raw_image': top_res.panel_artworks[0],
            'title': '底部标题测试',
            'subtitle': '副标题',
            'title_placement': 'overlay_bottom',
            'style': 'realistic_bw',
        })
        self.assertEqual(bottom_resp.status_code, 200, bottom_resp.text)
        bottom_img = decode_image(bottom_resp.json()['image_url'])
        self.assertEqual(bottom_img.size, (1024, 1365))
        # Top center stays untouched red when title is placed at bottom.
        rt, gt, bt, _ = bottom_img.getpixel((512, 80))
        self.assertTrue(rt > 230 and gt < 20 and bt < 20)

        none_resp = client.post('/api/cover/compose', json={
            'raw_image': top_res.panel_artworks[0],
            'title': '',
            'title_placement': 'none',
            'style': 'realistic_bw',
        })
        self.assertEqual(none_resp.status_code, 200)
        none_img = decode_image(none_resp.json()['image_url'])
        rn, gn, bn, _ = none_img.getpixel((512, 80))
        self.assertTrue(rn > 230 and gt < 20 and bt < 20 and gn < 20 and bn < 20)

    async def test_cover_translates_prompt_and_locks_character_ref_like_panels(self):
        import io
        from types import SimpleNamespace
        buf = io.BytesIO()
        Image.new('RGB', (300, 400), 'white').save(buf, format='PNG')
        img_bytes = buf.getvalue()
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(
            candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=img_bytes, mime_type='image/png'))]))]
        )
        req = CoverRequest(
            title='第一章：辍学',
            prompt='少年王鹏在雨中走出中学铁门，看向镜头。',
            style='realistic_bw',
            text_model='gemini-3.8-flash',
            api_key='offline-placeholder',
            characters=[dict(id='teen', name='少年王鹏', role_description='少年短发', image_base64=image('blue'))],
        )
        with patch('app.publishing._translate_fields', return_value={
            'char_teen': 'short dark hair, round-square teen face',
            'panel_cover_scene': 'Young Wang Peng [Ref 1] walks out of school gate in rain.',
        }) as tr, patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            res = await generate_cover(req)
        self.assertEqual(tr.call_args.args[5], 'gemini-3.8-flash')
        self.assertEqual(tr.call_args.args[7], ['少年王鹏 -> [Ref 1]'])
        contents = client.models.generate_content.call_args.kwargs['contents']
        self.assertIn('[Ref 1]', contents[0])
        self.assertIn('turnaround sheet', contents[0])
        self.assertIn('Reference Image 1 ([Ref 1])', contents[0])
        self.assertIn('[Ref 1] (少年王鹏)', contents[1])
        self.assertEqual(res.reference_manifest[0].character_name, '少年王鹏')
        self.assertEqual(res.reference_manifest[0].reference_number, 1)


class PublishingData(unittest.TestCase):
    def test_old_projects_get_safe_defaults(self):
        p = SeriesProject(name='old', episodes=[dict(id='old', idea='story')])
        self.assertEqual(p.chapters, [])
        self.assertIsNone(p.style_reference)
        self.assertEqual(p.cover.renders, [])

    def test_fields_survive_save_export_import(self):
        with TemporaryDirectory() as d, patch.dict(os.environ, {'KOMA_DATA_DIR': d}):
            p = project()
            p.style_reference = ImageReference(episode_id='a1', render_id='old')
            p = SeriesProject.model_validate(p.model_dump())
            saved = save_project(p, create=True)
            backup = SeriesBackup.model_validate_json(SeriesBackup(project=get_project(saved.id)).model_dump_json())
            restored = save_project(backup.project, create=True)
            self.assertEqual(restored.chapters, saved.chapters)
            self.assertEqual(restored.episodes, saved.episodes)

    def test_dangling_chapters_and_visual_references_are_rejected(self):
        for values in [dict(episodes=[dict(chapter_id='missing')]), dict(style_reference=dict(episode_id='missing', render_id='x')), dict(episodes=[dict(cast_photos={'missing': image()})])]:
            with self.assertRaises(ValidationError):
                SeriesProject(**values)

    def test_episode_cast_photos_survive_roundtrip_backup(self):
        p = SeriesProject(
            characters=[dict(id='w', name='王鹏', image_base64=image('red'))],
            episodes=[dict(cast_ids=['w'], cast_photos={'w': image('blue')})],
        )
        restored = SeriesBackup.model_validate_json(SeriesBackup(project=p).model_dump_json()).project
        self.assertEqual(restored.episodes[0].cast_photos['w'], image('blue'))

    def test_page_and_cover_cast_require_existing_unique_character_ids(self):
        for field in ('page', 'cover'):
            for ids in (['missing'], ['w', 'w']):
                values = dict(characters=[dict(id='w', name='王鹏')])
                if field == 'page':
                    values['episodes'] = [dict(cast_ids=ids)]
                else:
                    values['cover'] = dict(cast_ids=ids)
                with self.assertRaises(ValidationError):
                    SeriesProject(**values)

    def test_book_uses_selected_version_chapter_order_and_explicit_missing_policy(self):
        p = project()
        with self.assertRaisesRegex(ValueError, 'no selected final'):
            book_pages(p, BookRequest(chapter_ids=['a', 'b']))
        pages, missing = book_pages(p, BookRequest(chapter_ids=['b', 'a'], skip_unrendered=True))
        self.assertEqual([page['title'] for page in pages], ['Chapter A', 'Page A', 'Page B'])
        self.assertEqual(pages[1]['image'], image('blue'))
        self.assertEqual(missing, ['Draft'])

    def test_book_does_not_embed_private_prompts_and_escapes_script_markup(self):
        p = project()
        p.episodes[0].title = '</script><script>alert(1)</script>'
        result = export_book(p, BookRequest(chapter_ids=['a'], skip_unrendered=True))
        self.assertNotIn('private-prompt', result)
        self.assertNotIn('<script>alert', result)
        self.assertIn('Test &lt;book&gt;', result)
        payload = re.search(r'id="bookData">(.*?)</script>', result, re.S).group(1)
        self.assertEqual(json.loads(payload)[1]['title'], p.episodes[0].title)
        self.assertIn('mode.value="paged"', result)

    def test_empty_duplicate_and_unknown_chapter_selection_are_rejected(self):
        for ids in [['a', 'a'], ['missing']]:
            with self.assertRaises(ValueError):
                book_pages(project(), BookRequest(chapter_ids=ids, skip_unrendered=True))
        with self.assertRaises(ValidationError):
            BookRequest(chapter_ids=[])
        p = project()
        p.episodes = p.episodes[1:2]
        with self.assertRaisesRegex(ValueError, 'no final comic'):
            book_pages(p, BookRequest(chapter_ids=['a'], skip_unrendered=True))

    def test_prompt_excludes_visual_notes_and_fixed_reference_bloat(self):
        panels = [dict(panel_number=i, phase='Beat', scene_description='scene') for i in range(1, 5)]
        req = ComicGenerateRequest(panels=panels, style_reference_image=image(), identity_reference_image=image(), visual_notes='Fine black lines')
        text = build_comic_prompt(req)
        self.assertNotIn('FIXED VISUAL CONTINUITY', text)
        self.assertNotIn('Fine black lines', text)

    def test_book_endpoint_exports_downloadable_html_and_missing_project_is_404(self):
        with TemporaryDirectory() as d, patch.dict(os.environ, {'KOMA_DATA_DIR': d}):
            client = TestClient(app)
            saved = save_project(project(), create=True)
            response = client.post('/api/series/' + saved.id + '/book', json=dict(chapter_ids=['a', 'b'], skip_unrendered=True))
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIn('attachment;', response.headers['content-disposition'])
            self.assertIn('text/html', response.headers['content-type'])
            self.assertEqual(client.post('/api/series/missing/book', json=dict(chapter_ids=['a'])).status_code, 404)
