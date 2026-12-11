"""ล็อกอินแบบบัญชีเดียวสำหรับพนักงานทุกคน (ตัดสินใจโดย Gong 11 ธ.ค. 2569)

ห้ามเก็บรหัสผ่านใน repo — ตั้งค่าผ่าน environment variable บน server เท่านั้น:
  REKA_LOGIN_EMAIL          อีเมลที่ใช้ล็อกอิน
  REKA_LOGIN_PASSWORD_HASH  สร้างด้วย: python -m reka_core.auth  (พิมพ์รหัสผ่านตอนถูกถาม)
"""
import base64
import hashlib
import hmac
import os

_ITER = 310_000


def hash_password(password: str, salt: bytes | None = None) -> str:
    salt = salt or os.urandom(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode(), salt, _ITER)
    return f'pbkdf2_sha256${_ITER}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}'


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, it, salt, dk = stored.split('$')
        assert algo == 'pbkdf2_sha256'
        test = hashlib.pbkdf2_hmac('sha256', password.encode(), base64.b64decode(salt), int(it))
        return hmac.compare_digest(test, base64.b64decode(dk))
    except Exception:
        return False


def check_login(email: str, password: str, env=os.environ) -> bool:
    want_email = env.get('REKA_LOGIN_EMAIL', '').strip().lower()
    want_hash = env.get('REKA_LOGIN_PASSWORD_HASH', '')
    if not want_email or not want_hash:
        return False                      # ยังไม่ได้ตั้งค่า = ปิดการเข้าใช้
    ok_email = hmac.compare_digest((email or '').strip().lower(), want_email)
    return verify_password(password or '', want_hash) and ok_email


if __name__ == '__main__':
    import getpass
    print(hash_password(getpass.getpass('รหัสผ่าน: ')))
