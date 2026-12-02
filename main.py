import os
import sys
import requests

requests.packages.urllib3.disable_warnings()

SCKEY = (os.environ.get('SCKEY') or '').strip()
TG_BOT_TOKEN = (os.environ.get('TGBOT') or '').strip()
TG_USER_ID = (os.environ.get('TGUSERID') or '').strip()


def checkin(email=None, password=None, base_url=None):
    email = (email or os.environ.get('EMAIL') or '').strip()
    password = password if password is not None else (os.environ.get('PASSWORD') or '')
    base_url = (base_url or os.environ.get('BASE_URL') or '').strip().rstrip('/')

    if not email or not password or not base_url:
        raise ValueError('缺少必要的环境变量：EMAIL / PASSWORD / BASE_URL')

    ua = (
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
        'AppleWebKit/537.36 (KHTML, like Gecko) '
        'Chrome/124.0.0.0 Safari/537.36'
    )
    session = requests.Session()
    session.headers.update({'User-Agent': ua})

    session.get(base_url, verify=False, timeout=30)

    login_url = f'{base_url}/auth/login'
    login_res = session.post(
        login_url,
        data={'email': email, 'passwd': password, 'code': ''},
        headers={'Referer': login_url, 'Origin': base_url},
        verify=False,
        timeout=30,
    )
    try:
        login_data = login_res.json()
        print('登录响应:', login_data.get('msg', login_data))
        if login_data.get('ret') == 0:
            raise RuntimeError(f"登录失败: {login_data.get('msg')}")
    except ValueError:
        print('登录响应非JSON，状态码:', login_res.status_code)

    checkin_res = session.post(
        f'{base_url}/user/checkin',
        headers={'Referer': f'{base_url}/user', 'Origin': base_url},
        verify=False,
        timeout=30,
    )
    try:
        data = checkin_res.json()
    except ValueError as e:
        raise RuntimeError(
            f'签到响应解析失败 (HTTP {checkin_res.status_code})，'
            f'可能是登录失败、域名变更或触发了人机验证。返回片段: {checkin_res.text[:200]}'
        ) from e

    msg = str(data.get('msg', data))
    print('签到结果:', msg)
    return msg


def notify(title, text):
    if SCKEY:
        requests.get(
            f'https://sctapi.ftqq.com/{SCKEY}.send',
            params={'title': title, 'desp': text},
            timeout=15,
        )
    if TG_USER_ID and TG_BOT_TOKEN:
        requests.get(
            f'https://api.telegram.org/bot{TG_BOT_TOKEN}/sendMessage',
            params={
                'chat_id': TG_USER_ID,
                'text': text,
                'disable_web_page_preview': True,
            },
            timeout=15,
        )


if __name__ == '__main__':
    try:
        result = checkin()
        notify('机场签到', result)
    except Exception as err:
        err_msg = f'签到异常: {err}'
        print(err_msg, file=sys.stderr)
        notify('机场签到失败', err_msg)
        sys.exit(1)
