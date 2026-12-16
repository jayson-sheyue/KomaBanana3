import json
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import MagicMock, patch
from pydantic import ValidationError
from fastapi.testclient import TestClient
from app.main import app
from app.models import CharacterRef, PanelScript, ScriptResponse, ScriptRequest, ComicGenerateRequest, PanelGenerateRequest
from app.script_engine import generate_script_llm
from app.comic_engine import build_comic_prompt, build_single_panel_prompt, comic_geometry, generate_single_panel
from app.series_store import SeriesProject
from app.character_labels import (
    source_character_labels, apply_character_labels,
    source_character_appearance_quotes, apply_character_appearance_quotes,
    recover_character_appearance_quotes,
)


def panels(count):
    return [dict(panel_number=i, phase=f'Beat {i}', scene_description='王鹏站在教室门口。', scene_description_en='Wang Peng stands by the classroom door.', shot_type='中景', shot_type_en='Medium Shot', bubbles=[dict(speaker='王鹏', kind='thought', text='我还没想好。')]) for i in range(1, count + 1)]


class MultiPanelContracts(unittest.TestCase):
    def test_all_counts_pass_script_generation_and_render_contracts(self):
        with patch.dict(os.environ, {}, clear=True):
            for count in (4, 6, 8, 12):
                with self.subTest(count=count):
                    response = generate_script_llm(ScriptRequest(prompt='排版示例', panel_count=count))
                    self.assertEqual(len(response.panels), count)
                    req = ComicGenerateRequest(panels=panels(count), panel_count=count, layout='grid')
                    columns, rows, ratio = comic_geometry(req)
                    self.assertEqual(columns * rows, count)
                    self.assertIn(f'EXACTLY {count} panels', build_comic_prompt(req))

    def test_script_model_receives_count_and_english_visual_contract(self):
        for count in (6, 8, 12):
            client = MagicMock()
            client.models.generate_content.return_value.text = json.dumps(dict(title='门口', synopsis='王鹏犹豫。', panels=panels(count), character_appearance_quotes={}), ensure_ascii=False)
            with self.subTest(count=count), patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
                result = generate_script_llm(ScriptRequest(prompt='这一页只画犹豫。', panel_count=count, api_key='offline-key'))
                self.assertEqual(len(result.panels), count)
                self.assertEqual(result.panels[-1].bubbles[0].kind, 'thought')
                direction = client.models.generate_content.call_args.kwargs['config'].system_instruction
                self.assertIn(f'EXACTLY {count}', direction)
                self.assertIn('scene_description_en', direction)
                self.assertIn('sound_effect', direction)

    def test_wrong_model_count_fails_instead_of_silently_cutting_or_padding(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps(dict(title='x', synopsis='x', panels=panels(4)))
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            with self.assertRaisesRegex(RuntimeError, 'Requested 8 panels'):
                generate_script_llm(ScriptRequest(prompt='x', api_key='offline-key', panel_count=8))

    def test_bad_counts_and_duplicate_or_out_of_order_numbers_are_rejected(self):
        for count in (3, 5, 9, 13):
            with self.subTest(count=count), self.assertRaises(ValidationError):
                ScriptRequest(prompt='x', panel_count=count)
        bad = panels(8)
        bad[-1]['panel_number'] = 7
        with self.assertRaises(ValidationError):
            ComicGenerateRequest(panels=bad)
        with self.assertRaises(ValidationError):
            ComicGenerateRequest(panels=panels(8), panel_count=6)
        with self.assertRaises(ValidationError):
            ScriptResponse(title='x', synopsis='x', panels=panels(5))

    def test_balloons_route_speakers_without_rendering_metadata_as_dialogue(self):
        panel = PanelScript(panel_number=1, phase='beat', scene_description='Wang Peng stops at the door.', bubbles=[
            dict(speaker='王鹏', kind='speech', text='王鹏：明天再说。'),
            dict(speaker='王鹏', kind='thought', text='“王鹏：内心独白：我还不敢开门。”'),
        ])
        self.assertEqual(panel.bubbles[0].text, '明天再说。')
        self.assertEqual(panel.bubbles[1].text, '我还不敢开门。')
        req = ComicGenerateRequest(panels=[panel.model_copy(update={'panel_number': i}) for i in range(1, 5)])
        prompt = build_comic_prompt(req)
        self.assertIn('speech balloon with tail pointing to 王鹏: "明天再说。"', prompt)
        self.assertIn('cloud thought balloon with bubble trail pointing to 王鹏: "我还不敢开门。"', prompt)
        self.assertNotIn('"王鹏：', prompt)
        self.assertNotIn('"内心独白', prompt)

    def test_legacy_backup_migrates_names_and_thoughts_without_losing_old_source(self):
        old = PanelScript(panel_number=1, phase='起', scene_description='门口', speech_bubble='王鹏（内心独白）：我不能就这样走。')
        self.assertEqual(old.bubbles[0].speaker, '王鹏')
        self.assertEqual(old.bubbles[0].kind, 'thought')
        self.assertEqual(old.bubbles[0].text, '我不能就这样走。')
        self.assertIn('内心独白', old.speech_bubble)
        removed = old.model_dump()
        removed['bubbles'] = []
        self.assertEqual(PanelScript.model_validate(removed).bubbles, [])
        project = SeriesProject.model_validate({'name': '旧作品', 'episodes': [{'script': dict(title='旧稿', synopsis='旧情节', panels=[{**old.model_dump(), 'panel_number': i} for i in range(1, 5)])}]})
        self.assertEqual(project.episodes[0].panel_count, 4)
        self.assertEqual(len(project.episodes[0].script.panels), 4)

    def test_empty_draft_balloons_can_autosave_and_real_colons_are_preserved(self):
        panel = PanelScript(panel_number=1, phase='beat', scene_description='x', bubbles=[dict(speaker='王鹏', text=''), dict(speaker='王鹏', text='价格：三百。')])
        self.assertEqual(panel.bubbles[1].text, '价格：三百。')
        from app.dialogue import clean_balloon_text
        self.assertEqual(clean_balloon_text('内心的想法很复杂。', '王鹏'), '内心的想法很复杂。')
        self.assertEqual(clean_balloon_text('Thoughtful people listen.', '王鹏'), 'Thoughtful people listen.')
        self.assertEqual(len(panel.bubbles), 2)
        prompt = build_comic_prompt(ComicGenerateRequest(panels=[panel.model_copy(update={'panel_number': i}) for i in range(1, 5)]))
        self.assertNotIn('""', prompt)

    def test_sound_effect_mode_controls_sfx_guidelines(self):
        req = ComicGenerateRequest(panels=panels(8), layout='grid')
        prompt = build_comic_prompt(req)
        self.assertIn('Keep sound effects sparse', prompt)
        silent = build_comic_prompt(req.model_copy(update={'sound_effect_mode': 'none'}))
        self.assertIn('Do not draw any sound-effect lettering', silent)
        self.assertNotIn('Keep sound effects sparse', silent)

    def test_eight_panel_page_and_balloon_metadata_roundtrip_through_backup(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {'KOMA_DATA_DIR': directory}), TestClient(app) as client:
            project = client.post('/api/series', json={'name': '王鹏', 'episodes': [{'panel_count': 8, 'sound_effect_mode': 'none', 'script': dict(title='门口', synopsis='犹豫', panels=panels(8))}]}).json()
            backup = client.get('/api/series/' + project['id'] + '/export').json()
            copied = client.post('/api/series/import', json=backup)
            self.assertEqual(copied.status_code, 200, copied.text)
            episode = copied.json()['episodes'][0]
            self.assertEqual(episode['panel_count'], 8)
            self.assertEqual(episode['sound_effect_mode'], 'none')
            self.assertEqual(episode['script']['panels'][7]['bubbles'][0]['speaker'], '王鹏')


class ImageRequestContract(unittest.IsolatedAsyncioTestCase):
    async def test_each_independent_panel_sdk_request_uses_the_same_fixed_outfits(self):
        import base64
        from types import SimpleNamespace
        from tests.test_publishing import image
        client = MagicMock()
        png = base64.b64decode(image('white').split(',', 1)[1])
        client.models.generate_content.return_value = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=png, mime_type='image/png'))]))])
        page = WardrobeContracts.page()
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            for panel in page:
                await generate_single_panel(PanelGenerateRequest(panel=panel, page_panels=page, characters=WardrobeContracts.cast(), style='realistic_color', api_key='offline-key'))
        self.assertEqual(client.models.generate_content.call_count, 8)
        for call in client.models.generate_content.call_args_list:
            prompt = call.kwargs['contents'][0]
            for outfit in WardrobeContracts.outfits.values():
                self.assertIn('FIXED OUTFIT = ' + outfit, prompt)

    async def test_twelve_panel_geometry_and_balloon_metadata_reach_the_sdk(self):
        from types import SimpleNamespace
        from app.comic_engine import generate_comic_image
        client = MagicMock()
        client.models.generate_content.return_value = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=b'image', mime_type='image/png'))]))])
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            response = await generate_comic_image(ComicGenerateRequest(api_key='offline-key', panels=panels(12), layout='grid'))
        kwargs = client.models.generate_content.call_args.kwargs
        self.assertEqual(kwargs['config'].image_config.aspect_ratio, '3:4')
        self.assertIn('EXACTLY 12 panels arranged in 3 columns and 4 rows', kwargs['contents'][0])
        self.assertIn('cloud thought balloon', kwargs['contents'][0])
        self.assertEqual(len(response.panels_meta), 12)
        client.close.assert_called_once()


class WardrobeContracts(unittest.TestCase):
    outfits = {
        'w': 'White long-sleeve button-down shirt, dark straight trousers, black shoes; no jacket, no tie.',
        'm': 'Light short-sleeve blouse, dark knee-length skirt, dark flat shoes; no jacket.',
        '店员': 'Plain dark apron over a white shirt, dark trousers and dark shoes.',
    }

    @staticmethod
    def cast():
        return [CharacterRef(id='w', name='王鹏'), CharacterRef(id='m', name='小美')]

    @classmethod
    def page(cls):
        return [PanelScript(panel_number=i, phase='Beat', character_ids=['w', 'm'],
                            scene_description='王鹏和小美在门口。',
                            scene_description_en='Wang Peng and Xiao Mei stand by the door.' if i == 1 else 'Wang Peng wears a leather jacket and tie.',
                            character_outfits=cls.outfits) for i in range(1, 9)]

    def test_script_copies_one_authoritative_outfit_table_into_every_panel(self):
        data = dict(title='门口', synopsis='相遇', character_outfits=self.outfits, panels=panels(8), character_appearance_quotes={})
        # A stray panel-local outfit must not replace the page's canonical table.
        data['panels'][3]['character_outfits'] = {'w': 'Leather jacket and a tie.'}
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps(data, ensure_ascii=False)
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            result = generate_script_llm(ScriptRequest(prompt='门口相遇', panel_count=8, api_key='offline-key', characters=self.cast()))
        for panel in result.panels:
            self.assertEqual(panel.character_outfits, self.outfits)
        instruction = client.models.generate_content.call_args.kwargs['config'].system_instruction
        self.assertIn('Repeat the SAME outfit details verbatim', instruction)
        self.assertIn('Do not invent costume changes', instruction)

    def test_fixed_outfits_override_conflicting_panel_directions_in_both_render_modes(self):
        page = self.page()
        # Even a conflicting panel-local table must resolve to the page's first table.
        page[-1].character_outfits = {'w': 'Leather jacket and a tie.'}
        prompts = [build_single_panel_prompt(PanelGenerateRequest(panel=p, page_panels=page, characters=self.cast(), style='realistic_color'))[0] for p in page]
        locks = [p.split('Page wardrobe lock', 1)[1].split('\n\nStrict rules:', 1)[0] for p in prompts]
        self.assertEqual(len(set(locks)), 1)
        whole = build_comic_prompt(ComicGenerateRequest(panels=page, characters=self.cast(), style='realistic_color'))
        for outfit in self.outfits.values():
            self.assertEqual(whole.count('FIXED OUTFIT = ' + outfit), 8)
            self.assertIn('FIXED OUTFIT = ' + outfit, prompts[-1])
        self.assertIn('takes precedence over conflicting clothing', prompts[-1])

    def test_legacy_first_appearance_anchor_is_shared_even_for_late_redraws(self):
        page = self.page()
        for panel in page:
            panel.character_outfits = {}
        page[0].scene_description_en = 'Wang Peng wears a white shirt and dark trousers.'
        locks = []
        for panel in page:
            prompt, _ = build_single_panel_prompt(PanelGenerateRequest(panel=panel, page_panels=page, characters=self.cast(), style='realistic_color'))
            locks.append(prompt.split('Page wardrobe lock', 1)[1].split('\n\nStrict rules:', 1)[0])
        self.assertEqual(len(set(locks)), 1)
        self.assertIn('white shirt and dark trousers', locks[-1])
        self.assertNotIn('leather jacket', locks[-1])

    def test_wardrobe_does_not_attach_photos_of_absent_characters_or_leak_global_ref_tags(self):
        cast = [c.model_copy(update={'image_base64': 'photo'}) for c in self.cast()]
        page = self.page()
        page[-1].character_ids = ['m']
        page[-1].scene_description = '小美独自站在门口。'
        page[-1].scene_description_en = 'Xiao Mei [Ref 2] stands alone.'
        prompt, local = build_single_panel_prompt(PanelGenerateRequest(panel=page[-1], page_panels=page, characters=cast))
        self.assertEqual([c.id for c in local], ['m'])
        self.assertIn('Xiao Mei [Ref 1]', prompt)
        self.assertNotIn('[Ref 2]', prompt)
        self.assertIn('this table does not add cast members', prompt)

    def test_outfits_survive_save_and_backup_import(self):
        script = ScriptResponse(title='门口', synopsis='相遇', panels=self.page())
        with TemporaryDirectory() as directory, patch.dict(os.environ, {'KOMA_DATA_DIR': directory}), TestClient(app) as client:
            created = client.post('/api/series', json={'name': '衣着测试', 'episodes': [{'panel_count': 8, 'script': script.model_dump()}]}).json()
            backup = client.get('/api/series/' + created['id'] + '/export').json()
            imported = client.post('/api/series/import', json=backup)
            self.assertEqual(imported.status_code, 200, imported.text)
            for panel in imported.json()['episodes'][0]['script']['panels']:
                self.assertEqual(panel['character_outfits'], self.outfits)


class VerbatimCharacterContracts(unittest.TestCase):
    phrase = '身穿挺括白衬衫与紧绷深黑马甲的少年王鹏'

    def test_eight_generated_scenes_restore_the_exact_source_phrase_not_model_paraphrases(self):
        original_scenes = [
            '少年王鹏站在茶几旁，大老板上下打量着他。',
            '王鹏把酒水单推到茶几中央。',
            '身穿黑西装的少年王鹏俯身。',
            '几名跟班起哄，少年王鹏静立一旁。',
            '他立刻递上签单夹。',
            self.phrase + '接过酒水单。',
            '他靠在走廊墙壁上喘气。',
            '王鹏低声怪笑。',
        ]
        page = [{**p, 'scene_description': scene, 'scene_description_en': 'The boy acts calmly.',
                 'character_ids': None,
                 'bubbles': [dict(speaker='少年王鹏', text='老板大气！')]} for p, scene in zip(panels(8), original_scenes)]
        data = dict(title='初战告捷', synopsis='三瓶洋酒大单', panels=page,
                    character_labels={'w': '穿白衬衣和黑背心的王鹏'}, character_appearance_quotes={})
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps(data, ensure_ascii=False)
        source = '少年王鹏（十八岁）。\n' + '\n\n'.join(self.phrase + '完成本格动作。' for _ in range(8))
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            result = generate_script_llm(ScriptRequest(prompt=source, panel_count=8, api_key='offline-key', characters=[CharacterRef(id='w', name='少年王鹏')]))
        for panel in result.panels:
            self.assertEqual(panel.character_labels, {'w': self.phrase})
            self.assertEqual(panel.scene_description.count(self.phrase), 1)
            self.assertIn(self.phrase, panel.scene_description_en)
            self.assertNotIn('黑西装', panel.scene_description)
            self.assertEqual(panel.bubbles[0].speaker, '少年王鹏')
            self.assertEqual(panel.bubbles[0].text, '老板大气！')
        self.assertIn(self.phrase, client.models.generate_content.call_args.kwargs['config'].system_instruction)
        # Re-applying the rule must not double-prefix an already-correct name.
        repeated = apply_character_labels(result.panels, [CharacterRef(id='w', name='少年王鹏')], source, {'w': self.phrase})
        self.assertEqual([p.model_dump() for p in repeated], [p.model_dump() for p in result.panels])

    def test_extraction_works_with_library_name_without_age_prefix_and_ignores_invented_labels(self):
        for name in ['少年王鹏', '王鹏']:
            cast = [CharacterRef(id='w', name=name)]
            result = source_character_labels(self.phrase + '站在门口。', cast, {'w': '穿深色西服的王鹏'})
            self.assertEqual(result, {'w': self.phrase})
        self.assertEqual(source_character_labels('王鹏站在门口。', [CharacterRef(id='w', name='王鹏')], {'w': self.phrase}), {})

    def test_appearance_locks_do_not_add_the_lead_to_an_absent_shot_or_change_customer_dialogue(self):
        cast = [CharacterRef(id='w', name='少年王鹏'), CharacterRef(id='boss', name='大老板')]
        page = [PanelScript(panel_number=i, phase='Beat', scene_description='大老板看着酒单。', character_ids=['boss'], bubbles=[dict(speaker='大老板', text='小子，胆子不小啊！')]) for i in range(1, 5)]
        page[0].scene_description = '王鹏递上酒单。'
        page[0].character_ids = ['w', 'boss']
        out = apply_character_labels(page, cast, self.phrase + '只在第一格出场。', {'w': self.phrase})
        self.assertIn(self.phrase, out[0].scene_description)
        for panel in out[1:]:
            self.assertEqual(panel.character_labels, {})
            self.assertNotIn(self.phrase, panel.scene_description)
        for panel in out:
            self.assertEqual(panel.bubbles[0].speaker, '大老板')
            self.assertEqual(panel.bubbles[0].text, '小子，胆子不小啊！')

    def test_source_lock_survives_backup_and_reaches_both_image_prompts_even_if_english_is_shortened(self):
        cast = [CharacterRef(id='w', name='少年王鹏')]
        page = [PanelScript(panel_number=i, phase='Beat', character_ids=['w'], scene_description=self.phrase + '站在门口。',
                            scene_description_en='The boy stands at the door.', character_labels={'w': self.phrase}) for i in range(1, 9)]
        script = ScriptResponse(title='原文称谓', synopsis='保留衣着', panels=page)
        with TemporaryDirectory() as directory, patch.dict(os.environ, {'KOMA_DATA_DIR': directory}), TestClient(app) as client:
            created = client.post('/api/series', json={'name': '称谓测试', 'episodes': [{'panel_count': 8, 'script': script.model_dump()}]}).json()
            backup = client.get('/api/series/' + created['id'] + '/export').json()
            imported = client.post('/api/series/import', json=backup).json()
            restored = ScriptResponse.model_validate(imported['episodes'][0]['script'])
        for panel in restored.panels:
            self.assertEqual(panel.character_labels, {'w': self.phrase})
            prompt, _ = build_single_panel_prompt(PanelGenerateRequest(panel=panel, page_panels=restored.panels, characters=cast))
            self.assertIn(self.phrase, prompt)
            self.assertIn('highest priority', prompt)
        whole = build_comic_prompt(ComicGenerateRequest(panels=restored.panels, characters=cast))
        for segment in whole.split('Panel ')[1:]:
            self.assertIn(self.phrase, segment)


class GeneralAppearanceContracts(unittest.TestCase):
    def test_quote_formatting_is_aligned_to_original_punctuation_and_spacing(self):
        source = '小林（26岁），戴银框眼镜，穿浅灰针织衫。'
        quotes, corrections = recover_character_appearance_quotes(source, [CharacterRef(id='lin', name='小林')],
            {'lin': ['小林(26岁)', '戴 银框 眼镜', '“穿浅灰针织衫”']}, [])
        self.assertEqual(corrections, 3)
        for original in ['小林（26岁）', '戴银框眼镜', '穿浅灰针织衫']:
            self.assertIn(original, quotes['lin'])
        self.assertTrue(all(quote in source for values in quotes.values() for quote in values))

    def test_malformed_optional_quote_metadata_uses_source_clauses_without_inventing_traits(self):
        source = '小林戴银框眼镜。'
        cast = [CharacterRef(id='lin', name='小林')]
        for proposed in [None, [], {'lin': None}, {'lin': '戴银框眼镜'}, {'invented-role-id': ['满脸胡须']}]:
            with self.subTest(proposed=proposed):
                quotes, corrections = recover_character_appearance_quotes(source, cast, proposed, [])
                self.assertGreater(corrections, 0)
                self.assertTrue(any('戴银框眼镜' in quote for quote in quotes['lin']))
                self.assertTrue(all(quote in source for values in quotes.values() for quote in values))

    def test_script_endpoint_returns_complete_panels_when_only_appearance_quotes_need_repair(self):
        client = MagicMock()
        page = [{**p, 'scene_description': '小林递出文件。', 'character_ids': ['lin']} for p in panels(8)]
        client.models.generate_content.return_value.text = json.dumps(dict(title='交接', synopsis='递出文件', panels=page,
            character_appearance_quotes={'lin': ['穿浅灰色毛衣']}), ensure_ascii=False)
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')), TestClient(app) as api:
            response = api.post('/api/script/generate', json={'prompt': '小林戴银框眼镜，穿浅灰针织衫。', 'characters': [{'id': 'lin', 'name': '小林'}], 'panel_count': 8, 'api_key': 'offline-key'})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(len(response.json()['panels']), 8)
        self.assertEqual(response.json()['appearance_corrections'], 1)
        self.assertEqual(client.models.generate_content.call_count, 1)
        for panel in response.json()['panels']:
            self.assertIn('穿浅灰针织衫', panel['scene_description'])

    def test_generation_recovers_paraphrased_quotes_without_losing_panels_or_calling_model_again(self):
        cast = [CharacterRef(id='lin', name='小林')]
        source = '小林（26岁），戴银框眼镜，穿浅灰针织衫。客户为普通临时配角。小林递出文件。'
        page = [{**p, 'character_ids': ['lin'], 'temporary_people': ['客户'], 'scene_description': '小林递出文件。',
                 'scene_description_en': 'Lin hands over a document.', 'bubbles': [dict(speaker='小林', text='请过目。')]} for p in panels(8)]
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps(dict(title='文件', synopsis='递交文件', panels=page,
            character_appearance_quotes={'lin': ['26岁的女士', '银色眼镜', '浅灰色毛衣'], '客户': ['三十岁的男人']}), ensure_ascii=False)
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            result = generate_script_llm(ScriptRequest(prompt=source, characters=cast, panel_count=8, api_key='offline-key'))
        self.assertEqual(client.models.generate_content.call_count, 1)
        self.assertEqual(result.source, 'live')
        self.assertEqual(result.appearance_corrections, 4)
        self.assertEqual(len(result.panels), 8)
        for panel in result.panels:
            for expected in ['小林（26岁）', '戴银框眼镜', '穿浅灰针织衫']:
                self.assertIn(expected, panel.scene_description)
            for excerpts in panel.character_appearance_quotes.values():
                self.assertTrue(all(quote in source for quote in excerpts))
            self.assertNotIn('三十岁的男人', str(panel.character_appearance_quotes))
            self.assertEqual(panel.bubbles[0].text, '请过目。')

    def test_customer_likeness_exclusions_and_final_expressions_are_not_lead_appearance(self):
        source = ('少年王鹏（十八岁），严格按少年王鹏的参考照片保持面部特征，身穿挺括白衬衫与紧绷深黑马甲。'
                  '包厢内的醉酒大老板（中年男性、佩戴名表、神态嚣张）及同桌几名陪笑的跟班均为普通临时配角（不要用少年王鹏的长相）。'
                  '特写走廊灯光下的少年王鹏，嘴角咧开一个张扬又带着少年气的弧度。')
        quotes = source_character_appearance_quotes(source, [CharacterRef(id='w', name='少年王鹏')], {})
        self.assertIn('少年王鹏（十八岁）', quotes['w'])
        self.assertIn('严格按少年王鹏的参考照片保持面部特征', quotes['w'])
        self.assertIn('身穿挺括白衬衫与紧绷深黑马甲', quotes['w'])
        for quote in quotes['w']:
            self.assertNotIn('大老板', quote)
            self.assertNotIn('嘴角咧开', quote)

    def test_missing_inventory_is_rejected_instead_of_silently_returning_shortened_scenes(self):
        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps(dict(title='相遇', synopsis='递交文件', panels=panels(4)))
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            with self.assertRaisesRegex(RuntimeError, '原文清单'):
                generate_script_llm(ScriptRequest(prompt='客户是一位中年女性，头发盘起，穿深蓝色套装。', panel_count=4, api_key='offline-key'))

    def test_generation_preserves_full_inventories_for_different_episodes_and_all_panel_counts(self):
        cast = [CharacterRef(id='lin', name='小林')]
        cases = [
            ('小林（26岁），齐耳短发，戴银框眼镜，穿浅灰针织衫。客户是一位中年女性，头发盘起，穿深蓝色套装。',
             {'lin': ['小林（26岁）', '齐耳短发', '戴银框眼镜', '穿浅灰针织衫'], '客户': ['中年女性', '头发盘起', '穿深蓝色套装']}),
            ('小林身穿墨绿色长裙，留银白长发。客户是一位老年男性，留山羊胡，穿亚麻西服。',
             {'lin': ['身穿墨绿色长裙', '银白长发'], '客户': ['老年男性', '山羊胡', '亚麻西服']}),
        ]
        for count in (4, 6, 8, 12):
            for episode_index, (source, expected) in enumerate(cases):
                with self.subTest(count=count, episode=episode_index):
                    page = [{**p, 'character_ids': ['lin'], 'temporary_people': ['客户'], 'scene_description': '她递出文件，对方接过。',
                             'scene_description_en': 'She hands over the document.', 'character_appearance_quotes': {'lin': ['invented panel-local appearance']}}
                            for p in panels(count)]
                    client = MagicMock()
                    client.models.generate_content.return_value.text = json.dumps(dict(title='相遇', synopsis='递交文件', panels=page, character_appearance_quotes=expected), ensure_ascii=False)
                    with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
                        result = generate_script_llm(ScriptRequest(prompt=source, characters=cast, panel_count=count, api_key='offline-key'))
                    instruction = client.models.generate_content.call_args.kwargs['config'].system_instruction
                    self.assertIn('EVERY episode and EVERY character', instruction)
                    self.assertIn('only ONCE', instruction)
                    for panel in result.panels:
                        for key, excerpts in expected.items():
                            for excerpt in excerpts:
                                self.assertIn(excerpt, panel.character_appearance_quotes[key])
                                self.assertIn(excerpt, panel.scene_description)
                                self.assertIn(excerpt, panel.scene_description_en)
                        self.assertNotIn('invented panel-local appearance', str(panel.model_dump()))
                        if episode_index:
                            self.assertNotIn('浅灰针织衫', str(panel.model_dump()))
                    # The general inventory travels through the same saved-script
                    # and backup schemas, including unregistered temporary roles.
                    saved = SeriesProject.model_validate({'name': '外貌引用', 'episodes': [{'panel_count': count, 'script': result.model_dump()}]})
                    restored = SeriesProject.model_validate_json(saved.model_dump_json())
                    self.assertEqual(restored.episodes[0].script, result)

    def test_extracts_appearance_once_without_the_old_clothing_prefix_pattern(self):
        cast = [CharacterRef(id='lin', name='小林'), CharacterRef(id='chen', name='小陈')]
        source = '小林（26岁），齐耳短发，戴银框眼镜，穿浅灰针织衫。小陈：高个子，右眉有疤，黑色长风衣。\n小林递出文件，小陈转身。'
        quotes = source_character_appearance_quotes(source, cast, {})
        for fragment in ['小林（26岁）', '齐耳短发', '戴银框眼镜', '穿浅灰针织衫']:
            self.assertTrue(any(fragment in quote for quote in quotes['lin']), fragment)
        for fragment in ['高个子', '右眉有疤', '黑色长风衣']:
            self.assertTrue(any(fragment in quote for quote in quotes['chen']), fragment)
        for group in quotes.values():
            for quote in group:
                self.assertIn(quote, source)
                self.assertNotIn('递出文件', quote)
                self.assertNotIn('转身', quote)

    def test_semantic_quotes_cover_multiple_forms_languages_and_unregistered_roles(self):
        cases = [
            ('客户', '客户是一位中年女性，头发盘起，穿深蓝色套装。', ['中年女性', '头发盘起', '穿深蓝色套装']),
            ('Alice', 'Alice, age 31, has freckles and auburn curls. She wears a cream linen jacket.', ['age 31', 'freckles and auburn curls', 'a cream linen jacket']),
            ('老人', '一位拄拐的老人，银白头发，左手戴着旧皮手套。', ['拄拐的老人', '银白头发', '左手戴着旧皮手套']),
        ]
        for name, source, excerpts in cases:
            with self.subTest(name=name):
                quotes = source_character_appearance_quotes(source, [], {name: excerpts})
                self.assertEqual(quotes[name], excerpts)
                page = [PanelScript(panel_number=i, phase='Beat', scene_description='人物停步。', temporary_people=[name], scene_description_en='A person stops.') for i in range(1, 5)]
                result = apply_character_appearance_quotes(page, [], quotes)
                for panel in result:
                    for quote in excerpts:
                        self.assertIn(quote, panel.scene_description)
                        self.assertIn(quote, panel.scene_description_en)
                        self.assertIn(quote, build_single_panel_prompt(PanelGenerateRequest(panel=panel))[0])

    def test_source_quotes_apply_only_to_the_matching_visible_actor_and_preserve_dialogue(self):
        cast = [CharacterRef(id='lin', name='小林'), CharacterRef(id='chen', name='小陈')]
        source = '小林戴银框眼镜。小陈穿黑色长风衣。'
        quotes = source_character_appearance_quotes(source, cast, {'lin': ['戴银框眼镜'], 'chen': ['穿黑色长风衣']})
        page = [PanelScript(panel_number=i, phase='Beat', scene_description='他站在门口。', character_ids=['lin'] if i % 2 else ['chen'],
                            bubbles=[dict(speaker='小林', text='小陈在哪里？')]) for i in range(1, 5)]
        result = apply_character_appearance_quotes(page, cast, quotes)
        for index, panel in enumerate(result):
            key, absent = ('lin', 'chen') if index % 2 == 0 else ('chen', 'lin')
            self.assertEqual(set(panel.character_appearance_quotes), {key})
            for quote in quotes[key]:
                self.assertIn(quote, panel.scene_description)
            for quote in quotes[absent]:
                self.assertNotIn(quote, panel.scene_description)
            self.assertEqual(panel.bubbles[0].text, '小陈在哪里？')

    def test_rejects_paraphrased_excerpts_instead_of_claiming_they_are_original_quotes(self):
        with self.assertRaisesRegex(ValueError, '原文|verbatim'):
            source_character_appearance_quotes('小林戴银框眼镜。', [CharacterRef(id='lin', name='小林')], {'lin': ['戴银色边框眼镜']})

    def test_multiple_appearance_fragments_are_not_replaced_by_one_repeated_outfit_label(self):
        cast = [CharacterRef(id='w', name='少年王鹏')]
        label = VerbatimCharacterContracts.phrase
        source = f'少年王鹏（十八岁），额头露出，戴细框眼镜。\n{label}翻开酒单。'
        quotes = source_character_appearance_quotes(source, cast, {'w': ['少年王鹏（十八岁）', '额头露出', '戴细框眼镜', label]})
        for quote in ['少年王鹏（十八岁）', '额头露出', '戴细框眼镜', label]:
            self.assertIn(quote, quotes['w'])


class AppearanceTranslationContract(unittest.IsolatedAsyncioTestCase):
    async def test_translation_cannot_discard_the_original_appearance_inventory_from_image_input(self):
        import base64
        from types import SimpleNamespace
        from tests.test_publishing import image
        excerpts = ['二十六岁', '齐耳短发', '戴银框眼镜', '穿浅灰针织衫']
        panel = PanelScript(panel_number=1, phase='Beat', character_ids=['lin'], scene_description='小林递出文件。',
                            character_appearance_quotes={'lin': excerpts})
        client = MagicMock()
        png = base64.b64decode(image('white').split(',', 1)[1])
        client.models.generate_content.return_value = SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=[SimpleNamespace(inline_data=SimpleNamespace(data=png, mime_type='image/png'))]))])
        with patch('app.comic_engine._translate_fields', return_value={'panel_scene': 'A woman hands over a document.'}), patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            response = await generate_single_panel(PanelGenerateRequest(panel=panel, characters=[CharacterRef(id='lin', name='小林')], api_key='offline-key'))
        self.assertEqual(response.panel_meta.character_appearance_quotes, {'lin': excerpts})
        prompt = client.models.generate_content.call_args.kwargs['contents'][0]
        for quote in excerpts:
            self.assertIn(quote, prompt)

    def test_visible_reference_character_constraints_always_appear_ahead_of_temporary_roles_even_when_prose_mentions_them(self):
        cast = [
            CharacterRef(id='wang', name='少年王鹏', image_base64='photo-w'),
            CharacterRef(id='lei', name='雷老板', image_base64='photo-l'),
        ]
        source = (
            '少年王鹏（十九岁），严格按少年王鹏的参考照片保持面部特征，身穿笔挺的深蓝色保安制服。'
            '雷老板（商界贵人），严格按雷老板的参考照片保持面部特征，气质沉稳、衣着考究。'
            '穿着昂贵西装的暴躁VIP大客户、年轻销售为普通临时配角。\n'
            '少年王鹏指了指大客户手腕上的名表。'
        )
        # Intentionally place temporary role first in proposed dict to verify reference priority.
        quotes = source_character_appearance_quotes(
            source,
            cast,
            {
                '暴躁VIP大客户': ['穿着昂贵西装的暴躁VIP大客户'],
                'lei': ['雷老板（商界贵人）', '严格按雷老板的参考照片保持面部特征', '气质沉稳、衣着考究'],
                'wang': ['少年王鹏（十九岁）', '严格按少年王鹏的参考照片保持面部特征', '身穿笔挺的深蓝色保安制服'],
            },
        )
        self.assertNotIn('指了指大客户手腕上的名表', str(quotes.get('wang', [])))
        panel = PanelScript(
            panel_number=8,
            phase='Beat 8',
            character_ids=['wang', 'lei'],
            temporary_people=['暴躁VIP大客户'],
            scene_description='雷老板（商界贵人），严格按雷老板的参考照片保持面部特征，气质沉稳、衣着考究，走向少年王鹏；暴躁VIP大客户走入通道。',
            scene_description_en='Mr. Lei steps toward Wang Peng as the VIP client walks into the corridor.',
        )
        updated = apply_character_appearance_quotes([panel], cast, quotes)[0]
        self.assertEqual(list(updated.character_appearance_quotes.keys()), ['wang', 'lei', '暴躁VIP大客户'])
        self.assertIn('人物外貌与衣着原文（雷老板，仅作画面约束）：「雷老板（商界贵人）」', updated.scene_description)
        self.assertLess(
            updated.scene_description.index('人物外貌与衣着原文（雷老板，仅作画面约束）'),
            updated.scene_description.index('人物外貌与衣着原文（暴躁VIP大客户，仅作画面约束）'),
        )
        self.assertLess(
            updated.scene_description_en.index('Original appearance quote for 雷老板'),
            updated.scene_description_en.index('Original appearance quote for 暴躁VIP大客户'),
        )
        prompt, _ = build_single_panel_prompt(PanelGenerateRequest(panel=updated, page_panels=[updated], characters=cast))
        self.assertIn('Original appearance for 雷老板 (reference cast): 雷老板（商界贵人）', prompt)
        self.assertLess(
            prompt.index('Original appearance for 雷老板 (reference cast)'),
            prompt.index('Original appearance for 暴躁VIP大客户 (temporary role)'),
        )

    def test_independent_panel_prompt_carries_forward_environment_and_spatial_geography_without_leaking_absent_actors(self):
        cast = [
            CharacterRef(id='wang', name='少年王鹏'),
            CharacterRef(id='lei', name='雷老板'),
        ]
        p1 = PanelScript(
            panel_number=1,
            phase='Beat 1',
            character_ids=['wang'],
            temporary_people=['暴躁VIP大客户', '年轻销售'],
            scene_description='白天的大厦旋转门前，大理石地面上，暴躁VIP大客户指着年轻销售咆哮。',
            scene_description_en='Daytime outside the office building revolving doors on the marble plaza.',
        )
        p3 = PanelScript(
            panel_number=3,
            phase='Beat 3',
            character_ids=['wang', 'lei'],
            temporary_people=[],
            scene_description='旋转门玻璃内侧，雷老板停步注视；前景中少年王鹏背对大门走向冲突中心。',
            scene_description_en='Inside the glass revolving door, Boss Lei watches.',
        )
        p4 = PanelScript(
            panel_number=4,
            phase='Beat 4',
            character_ids=['wang'],
            temporary_people=['暴躁VIP大客户'],
            scene_description='少年王鹏蹲下身整理文件递给暴躁VIP大客户。',
            scene_description_en='Wang Peng crouches and hands the organized papers to the VIP client.',
        )
        prompt, _ = build_single_panel_prompt(PanelGenerateRequest(panel=p4, page_panels=[p1, p3, p4], characters=cast))
        self.assertIn('Preceding environment & spatial geography context', prompt)
        spatial_section = prompt.split('Preceding environment & spatial geography context', 1)[1].split('\n\nPage wardrobe lock', 1)[0]
        self.assertIn('白天的大厦旋转门前', spatial_section)
        self.assertIn('旋转门玻璃内侧', spatial_section)
        self.assertNotIn('雷老板', spatial_section)
        self.assertNotIn('年轻销售', spatial_section)

        client = MagicMock()
        client.models.generate_content.return_value.text = json.dumps(dict(
            title='破局',
            synopsis='门口解围',
            character_outfits={'wang': 'Dark security uniform'},
            character_labels={},
            character_appearance_quotes={},
            panels=[
                {
                    'panel_number': i,
                    'phase': f'Beat {i}',
                    'character_ids': ['wang'],
                    'temporary_people': [],
                    'shot_type': '中景',
                    'shot_type_en': 'Medium Shot',
                    'scene_description': '白天的大厦旋转门前，少年王鹏站立。',
                    'scene_description_en': 'Daytime outside the revolving doors, Wang Peng stands.',
                    'bubbles': [],
                }
                for i in range(1, 5)
            ],
        ), ensure_ascii=False)
        with patch('app.client_factory.create_genai_client', return_value=(client, 'enterprise')):
            generate_script_llm(ScriptRequest(prompt='白天的大厦旋转门前，少年王鹏站在门口。', characters=cast, panel_count=4, api_key='offline-key'))
        instruction = client.models.generate_content.call_args.kwargs['config'].system_instruction
        self.assertIn('Reference-character constraint priority', instruction)
        self.assertIn('Self-contained environment & spatial geography', instruction)
