"""แยกรหัสสินค้า รูปแบบ {prefix}{รหัสสี}-{ไซส์}[j]

รหัสที่ทราบแน่ชัดให้ค้นจากฐานข้อมูลรหัสสินค้า (master) ก่อนเสมอ
ฟังก์ชันนี้ใช้เป็น fallback สำหรับรหัสที่ยังไม่มีใน master เท่านั้น
"""
import re
from dataclasses import dataclass

# prefix -> (sheet, role)  role: top / pant / set
PREFIXES = {
    'L01z': ('Women Zippolo', 'pant'), 'L02z': ('Women Zippolo Jogger', 'pant'),
    'L03z': ('Women Zippolo Barrel', 'pant'), 'M01c': ('Men Crew', 'pant'),
    'L10': ('Women Straight', 'top'), 'L20': ('Women Zippolo', 'top'),
    'L01': ('Women Straight', 'pant'), 'L02': ('Women Jogger', 'pant'),
    'L03': ('Women Barrel', 'pant'), 'M10': ('Men Straight', 'top'),
    'M30': ('Men Crew', 'top'), 'M20': ('Men Zippolo', 'top'),
    'M01': ('Men Straight', 'pant'), 'M04': ('Men Zippolo', 'pant'),
    'L11': ('Women Straight', 'set'), 'L12': ('Women Jogger', 'set'),
    'M11': ('Men Straight', 'set'), 'M31': ('Men Crew', 'set'),
}
ECOM_SET_PREFIXES = ('L11', 'L12', 'M11', 'M31')
SIZES = ['XS', 'S', 'M', 'L', 'XL', '2XL']

_CODE = re.compile(r'^(?P<body>[A-Za-z0-9]+)-(?P<size>[0-9]?X{0,2}[SML]|XS|XL|2XL)(?P<j>j?)$')


@dataclass
class ParsedCode:
    code: str
    prefix: str | None
    color: str | None
    size: str | None
    jogger: bool
    candidates: list  # [(prefix, color)] ทุกแบบที่อ่านได้ — มากกว่า 1 = กำกวม


def parse_code(code: str) -> ParsedCode:
    code = str(code or '').strip()
    m = _CODE.match(code)
    if not m:
        return ParsedCode(code, None, None, None, False, [])
    body = m.group('body')
    cands = []
    for p in sorted(PREFIXES, key=len, reverse=True):
        if body.startswith(p):
            rest = body[len(p):]
            if rest and rest[0].isupper():
                cands.append((p, rest))
    if not cands:
        return ParsedCode(code, None, None, m.group('size'), bool(m.group('j')), [])
    # เลือกแบบที่รหัสสีเป็นตัวพิมพ์ใหญ่ล้วนก่อน (รูปแบบมาตรฐาน)
    std = [c for c in cands if c[1].isupper()]
    p, c = (std or cands)[0]
    return ParsedCode(code, p, c, m.group('size'), bool(m.group('j')), cands)


def is_ecom_stock(code: str) -> bool:
    return str(code).startswith(ECOM_SET_PREFIXES)
