"""ตรวจหัวคอลัมน์ของไฟล์ที่อัปโหลด"""

STOCK_COLUMNS = ['รหัสสินค้า', 'ชื่อสินค้า', 'สต็อก', 'จอง', 'คงเหลือ']
SALES_COLUMNS = ['รหัสสินค้า', 'สินค้า', 'ราคา', 'จำนวน', 'เลขที่ออเดอร์',
                 'ยอดขายออเดอร์', 'เบอร์โทร', 'ช่องทางติดต่อ', 'หมายเหตุ', 'วันที่สร้าง']


class FileFormatError(ValueError):
    """ไฟล์ไม่ตรงรูปแบบ ข้อความเป็นภาษาไทยเพื่อแสดงให้ผู้อัปโหลด"""


def header_index(header, required, kind):
    names = [str(h).strip() if h is not None else '' for h in header]
    missing = [c for c in required if c not in names]
    if missing:
        raise FileFormatError(
            f'ไฟล์{kind}ไม่ครบ: ไม่พบคอลัมน์ ' + ', '.join(missing))
    return {n: i for i, n in enumerate(names) if n}


def detect_kind(header):
    names = {str(h).strip() for h in header if h is not None}
    if 'คงเหลือ' in names and 'จอง' in names:
        return 'stock'
    if 'เลขที่ออเดอร์' in names:
        return 'sales'
    return None
