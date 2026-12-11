"""อ่านไฟล์ยอดขาย + จัดกลุ่มช่องทาง (กฎจาก skill reka-analytics)"""
from dataclasses import dataclass
from datetime import datetime
import openpyxl
from .columns import SALES_COLUMNS, header_index

ECOM_CHANNELS = {'Shopee', 'Lazada', 'Line Shopping', 'Website'}


def get_channel(raw, note):
    ns = str(note or '').lower()
    if '[shift]' in ns:
        return None                       # ตัดออกจากทุกการคำนวณ
    if '[shop]' in ns or '[shyop]' in ns:
        return 'Shops'
    if '[group]' in ns or '[groups]' in ns:
        return 'Group Orders'
    r = str(raw or '').strip().lower()
    if r in ('facebook', 'line_oa'):
        return 'Admin'
    return {'shopee': 'Shopee', 'lazada': 'Lazada', 'woocommerce': 'Website',
            'line shopping': 'Line Shopping'}.get(r, 'Other')


def segment_of(channel):
    return 'ecom' if channel in ECOM_CHANNELS else 'nonecom'


@dataclass
class SalesRow:
    code: str
    name: str
    price: float
    qty: int
    order_no: str
    order_total: float
    phone: str
    channel: str
    embroidery: bool
    created: datetime | None


def _date(v):
    if isinstance(v, datetime):
        return v
    try:
        return datetime.strptime(str(v).strip(), '%d/%m/%Y %H:%M')
    except (TypeError, ValueError):
        return None


def read_sales(path):
    """คืน (rows, excluded_shift_count)"""
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    return parse_sales_rows(ws.iter_rows(values_only=True))


def parse_sales_rows(rows):
    """rows: iterable โดยแถวแรกคือหัวคอลัมน์ คืน (rows, excluded_shift_count)"""
    it = iter(rows)
    idx = header_index(next(it), SALES_COLUMNS, 'ยอดขาย')
    rows, shift = [], 0
    for r in it:
        code = str(r[idx['รหัสสินค้า']] or '').strip()
        if not code:
            continue
        note = r[idx['หมายเหตุ']]
        ch = get_channel(r[idx['ช่องทางติดต่อ']], note)
        if ch is None:
            shift += 1
            continue
        if code.startswith('Group'):
            ch = 'Group Orders'
        rows.append(SalesRow(
            code, str(r[idx['สินค้า']] or ''), float(r[idx['ราคา']] or 0),
            int(r[idx['จำนวน']] or 0), str(r[idx['เลขที่ออเดอร์']] or ''),
            float(r[idx['ยอดขายออเดอร์']] or 0), str(r[idx['เบอร์โทร']] or ''),
            ch, 'ปักชื่อ' in str(note or ''), _date(r[idx['วันที่สร้าง']])))
    return rows, shift
