import os
import unittest
from unittest.mock import Mock, patch

import requests

from captcha_client import DEFAULT_CAPTCHA_SERVICE_URL, get_captcha_verify_param


class CaptchaClientTests(unittest.TestCase):
    @patch("captcha_client.requests.post")
    def test_returns_captcha_token(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {"captchaVerifyParam": "token"}

        self.assertEqual(get_captcha_verify_param({"sceneId": "scene"}), "token")
        post.assert_called_once_with(
            DEFAULT_CAPTCHA_SERVICE_URL,
            json={"sceneId": "scene"},
            timeout=60,
        )

    @patch("captcha_client.requests.post")
    def test_respects_env_url_override_and_ignores_blank(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {"captchaVerifyParam": "token"}

        with patch.dict(os.environ, {"DLFETCH_CAPTCHA_URL": "https://custom.example/captcha"}):
            self.assertEqual(get_captcha_verify_param({"sceneId": "scene"}, timeout=30), "token")
        post.assert_called_with(
            "https://custom.example/captcha",
            json={"sceneId": "scene"},
            timeout=30,
        )

        with patch.dict(os.environ, {"DLFETCH_CAPTCHA_URL": "   "}):
            self.assertEqual(get_captcha_verify_param({"sceneId": "scene"}), "token")
        post.assert_called_with(
            DEFAULT_CAPTCHA_SERVICE_URL,
            json={"sceneId": "scene"},
            timeout=60,
        )

    @patch("captcha_client.requests.post")
    def test_reports_service_error(self, post):
        post.return_value = Mock(status_code=502)
        post.return_value.json.return_value = {"error": "Captcha verification failed (F001)"}

        with self.assertRaisesRegex(RuntimeError, "F001"):
            get_captcha_verify_param({"sceneId": "scene"})

    @patch("captcha_client.requests.post", side_effect=requests.Timeout("timed out"))
    def test_reports_timeout(self, _post):
        with self.assertRaisesRegex(RuntimeError, "timed out after 15s"):
            get_captcha_verify_param({"sceneId": "scene"}, timeout=15)

    @patch("captcha_client.requests.post", side_effect=requests.ConnectionError("connection refused"))
    def test_reports_network_error_detail(self, _post):
        with self.assertRaisesRegex(RuntimeError, "unavailable.*connection refused"):
            get_captcha_verify_param({"sceneId": "scene"})

    @patch("captcha_client.requests.post")
    def test_reports_non_json_response(self, post):
        post.return_value = Mock(status_code=503)
        post.return_value.json.side_effect = ValueError("not json")

        with self.assertRaisesRegex(RuntimeError, "HTTP 503"):
            get_captcha_verify_param({"sceneId": "scene"})

    @patch("captcha_client.requests.post")
    def test_reports_non_dict_json_response(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = ["unexpected"]

        with self.assertRaisesRegex(RuntimeError, "invalid response"):
            get_captcha_verify_param({"sceneId": "scene"})

    @patch("captcha_client.requests.post")
    def test_reports_missing_or_invalid_token_on_http_200(self, post):
        post.return_value = Mock(status_code=200)
        post.return_value.json.return_value = {}

        with self.assertRaisesRegex(RuntimeError, "missing captchaVerifyParam"):
            get_captcha_verify_param({"sceneId": "scene"})

        post.return_value.json.return_value = {"captchaVerifyParam": "   "}
        with self.assertRaisesRegex(RuntimeError, "missing captchaVerifyParam"):
            get_captcha_verify_param({"sceneId": "scene"})


if __name__ == "__main__":
    unittest.main()
