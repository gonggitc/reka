"""อ่านไฟล์สต็อก — ใช้ `คงเหลือ` เป็นสต็อกที่ใช้ได้, ไซส์อ่านจาก `ชื่อสินค้า`"""
from dataclasses import dataclass, field
import openpyxl
from .columns import STOCK_COLUMNS, header_index


@dataclass
class StockRow:
    code: str
    name: str
    size_label: str
    stock: int
    reserved: int
    remaining: int          # ค่าดิบจากไฟล์ (อาจติดลบ)
    usable: int             # max(0, remaining)


@dataclass
class StockFile:
    rows: list
    warnings: list = field(default_factory=list)


def _int(v):
    try:
        return int(v or 0)
    except (TypeError, ValueError):
        return 0


def read_stock(path) -> StockFile:
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    return parse_stock_rows(ws.iter_rows(values_only=True))


def parse_stock_rows(rows) -> StockFile:
    """rows: iterable โดยแถวแรกคือหัวคอลัมน์"""
    it = iter(rows)
    idx = header_index(next(it), STOCK_COLUMNS, 'สต็อก')
    rows, negative = [], []
    for r in it:
        code = str(r[idx['รหัสสินค้า']] or '').strip()
        if not code:
            continue
        name = str(r[idx['ชื่อสินค้า']] or '').strip()
        remaining = _int(r[idx['คงเหลือ']])
        if remaining < 0:
            negative.append(code)
        rows.append(StockRow(code, name, name.split()[-1] if name else '',
                             _int(r[idx['สต็อก']]), _int(r[idx['จอง']]),
                             remaining, max(0, remaining)))
    out = StockFile(rows)
    if negative:
        out.warnings.append(
            f'มี {len(negative)} รหัสที่คงเหลือติดลบ (ยอดจองมากกว่าสต็อก) นับเป็น 0: '
            + ', '.join(negative[:10]) + (' …' if len(negative) > 10 else ''))
    return out


# เกณฑ์สถานะสต็อก (ไม่มี velocity) — Gong เลือก 1–10 ชิ้นต่อไซส์ = ใกล้หมด (10 ธ.ค. 2569)
# ปรับค่าได้จากหน้าตั้งค่าในอนาคต
LOW_STOCK_MAX = 10


def stock_status(top: int, pant: int, sold_ever: bool = True,
                 low_max: int = LOW_STOCK_MAX) -> str:
    """คืน 'ยังไม่เปิดขาย' / 'หมด' / 'ใกล้หมด' / 'ปกติ' ต่อ 1 แถว (สี × ไซส์)"""
    if top <= 0 and pant <= 0 and not sold_ever:
        return 'ยังไม่เปิดขาย'
    if top <= 0 or pant <= 0:
        return 'หมด'
    if top <= low_max or pant <= low_max:
        return 'ใกล้หมด'
    return 'ปกติ'
