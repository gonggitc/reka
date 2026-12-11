"""API ของเว็บ Reka (Vercel — FastAPI preset, ไฟล์ใน public/ ถูกเสิร์ฟจาก CDN)

ไฟล์ Excel ถูกอ่านในเบราว์เซอร์ แล้วส่งมาเฉพาะคอลัมน์ที่ใช้ (ไม่ส่งชื่อ/ที่อยู่ลูกค้า,
เบอร์โทรถูก hash ในเบราว์เซอร์) จึงไม่ติดข้อจำกัดขนาดไฟล์ของ Vercel
"""
import base64
import hashlib
import hmac
import json
import os
import sys
import time
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend'))

from fastapi import FastAPI, Request, Response, HTTPException          # noqa: E402
from fastapi.responses import JSONResponse                              # noqa: E402
from reka_core.auth import check_login, session_secret                                  # noqa: E402
from reka_core.columns import FileFormatError                           # noqa: E402
from reka_core.master import load_master_json, detect_new_codes, Master, Product         # noqa: E402
from reka_core.stock import parse_stock_rows                            # noqa: E402
from reka_core.stock_report import build_stock_report                   # noqa: E402
from reka_core.sales import parse_sales_rows                            # noqa: E402
from reka_core.sales_report import build_sales_report                   # noqa: E402
from reka_core.excel import stock_excel                                 # noqa: E402

app = FastAPI()
MASTER = load_master_json(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'backend', 'data', 'products.json'))
COOKIE = 'reka_session'
TTL = 12 * 3600
TH = timezone(timedelta(hours=7))
TH_MONTHS = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.']


def _secret():
    s = session_secret()
    if not s:
        raise HTTPException(503, 'ยังไม่ได้ตั้งค่าบัญชีเข้าสู่ระบบบน server')
    return s


def _sign(exp: int) -> str:
    sig = hmac.new(_secret(), str(exp).encode(), hashlib.sha256).digest()
    return f'{exp}.{base64.urlsafe_b64encode(sig).decode()}'


def _require(req: Request):
    tok = req.cookies.get(COOKIE, '')
    try:
        exp, _ = tok.split('.', 1)
        if int(exp) > time.time() and hmac.compare_digest(tok, _sign(int(exp))):
            return
    except ValueError:
        pass
    raise HTTPException(401, 'กรุณาเข้าสู่ระบบ')


def thai_date(d: datetime) -> str:
    return f'{d.day} {TH_MONTHS[d.month - 1]} {d.year + 543}'


@app.exception_handler(FileFormatError)
def _fmt(_, exc):
    return JSONResponse({'detail': str(exc)}, status_code=400)


@app.post('/api/login')
async def login(req: Request, res: Response):
    body = await req.json()
    if not check_login(body.get('email', ''), body.get('password', '')):
        raise HTTPException(401, 'อีเมลหรือรหัสผ่านไม่ถูกต้อง')
    exp = int(time.time()) + TTL
    res.set_cookie(COOKIE, _sign(exp), max_age=TTL, httponly=True, secure=True, samesite='lax')
    return {'ok': True}


@app.post('/api/logout')
def logout(res: Response):
    res.delete_cookie(COOKIE)
    return {'ok': True}


@app.get('/api/me')
def me(req: Request):
    _require(req)
    return {'ok': True}


def _master_with(confirmed):
    """รวมรหัสที่ผู้อัปโหลดยืนยันแล้ว [{code, color}] เข้ากับ master (เฉพาะคำขอนี้)
    TODO: เมื่อเชื่อม Supabase ให้บันทึกถาวรพร้อมชื่อผู้ยืนยัน"""
    if not confirmed:
        return MASTER
    lines = MASTER.prefix_lines()
    m = Master(dict(MASTER.products))
    from reka_core.codes import parse_code
    for c in confirmed:
        pc = parse_code(c.get('code', ''))
        line = sorted(lines.get(pc.prefix, {''}))[0]
        m.products[c['code'].upper()] = Product(c['code'], c.get('color', '').strip(), line, pc.size or '')
    return m


def _auto(new):
    """รหัสระดับ A เพิ่มอัตโนมัติ"""
    return [{'code': n['code'], 'color': n['color_guess']} for n in new if n['level'] == 'A' and n['color_guess']]


def _new_codes(rows, name_col):
    found = detect_new_codes(((r[0], r[name_col] if len(r) > name_col else '') for r in rows[1:]), MASTER)
    return [n.__dict__ for n in found]


@app.post('/api/stock')
async def stock(req: Request):
    _require(req)
    body = await req.json()
    rows, seg = body['rows'], body.get('segment', 'total')
    f = parse_stock_rows(rows)
    new = _new_codes(rows, rows[0].index('ชื่อสินค้า'))
    rep = build_stock_report(f.rows, _master_with(_auto(new) + (body.get('confirmed') or [])), seg,
                             int(body.get('low_max', 10)))
    rep['warnings'] = f.warnings
    rep['new_codes'] = new
    rep['generated'] = thai_date(datetime.now(TH))
    if body.get('format') == 'xlsx':
        return Response(stock_excel(rep, rep['generated']),
                        media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    return rep


@app.post('/api/sales')
async def sales(req: Request):
    _require(req)
    body = await req.json()
    rows, seg = body['rows'], body.get('segment', 'total')
    parsed, shift = parse_sales_rows(rows)
    new = _new_codes(rows, rows[0].index('สินค้า'))
    rep = build_sales_report(parsed, _master_with(_auto(new) + (body.get('confirmed') or [])), seg)
    rep['excluded_shift'] = shift
    if rep['period']:
        a, b = rep['period']
        rep['period_th'] = f'{thai_date(a)} – {thai_date(b)}'
    rep['period'] = None
    rep['new_codes'] = new
    return json.loads(json.dumps(rep, default=str))
