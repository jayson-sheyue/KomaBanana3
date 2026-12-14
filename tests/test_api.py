import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from app.main import app

class TestKomaBananaAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_get_presets(self):
        response = self.client.get("/api/presets")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("styles", data)
        self.assertIn("layouts", data)
        self.assertGreaterEqual(len(data["styles"]), 3)
        self.assertGreaterEqual(len(data["layouts"]), 2)

    def test_generate_script_fallback(self):
        payload = {
            "prompt": "下大雨被车溅了一身泥",
            "characters": [
                {"id": "char_1", "name": "小明", "role_description": "戴黑框眼镜的短发程序员"}
            ],
            "style": "manga_bw",
            "language": "zh"
        }
        response = self.client.post("/api/script/generate", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("panels", data)
        self.assertEqual(len(data["panels"]), 4)
        for idx, panel in enumerate(data["panels"], 1):
            self.assertEqual(panel["panel_number"], idx)
            self.assertIn("phase", panel)
            self.assertIn("scene_description", panel)

    def test_generate_comic_preview(self):
        payload = {
            "title": "暴雨溅泥记",
            "panels": [
                {"panel_number": 1, "phase": "起", "shot_type": "全景", "scene_description": "小明撑伞出门", "speech_bubble": "今天心情好！", "sound_effect": "淅淅沥沥"},
                {"panel_number": 2, "phase": "承", "shot_type": "中景", "scene_description": "出租车飞速冲过水坑", "speech_bubble": "等等别过来！", "sound_effect": "轰隆！"},
                {"panel_number": 3, "phase": "转", "shot_type": "特写", "scene_description": "满脸泥水表情呆滞", "speech_bubble": "...", "sound_effect": "啪叽！"},
                {"panel_number": 4, "phase": "合", "shot_type": "全景", "scene_description": "打卡机显示迟到", "speech_bubble": "老板早...", "sound_effect": "滴！"}
            ],
            "characters": [
                {"id": "char_1", "name": "小明", "role_description": "戴黑框眼镜短发"}
            ],
            "style": "manga_bw",
            "layout": "vertical"
        }
        response = self.client.post("/api/comic/generate", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("image_url", data)
        self.assertTrue(data["image_url"].startswith("data:image/png;base64,"))
        self.assertIn("revised_prompt", data)

    def test_validate_key_empty(self):
        response = self.client.post("/api/auth/validate", json={"api_key": ""})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["valid"])

    def test_serve_index_html(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get('cache-control'), 'no-cache')
        self.assertIn("KomaBanana 3", response.text)

    def test_client_factory_key_detection(self):
        from app.client_factory import is_enterprise_key, create_genai_client
        # Rule VC-013 compliant: split dummy strings
        dummy_aq = "AQ." + "test_dummy_vertex_key"
        dummy_aiza = "AIzaSy" + "TestMockKey12345"

        self.assertTrue(is_enterprise_key(dummy_aq))
        self.assertFalse(is_enterprise_key(dummy_aiza))

        # Test client mode creation
        client_aq, mode_aq = create_genai_client(dummy_aq)
        self.assertEqual(mode_aq, "enterprise")
        self.assertTrue(client_aq._api_client.vertexai)

        client_aiza, mode_aiza = create_genai_client(dummy_aiza)
        self.assertEqual(mode_aiza, "developer")
        self.assertFalse(client_aiza._api_client.vertexai)

    def test_validate_key_with_project_and_location(self):
        dummy_aq = "AQ." + "test_dummy_vertex_key"
        payload = {
            "api_key": dummy_aq,
            "platform": "vertex_ai",
            "project_id": "test-project",
            "location": "global"
        }
        with patch("app.client_factory.genai.Client") as client_class:
            client = client_class.return_value
            client.models.count_tokens.side_effect = RuntimeError("403 original countTokens denial")
            response = self.client.post("/api/auth/validate", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["valid"])
        self.assertEqual(data["active_platform"], "vertex_ai")
        self.assertIn("original countTokens denial", data["message"])
        client.models.list.assert_not_called()
        self.assertEqual(client_class.call_count, 1)
        client.close.assert_called_once()

    def test_turnaround_endpoint_demo_preview_and_validation(self):
        from tests.test_publishing import image
        ok = self.client.post("/api/character/turnaround", json={
            "character_name": "王鹏",
            "image_base64": image("red"),
            "style": "realistic_bw",
        })
        self.assertEqual(ok.status_code, 200)
        body = ok.json()
        self.assertEqual(body["status"], "demo_preview")
        self.assertTrue(body["image_url"].startswith("data:image/png;base64,"))
        self.assertIn("3-view character turnaround model sheet", body["revised_prompt"])

        bad = self.client.post("/api/character/turnaround", json={
            "character_name": "王鹏",
            "image_base64": image("red"),
            "model": "imagen-3.0-generate-002",
        })
        self.assertEqual(bad.status_code, 400)

    def test_panel_and_compose_endpoints_offline_roundtrip(self):
        from tests.test_publishing import image
        panels = [
            {
                "panel_number": i,
                "phase": f"Beat {i}",
                "shot_type": "Medium Shot",
                "scene_description": f"王鹏在办公桌前看文件 {i}",
                "bubbles": [{"speaker": "王鹏", "kind": "speech", "text": f"第{i}格台词"}],
            }
            for i in range(1, 5)
        ]
        artworks = []
        for p in panels:
            resp = self.client.post("/api/comic/panel", json={
                "panel": p,
                "characters": [{"id": "w", "name": "王鹏", "image_base64": image("red")}],
                "style": "realistic_bw",
            })
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data["status"], "demo_preview")
            artworks.append(data["image_url"])

        comp = self.client.post("/api/comic/compose", json={
            "title": "逐格测试",
            "panels": panels,
            "panel_artworks": artworks,
            "layout": "grid",
            "style": "realistic_bw",
            "status": "demo_preview",
        })
        self.assertEqual(comp.status_code, 200)
        body = comp.json()
        self.assertEqual(body["status"], "demo_preview")
        self.assertEqual(len(body["panel_artworks"]), 4)
        self.assertTrue(body["image_url"].startswith("data:image/jpeg;base64,"))

    def test_panel_endpoint_maps_rate_limit_429(self):
        from unittest.mock import AsyncMock, patch
        panel = {
            "panel_number": 1,
            "phase": "Beat 1",
            "shot_type": "Close-up",
            "scene_description": "王鹏走进会议室",
            "bubbles": [],
        }
        with patch("app.main.generate_single_panel", new=AsyncMock(side_effect=RuntimeError("429 RESOURCE_EXHAUSTED"))):
            resp = self.client.post("/api/comic/panel", json={
                "panel": panel,
                "characters": [],
                "style": "realistic_bw",
            })
        self.assertEqual(resp.status_code, 429)
        self.assertIn("RESOURCE_EXHAUSTED", resp.json()["detail"])

    def test_single_panel_prompt_prevents_rain_bangs_and_renumbers_refs_safely(self):
        from tests.test_publishing import image
        from app.models import PanelGenerateRequest
        from app.comic_engine import build_single_panel_prompt
        req = PanelGenerateRequest(
            panel={
                "panel_number": 4,
                "phase": "Beat 4",
                "shot_type": "Medium Shot",
                "scene_description": "小美和余老板站在车旁",
                "scene_description_en": "Xiao Mei [Ref 2] stands while wet hair clings to his forehead and Boss Yu [Ref 3] gives a smirk of dark humor.",
                "bubbles": [],
            },
            characters=[
                {"id": "c1", "name": "少年王鹏", "image_base64": image("red")},
                {"id": "c2", "name": "小美", "image_base64": image("blue")},
                {"id": "c3", "name": "余老板", "image_base64": image("green")},
            ],
            style="realistic_bw",
        )
        prompt, local_chars = build_single_panel_prompt(req)
        self.assertEqual([c.name for c in local_chars], ["小美", "余老板"])
        self.assertIn("Xiao Mei [Ref 1]", prompt)
        self.assertIn("Boss Yu [Ref 2]", prompt)
        self.assertNotIn("clings to his forehead", prompt)
        self.assertNotIn("smirk of dark humor", prompt)
        self.assertIn("open or side-parted forehead during rain", prompt)

if __name__ == "__main__":
    unittest.main()
