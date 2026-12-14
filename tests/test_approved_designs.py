import base64
import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from app.models import ComicGenerateRequest
from app.comic_engine import build_comic_prompt, generate_comic_image
from tests.test_publishing import image


def request(**values):
    data = dict(
        characters=[
            dict(id='w', name='王鹏', role_description='戴黑框眼镜的短发青年', image_base64=image('red')),
            dict(id='c', name='小陈', role_description='留着齐耳短发的女同事', image_base64=image('blue')),
        ],
        panels=[
            dict(
                panel_number=i,
                phase=f'Beat {i}',
                shot_type='中景',
                scene_description='王鹏在办公室门口整理文件。',
                bubbles=[dict(speaker='王鹏', kind='speech', text='早安，方案准备好了。')],
            )
            for i in range(1, 5)
        ],
    )
    data.update(values)
    return ComicGenerateRequest(**data)


class StreamlinedImagePromptContracts(unittest.IsolatedAsyncioTestCase):
    async def test_only_character_photos_are_attached_and_competing_references_are_ignored(self):
        req = request(
            api_key='test-placeholder',
            previous_episode_image=image('yellow'),
            style_reference_image=image('green'),
            identity_reference_image=image('purple'),
            approved_designs=[dict(character_id='w', image_base64=image('black'), notes='old')],
            base_image=image('orange'),
            visual_notes='LEGACY_VISUAL_NOTES',
            series_context=dict(name='story', premise='OLD_PREMISE', previous_episodes=[dict(number=1, title='old', panels=['OLD_DIALOGUE'])]),
        )
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.side_effect = [
            SimpleNamespace(text=json.dumps({
                'char_w': 'Young man with short hair and black-rimmed glasses',
                'char_c': 'Female colleague with chin-length bob hair',
                **{f'panel_{i}_scene': 'Wang Peng arranges documents by the office door.' for i in range(1, 5)},
                **{f'panel_{i}_shot': 'Medium Shot' for i in range(1, 5)},
            })),
            SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]),
        ]
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            result = await generate_comic_image(req)

        self.assertEqual([(m.kind, m.character_id, m.reference_number) for m in result.reference_manifest], [('character', 'w', 1), ('character', 'c', 2)])
        image_call_kwargs = client.models.generate_content.call_args_list[1].kwargs
        contents = image_call_kwargs['contents']
        self.assertEqual(sum(not isinstance(item, str) for item in contents), 2)
        self.assertNotIn('OLD_PREMISE', result.revised_prompt)
        self.assertNotIn('OLD_DIALOGUE', result.revised_prompt)
        self.assertNotIn('LEGACY_VISUAL_NOTES', result.revised_prompt)
        self.assertIn('Wang Peng arranges documents by the office door.', result.revised_prompt)
        self.assertIn('"早安，方案准备好了。"', result.revised_prompt)
        client.close.assert_called()

    async def test_pretranslated_english_fields_skip_extra_translation_call(self):
        req = request(
            api_key='test-placeholder',
            characters=[dict(id='w', name='王鹏', role_description='戴眼镜', role_description_en='Man wearing glasses', image_base64=image('red'))],
            panels=[
                dict(
                    panel_number=i,
                    phase='Beat',
                    shot_type='特写',
                    shot_type_en='Close-Up',
                    scene_description='王鹏推了推眼镜。',
                    scene_description_en='Wang Peng adjusts his glasses.',
                    bubbles=[dict(speaker='王鹏', kind='speech', text='没问题。')],
                )
                for i in range(1, 5)
            ],
        )
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(
            candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]
        )
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            result = await generate_comic_image(req)

        self.assertEqual(client.models.generate_content.call_count, 1)
        self.assertIn('Panel 1 (Close-Up): Wang Peng adjusts his glasses.', result.revised_prompt)
        self.assertIn('Man wearing glasses', result.revised_prompt)
        self.assertIn('"没问题。"', result.revised_prompt)

    async def test_translation_uses_configured_text_model_when_user_edits_chinese_scene(self):
        req = request(api_key='test-placeholder', text_model='custom-translator-model')
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.side_effect = [
            SimpleNamespace(text=json.dumps({
                'char_w': 'Short-haired young man with black glasses',
                'char_c': 'Short-haired woman',
                **{f'panel_{i}_scene': 'Translated English scene' for i in range(1, 5)},
                **{f'panel_{i}_shot': 'Wide Shot' for i in range(1, 5)},
            })),
            SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]),
        ]
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            await generate_comic_image(req)

        self.assertEqual(client.models.generate_content.call_args_list[0].kwargs['model'], 'custom-translator-model')
        self.assertEqual(client.models.generate_content.call_args_list[1].kwargs['model'], 'gemini-2.5-flash-image')
        translate_prompt = client.models.generate_content.call_args_list[0].kwargs['contents'][0]
        self.assertIn('王鹏 -> [Ref 1]', translate_prompt)
        self.assertIn('小陈 -> [Ref 2]', translate_prompt)
        image_contents = client.models.generate_content.call_args_list[1].kwargs['contents']
        self.assertTrue(any(isinstance(x, str) and x.startswith('[Ref 1] (王鹏)') for x in image_contents))
        self.assertTrue(any(isinstance(x, str) and x.startswith('[Ref 2] (小陈)') for x in image_contents))

    def test_build_comic_prompt_stays_concise_without_historical_bloat(self):
        req = request(
            characters=[dict(id='w', name='王鹏', role_description_en='Short black hair, glasses', image_base64=image('red'))],
            panels=[
                dict(panel_number=i, phase='Beat', shot_type_en='Medium Shot', scene_description='站在雨中。', scene_description_en='Standing in rain.', bubbles=[dict(speaker='王鹏', kind='speech', text='下雨了。')])
                for i in range(1, 5)
            ],
        )
        prompt = build_comic_prompt(req)
        self.assertNotIn('IDENTITY PRIORITY', prompt)
        self.assertNotIn('LETTERING CONTRACT', prompt)
        self.assertNotIn('FIXED VISUAL CONTINUITY', prompt)
        self.assertIn('Portrait Likeness', prompt)
        self.assertNotIn('exposed forehead', prompt.lower())
        self.assertIn('- [Ref 1] 王鹏', prompt)
        self.assertIn('Cast in this panel: 王鹏 = [Ref 1]', prompt)
        self.assertIn('pointing to 王鹏 [Ref 1]: "下雨了。"', prompt)
        self.assertIn('Standing in rain.', prompt)
        self.assertIn('"下雨了。"', prompt)

    def test_build_comic_prompt_strips_face_distorting_manga_phrases_when_photos_exist(self):
        req = request(
            characters=[dict(id='w', name='王鹏', image_base64=image('red'))],
            panels=[
                dict(
                    panel_number=i,
                    phase='Beat',
                    shot_type_en='Medium Close-Up',
                    scene_description='王鹏微笑。',
                    scene_description_en='Wang Peng [Ref 1] smiles confidently. Realistic manga ink style, sharp facial contours.',
                )
                for i in range(1, 5)
            ],
        )
        prompt = build_comic_prompt(req)
        self.assertNotIn('manga ink style', prompt.lower())
        self.assertNotIn('sharp facial contours', prompt.lower())
        self.assertIn('Wang Peng [Ref 1] smiles confidently.', prompt)

    def test_style_presets_never_contain_face_or_body_distorting_keywords(self):
        from app.script_engine import STYLE_DESCRIPTIONS
        for key, desc in STYLE_DESCRIPTIONS.items():
            lowered = desc.lower()
            for banned in ('cute', 'kawaii', 'kyoto animation', 'oversized head', 'tiny bod'):
                self.assertNotIn(banned, lowered, f'Style {key} contains {banned}')
        self.assertIn('realistic_bw', STYLE_DESCRIPTIONS)

    def test_monochrome_styles_lock_out_color_and_neutralize_stray_hues(self):
        for style in ('realistic_bw', 'manga_bw'):
            req = request(
                style=style,
                characters=[dict(id='w', name='王鹏', image_base64=image('red'))],
                panels=[
                    dict(
                        panel_number=i,
                        phase='Beat',
                        shot_type_en='Medium Shot',
                        scene_description='王鹏穿深蓝西装坐在红木桌旁。',
                        scene_description_en='Wang Peng [Ref 1] wears a tailored dark navy suit beside a polished mahogany table holding a blue folder.',
                    )
                    for i in range(1, 5)
                ],
            )
            prompt = build_comic_prompt(req)
            self.assertIn('STRICT HIGH-CONTRAST BLACK-AND-WHITE MONOCHROME ONLY', prompt)
            self.assertIn('STRICT ACHROMATIC MONOCHROME', prompt)
            self.assertNotIn('navy', prompt.lower())
            self.assertNotIn('mahogany', prompt.lower())
            self.assertNotIn('blue folder', prompt.lower())

        color_req = request(style='realistic_color')
        color_prompt = build_comic_prompt(color_req)
        self.assertNotIn('STRICT HIGH-CONTRAST BLACK-AND-WHITE MONOCHROME ONLY', color_prompt)

    async def test_translation_prompt_for_monochrome_omits_exposed_forehead_and_bans_hues(self):
        req = request(api_key='test-placeholder', style='realistic_bw')
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.side_effect = [
            SimpleNamespace(text=json.dumps({
                'char_w': 'Short hair and black glasses',
                'char_c': 'Bob hair',
                **{f'panel_{i}_scene': 'Wang Peng [Ref 1] stands by the window.' for i in range(1, 5)},
                **{f'panel_{i}_shot': 'Medium Shot' for i in range(1, 5)},
            })),
            SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]),
        ]
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            await generate_comic_image(req)

        translate_prompt = client.models.generate_content.call_args_list[0].kwargs['contents'][0]
        self.assertNotIn('exposed forehead', translate_prompt.lower())
        self.assertIn('Monochrome B&W rule', translate_prompt)
        img_contents = client.models.generate_content.call_args_list[1].kwargs['contents']
        self.assertIn('solid pitch-black dark fills', img_contents[1])

    async def test_turnaround_generation_builds_3view_sheet_and_keeps_monochrome_strict(self):
        from app.models import TurnaroundRequest
        from app.comic_engine import generate_character_turnaround

        req = TurnaroundRequest(
            character_id='w',
            character_name='王鹏',
            role_description_en='Short black hair, mature executive',
            image_base64=image('red'),
            style='realistic_bw',
            api_key='test-placeholder',
            model='gemini-3-pro-image',
        )
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(
            candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]
        )
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            resp = await generate_character_turnaround(req)

        self.assertEqual(resp.status, 'success')
        self.assertTrue(resp.image_url.startswith('data:image/png;base64,'))
        self.assertIn('3-view character turnaround model sheet', resp.revised_prompt)
        self.assertIn('STRICT HIGH-CONTRAST BLACK-AND-WHITE MONOCHROME ONLY', resp.revised_prompt)
        self.assertIn('90-degree side profile', resp.revised_prompt)
        kwargs = client.models.generate_content.call_args.kwargs
        self.assertEqual(kwargs['model'], 'gemini-3-pro-image')
        self.assertEqual(kwargs['config'].image_config.aspect_ratio, '16:9')
        client.close.assert_called_once()

    async def test_turnaround_rejects_imagen_models(self):
        from app.models import TurnaroundRequest
        from app.comic_engine import generate_character_turnaround

        req = TurnaroundRequest(character_name='王鹏', image_base64=image('red'), model='imagen-3.0-generate-002')
        with self.assertRaises(ValueError):
            await generate_character_turnaround(req)

    def test_build_comic_prompt_strips_jaw_sharpening_and_manhua_ceo_cliches(self):
        req = request(
            characters=[dict(id='w', name='王鹏', image_base64=image('red'))],
            panels=[
                dict(
                    panel_number=i,
                    phase='Beat',
                    shot_type_en='Medium Close-Up',
                    scene_description='王鹏微微一笑。',
                    scene_description_en='Wang Peng [Ref 1] has his gaze sharp and a sardonic smile, casting shadows across his sharp jaw and angular chin.',
                )
                for i in range(1, 5)
            ],
        )
        prompt = build_comic_prompt(req)
        self.assertNotIn('sharp jaw', prompt.lower())
        self.assertNotIn('angular chin', prompt.lower())
        self.assertNotIn('gaze sharp', prompt.lower())
        self.assertNotIn('sardonic', prompt.lower())
        self.assertIn('across his jaw and chin', prompt.lower())
        self.assertIn('corner watermarks', prompt.lower())

    async def test_turnaround_supports_age_stage_deaging_with_translated_notes(self):
        from app.models import TurnaroundRequest
        from app.comic_engine import generate_character_turnaround

        req = TurnaroundRequest(
            character_name='王鹏',
            age_stage='teen',
            custom_notes='穿蓝白高中校服，短发',
            image_base64=image('red'),
            style='realistic_bw',
            api_key='test-placeholder',
        )
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.side_effect = [
            SimpleNamespace(text=json.dumps({'custom_notes': 'Wearing blue-and-white high school uniform, short hair'})),
            SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]),
        ]
        with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
            resp = await generate_character_turnaround(req)

        self.assertEqual(resp.status, 'success')
        self.assertIn('Adolescent / Student age', resp.revised_prompt)
        self.assertIn('15–17 years old', resp.revised_prompt)
        self.assertIn('SOLID PITCH-BLACK INK', resp.revised_prompt)
        self.assertIn('NEVER enlarge eyes', resp.revised_prompt)
        self.assertIn('V-chin', resp.revised_prompt)
        self.assertIn('Wearing blue-and-white high school uniform, short hair', resp.revised_prompt)
        for wang_peng_overfit in ('narrow/', 'mildly lidded', 'flat-mild', 'side-part', 'rounded chin'):
            self.assertNotIn(wang_peng_overfit, resp.revised_prompt.lower())

    async def test_single_panel_generation_filters_cast_omits_unsupported_media_resolution_and_excludes_text(self):
        from app.models import PanelGenerateRequest, PanelScript
        from app.comic_engine import generate_single_panel

        req = PanelGenerateRequest(
            panel=PanelScript(
                panel_number=2,
                phase='Beat 2',
                shot_type='特写',
                scene_description='史密斯总点头赞叹。',
                bubbles=[dict(speaker='史密斯总', kind='speech', text='太棒了！')],
            ),
            characters=[
                dict(id='w', name='王鹏', role_description='销售总监', image_base64=image('red')),
                dict(id='s', name='史密斯总', role_description='客户高管', image_base64=image('blue')),
            ],
            style='realistic_bw',
            api_key='test-placeholder',
            model='gemini-3-pro-image',
        )
        raw = base64.b64decode(image().split(',', 1)[1])
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(
            candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=raw, mime_type='image/png'))]))]
        )
        with patch('app.comic_engine._translate_fields', return_value={'char_w': 'Executive', 'char_s': 'Client', 'panel_scene': 'Mr. Smith nods.', 'panel_shot': 'Close-Up'}):
            with patch('app.client_factory.create_genai_client', return_value=(client, 'test')):
                resp = await generate_single_panel(req)

        self.assertEqual(resp.status, 'success')
        self.assertEqual(resp.panel_number, 2)
        self.assertTrue(resp.image_url.startswith('data:image/jpeg;base64,'))
        self.assertEqual([(m.character_name, m.reference_number) for m in resp.reference_manifest], [('史密斯总', 1)])
        self.assertIn('PURE ARTWORK ONLY: draw ZERO speech balloons', resp.revised_prompt)
        self.assertIn('top 25% of the frame', resp.revised_prompt)
        kwargs = client.models.generate_content.call_args.kwargs
        self.assertIsNone(kwargs['config'].media_resolution)
        self.assertEqual(sum(not isinstance(item, str) for item in kwargs['contents']), 1)

    def test_compose_comic_page_renders_grid_and_vertical_with_bubbles_and_sfx(self):
        from app.models import ComicComposeRequest, PanelScript
        from app.comic_engine import compose_comic_page

        panels = [
            PanelScript(
                panel_number=i,
                phase=f'Beat {i}',
                shot_type='Medium Shot',
                scene_description=f'Scene {i}',
                bubbles=[dict(speaker='王鹏', kind='speech' if i % 2 else 'shout', text='中文对话气泡排版测试！')] if i != 3 else [],
                sound_effect='哗啦——' if i == 3 else None,
            )
            for i in range(1, 5)
        ]
        artworks = [image('red'), image('blue'), image('green'), image('yellow')]
        grid_resp = compose_comic_page(ComicComposeRequest(panels=panels, panel_artworks=artworks, layout='grid', style='realistic_bw'))
        self.assertEqual(grid_resp.status, 'success')
        self.assertTrue(grid_resp.image_url.startswith('data:image/jpeg;base64,'))
        self.assertEqual(len(grid_resp.panel_artworks), 4)

        vert_resp = compose_comic_page(ComicComposeRequest(panels=panels, panel_artworks=artworks, layout='vertical', style='realistic_bw'))
        self.assertEqual(vert_resp.status, 'success')
        self.assertTrue(vert_resp.image_url.startswith('data:image/jpeg;base64,'))
