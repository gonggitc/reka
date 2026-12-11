"""ส่งออกรายงานสต็อกเป็น Excel (หัวคอลัมน์ภาษาไทย) ตามสีมาตรฐาน Reka"""
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment

F = {k: PatternFill('solid', fgColor=v) for k, v in {
    'ปกติ': 'FFFFFF', 'ใกล้หมด': 'FEF3C7', 'หมด': 'FEE2E2', 'sub': 'D1FAE5',
    'total': '1B4332', 'head': '0D1B2A'}.items()}
WHITE = Font(color='FFFFFF', bold=True)
# คอลัมน์สั่งผลิต — เว้นว่างให้ทีมกรอกเอง (Gong ขอ 11 ธ.ค. 2569)
ORDER_COLS = ['Tops Order', 'Pants Order']


def stock_excel(report, generated: str) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = 'สรุป'
    ws['A1'] = f'Reka Scrubs — รายงานสต็อก ({report["segment_th"]})'
    ws['A1'].font = Font(bold=True, size=14)
    ws['A2'] = f'สร้างเมื่อ {generated} · ใกล้หมด = เหลือ 1–{report["low_max"]} ชิ้น'
    head = ['ประเภทสินค้า', 'จำนวนสี', 'เสื้อคงเหลือ', 'กางเกงคงเหลือ', 'หมด (SKU)', 'ใกล้หมด (SKU)'] + ORDER_COLS
    for c, h in enumerate(head, 1):
        cell = ws.cell(3, c, h)
        cell.fill, cell.font = F['head'], WHITE
    for i, s in enumerate(report['sheets'], 4):
        for c, v in enumerate([s['sheet'], len(s['colors']), s['top'], s['pant'], s['out'], s['low']], 1):
            ws.cell(i, c, v)
    ws.column_dimensions['A'].width = 26

    for s in report['sheets']:
        w = wb.create_sheet(s['sheet'][:31])
        for c, h in enumerate(['สี', 'ไซส์', 'เสื้อคงเหลือ', 'กางเกงคงเหลือ', 'สถานะ'] + ORDER_COLS, 1):
            cell = w.cell(1, c, h)
            cell.fill, cell.font = F['head'], WHITE
        r = 2
        for col in s['colors']:
            for x in col['rows']:
                for c, v in enumerate([col['color'], x['size'], x['top'], x['pant'], x['status'], None, None], 1):
                    w.cell(r, c, v).fill = F[x['status']]
                r += 1
            for c, v in enumerate([f'{col["color"]} — รวม ({len(col["rows"])} ไซส์)', None,
                                   col['top'], col['pant'], None, None, None], 1):
                w.cell(r, c, v).fill = F['sub']
            r += 1
        for c, v in enumerate([f'รวม — {len(s["colors"])} สี', None, s['top'], s['pant'], None, None, None], 1):
            cell = w.cell(r, c, v)
            cell.fill, cell.font = F['total'], WHITE
        w.column_dimensions['A'].width = 34
        w.column_dimensions['F'].width = w.column_dimensions['G'].width = 13
        w.freeze_panes = 'A2'
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
