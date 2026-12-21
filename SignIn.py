import os
import time

import requests

from constants import headers, errors
from credentials import md5_upper, load_credentials, prompt_and_save, delete_credentials
from captcha_client import get_captcha_verify_param

WRONG_CREDENTIALS_STATES = (1010076, 1010082)

def sign_in() -> str | None:
    saved = load_credentials()
    if not saved and os.environ.get("DLFETCH_NONINTERACTIVE") == "1":
        print("No saved credentials. Run `dlfetch` once in a terminal to sign in.")
        return None
    if not saved:
        saved = prompt_and_save()
    user_name, password_md5 = saved

    try:
        session_res = requests.get(
            "https://thisdlstu.schoolis.cn/api/MemberShip/GetStudentCaptchaForLogin",
            headers=headers,
            timeout=15,
        )
        session_res.raise_for_status()
        session_id = session_res.cookies.get('SessionId')
    except (requests.RequestException, ValueError):
        print("Failed to get session id")
        return None
    if not session_id:
        print("Failed to get session id")
        return None

    print("Got session id successfully!")
    captcha_verify_param = ""
    try:
        config_res = requests.get(
            "https://thisdlstu.schoolis.cn/api/MemberShip/GetLoginCaptchaConfig",
            headers=headers,
            cookies={"SessionId": session_id},
            timeout=15,
        )
        config_res.raise_for_status()
        config_payload = config_res.json()
    except (requests.RequestException, ValueError) as error:
        print(f"Failed to get login captcha config: {error}")
        return None

    if not isinstance(config_payload, dict):
        print("Failed to get login captcha config: invalid response")
        return None

    captcha_config = config_payload.get("data") or {}
    if not isinstance(captcha_config, dict):
        print("Failed to get login captcha config: invalid data")
        return None

    if captcha_config.get("enabled"):
        print("Completing security verification...")
        try:
            captcha_verify_param = get_captcha_verify_param(captcha_config)
        except RuntimeError as error:
            print(str(error))
            return None

    print("Trying to login!")
    timestamp = int(time.time())
    hashed_password = md5_upper(password_md5 + str(timestamp))
    try:
        login_res = requests.post(
            "https://thisdlstu.schoolis.cn/api/MemberShip/Login?captcha=",
            headers=headers,
            cookies={
                "SessionId": session_id,
            },
            json={
                "name": user_name,
                "password": hashed_password,
                "timestamp": timestamp,
                "captchaVerifyParam": captcha_verify_param,
            },
            timeout=15,
        )
    except requests.RequestException as error:
        print(f"Login request failed: {error}")
        return None

    try:
        res = login_res.json()
        if not isinstance(res, dict):
            print('Unknown error')
            return None
        state = res['state']
        if state == 0 and res.get('data'):
            print("Login successfully!")
            return session_id
        print(res.get('msgCN') or errors.get(state) or f"Login failed (state {state})")
        if state in WRONG_CREDENTIALS_STATES:
            delete_credentials()
            print("Saved credentials cleared. You will be asked to enter them again next time.")
        return None
    except (ValueError, KeyError):
        print('Unknown error')
        return None


if __name__ == '__main__':
    print(sign_in())