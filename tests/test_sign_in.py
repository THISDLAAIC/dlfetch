import unittest
from unittest.mock import Mock, patch

import requests

import SignIn
from credentials import md5_upper


class SignInCaptchaTests(unittest.TestCase):
    def test_enabled_captcha_is_sent_with_login(self):
        session_response = Mock()
        session_response.cookies.get.return_value = "session-id"
        config_response = Mock()
        config_response.json.return_value = {
            "data": {"enabled": True, "sceneId": "scene", "prefix": "prefix", "region": "cn"}
        }
        login_response = Mock()
        login_response.json.return_value = {"state": 0, "data": {"name": "user"}}

        with (
            patch("SignIn.load_credentials", return_value=("user", "password-md5")),
            patch("SignIn.requests.get", side_effect=[session_response, config_response]) as get,
            patch("SignIn.get_captcha_verify_param", return_value="captcha-token") as get_captcha,
            patch("SignIn.requests.post", return_value=login_response) as post,
        ):
            result = SignIn.sign_in()

        self.assertEqual(result, "session-id")
        get_captcha.assert_called_once_with(config_response.json.return_value["data"])
        self.assertEqual(get.call_args_list[1].kwargs["cookies"], {"SessionId": "session-id"})
        self.assertEqual(post.call_args.kwargs["json"]["captchaVerifyParam"], "captcha-token")

    def test_disabled_captcha_does_not_run_verifier(self):
        session_response = Mock()
        session_response.cookies.get.return_value = "session-id"
        config_response = Mock()
        config_response.json.return_value = {"data": {"enabled": False}}
        login_response = Mock()
        login_response.json.return_value = {"state": 0, "data": {"name": "user"}}

        with (
            patch("SignIn.load_credentials", return_value=("user", "password-md5")),
            patch("SignIn.requests.get", side_effect=[session_response, config_response]),
            patch("SignIn.get_captcha_verify_param") as get_captcha,
            patch("SignIn.requests.post", return_value=login_response) as post,
        ):
            result = SignIn.sign_in()

        self.assertEqual(result, "session-id")
        get_captcha.assert_not_called()
        self.assertEqual(post.call_args.kwargs["json"]["captchaVerifyParam"], "")

    def test_timestamp_is_computed_after_captcha_verification(self):
        session_response = Mock()
        session_response.cookies.get.return_value = "session-id"
        config_response = Mock()
        config_response.json.return_value = {"data": {"enabled": True, "sceneId": "scene"}}
        login_response = Mock()
        login_response.json.return_value = {"state": 0, "data": {"name": "user"}}
        events = []

        def fake_captcha(_config):
            events.append("captcha")
            return "captcha-token"

        def fake_time():
            events.append("time")
            return 1700000045

        with (
            patch("SignIn.load_credentials", return_value=("user", "password-md5")),
            patch("SignIn.requests.get", side_effect=[session_response, config_response]),
            patch("SignIn.get_captcha_verify_param", side_effect=fake_captcha),
            patch("SignIn.time.time", side_effect=fake_time),
            patch("SignIn.requests.post", return_value=login_response) as post,
        ):
            result = SignIn.sign_in()

        self.assertEqual(result, "session-id")
        self.assertEqual(events, ["captcha", "time"])
        payload = post.call_args.kwargs["json"]
        self.assertEqual(payload["timestamp"], 1700000045)
        self.assertEqual(payload["password"], md5_upper("password-md51700000045"))

    def test_captcha_service_error_aborts_login_without_clearing_credentials(self):
        session_response = Mock()
        session_response.cookies.get.return_value = "session-id"
        config_response = Mock()
        config_response.json.return_value = {"data": {"enabled": True, "sceneId": "scene"}}

        with (
            patch("SignIn.load_credentials", return_value=("user", "password-md5")),
            patch("SignIn.requests.get", side_effect=[session_response, config_response]),
            patch("SignIn.get_captcha_verify_param", side_effect=RuntimeError("service down")),
            patch("SignIn.requests.post") as post,
            patch("SignIn.delete_credentials") as delete_credentials,
        ):
            result = SignIn.sign_in()

        self.assertIsNone(result)
        post.assert_not_called()
        delete_credentials.assert_not_called()

    def test_captcha_config_network_error_returns_none(self):
        session_response = Mock()
        session_response.cookies.get.return_value = "session-id"

        with (
            patch("SignIn.load_credentials", return_value=("user", "password-md5")),
            patch("SignIn.requests.get", side_effect=[session_response, requests.Timeout("timeout")]),
            patch("SignIn.requests.post") as post,
        ):
            result = SignIn.sign_in()

        self.assertIsNone(result)
        post.assert_not_called()

    def test_captcha_config_invalid_payload_returns_none(self):
        session_response = Mock()
        session_response.cookies.get.return_value = "session-id"
        config_response = Mock()
        config_response.json.return_value = {"data": "unexpected"}

        with (
            patch("SignIn.load_credentials", return_value=("user", "password-md5")),
            patch("SignIn.requests.get", side_effect=[session_response, config_response]),
            patch("SignIn.requests.post") as post,
        ):
            result = SignIn.sign_in()

        self.assertIsNone(result)
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
