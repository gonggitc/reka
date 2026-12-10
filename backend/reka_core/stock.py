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
    it = ws.iter_rows(values_only=True)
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
