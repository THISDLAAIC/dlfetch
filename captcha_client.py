import os

import requests

DEFAULT_CAPTCHA_SERVICE_URL = "https://rs.api.thisdlit.com/captcha"


def _get_captcha_service_url() -> str:
    return (os.environ.get("DLFETCH_CAPTCHA_URL") or "").strip() or DEFAULT_CAPTCHA_SERVICE_URL


def get_captcha_verify_param(config: dict, timeout: int = 60) -> str:
    service_url = _get_captcha_service_url()
    try:
        response = requests.post(service_url, json=config, timeout=timeout)
    except requests.Timeout as error:
        raise RuntimeError(f"Captcha service timed out after {timeout}s") from error
    except requests.RequestException as error:
        raise RuntimeError(f"Captcha service is unavailable: {error}") from error

    try:
        result = response.json()
    except ValueError as error:
        raise RuntimeError(f"Captcha service returned HTTP {response.status_code}") from error

    if not isinstance(result, dict):
        raise RuntimeError(f"Captcha service returned invalid response (HTTP {response.status_code})")

    error_message = result.get("error")
    if response.status_code != 200:
        raise RuntimeError(error_message or f"Captcha service returned HTTP {response.status_code}")

    token = result.get("captchaVerifyParam")
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError(
            error_message or "Captcha service returned invalid response (missing captchaVerifyParam)"
        )

    return token
