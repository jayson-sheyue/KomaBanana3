"""Offline regression checks for API routing and actionable validation errors."""
import os
import unittest
from unittest.mock import patch

from app.client_factory import create_genai_client, probe_and_validate_key


class TestClientRouting(unittest.TestCase):
    def capture_request(self, **kwargs):
        with patch.dict(os.environ, {}, clear=True):
            client, _ = create_genai_client(**kwargs)
        try:
            # Capture the SDK's fully built request; no Google request is sent.
            with patch.object(client._api_client, "_request", side_effect=RuntimeError("offline")) as request:
                with self.assertRaisesRegex(RuntimeError, "offline"):
                    client.models.count_tokens(model="gemini-2.5-flash", contents="hello")
            return request.call_args.args[0]
        finally:
            client.close()

    def test_projectless_vertex_omits_project_and_location(self):
        request = self.capture_request(
            api_key="AQ." + "offline-dummy", platform="vertex_ai", location="global"
        )
        self.assertEqual(
            request.url,
            "https://aiplatform.googleapis.com/v1beta1/publishers/google/models/gemini-2.5-flash:countTokens",
        )
        self.assertEqual(request.headers["x-goog-api-key"], "AQ." + "offline-dummy")
        self.assertNotIn("Authorization", request.headers)

    def test_sa_key_project_resource_and_region(self):
        for location, host in (("global", "aiplatform.googleapis.com"),
                               ("us-central1", "us-central1-aiplatform.googleapis.com")):
            with self.subTest(location=location):
                request = self.capture_request(
                    api_key="AIzaSy" + "offline-dummy", platform="vertex_ai",
                    project="target-project", location=location,
                )
                self.assertEqual(
                    request.url,
                    f"https://{host}/v1beta1/projects/target-project/locations/{location}/publishers/google/models/gemini-2.5-flash:countTokens",
                )

    def test_explicit_developer_ignores_enterprise_environment_and_prefix(self):
        with patch.dict(os.environ, {"GOOGLE_GENAI_USE_VERTEXAI": "true", "GOOGLE_GENAI_USE_ENTERPRISE": "true"}):
            client, mode = create_genai_client("AQ." + "offline-dummy", "gemini_api")
        try:
            self.assertEqual(mode, "developer")
            self.assertFalse(client._api_client.vertexai)
        finally:
            client.close()

    def test_projectless_key_overrides_implicit_cloud_location(self):
        with patch.dict(os.environ, {"GOOGLE_CLOUD_LOCATION": "us-central1"}, clear=True):
            client, _ = create_genai_client("offline-key", "vertex_ai")
        try:
            self.assertIsNone(client._api_client.project)
            self.assertIsNone(client._api_client.location)
        finally:
            client.close()

    def test_count_tokens_success_does_not_probe_another_api(self):
        with patch("app.client_factory.genai.Client") as factory:
            valid, platform, message = probe_and_validate_key("offline-key", "vertex_ai")
            self.assertTrue(valid)
            self.assertEqual(platform, "vertex_ai")
            self.assertIn("countTokens", message)
            self.assertEqual(factory.call_count, 1)
            factory.return_value.models.list.assert_not_called()

    def test_original_error_is_redacted_and_not_replaced_by_listing(self):
        key = "offline-secret"
        with patch("app.client_factory.genai.Client") as factory:
            client = factory.return_value
            client.models.count_tokens.side_effect = RuntimeError(
                f"403 PERMISSION_DENIED: countTokens denied for {key}"
            )
            valid, platform, message = probe_and_validate_key(key, "vertex_ai")
            self.assertFalse(valid)
            self.assertEqual(platform, "vertex_ai")
            self.assertIn("countTokens denied", message)
            self.assertNotIn(key, message)
            self.assertIn("[REDACTED]", message)
            self.assertEqual(factory.call_count, 1)
            client.models.list.assert_not_called()
            client.close.assert_called_once()

    def test_model_and_network_errors_are_not_reported_as_invalid_key(self):
        for error, expected in (("404 NOT_FOUND", "模型不存在不等于 key 无效"),
                                ("Connection timed out", "网络"),
                                ("429 RESOURCE_EXHAUSTED", "配额"),
                                ("403 not allowed by policy", "HTTP_PROXY / HTTPS_PROXY"),
                                ("403 API_KEY_SERVICE_BLOCKED", "API 限制")):
            with self.subTest(error=error), patch("app.client_factory.genai.Client") as factory:
                factory.return_value.models.count_tokens.side_effect = RuntimeError(error)
                valid, _, message = probe_and_validate_key("offline-key", "vertex_ai")
                self.assertFalse(valid)
                self.assertIn(expected, message)
