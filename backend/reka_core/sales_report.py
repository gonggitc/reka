"""คำนวณรายงานยอดขาย (KPI, ช่องทาง, สี, ประเภทสินค้า, ปักชื่อ) ตามกฎ skill reka-analytics"""
from collections import defaultdict
from .sales import segment_of
from .master import COLOR_ALIASES
from .codes import parse_code, PREFIXES
import re


def normalize_color(name: str) -> str:
    """'MidnightBlue' -> 'Midnight Blue', 'SpaceGrey' -> 'Space Grey'"""
    return re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', (name or '').strip())


def is_pants_line(product_line: str, code: str) -> bool:
    """นับเป็น 1 ชุด เมื่อเป็นกางเกง, ชุดเซ็ต (3.*) หรือออเดอร์กลุ่ม (4.Group / Group-*)"""
    pl = (product_line or '').lower()
    return pl.startswith(('2.', '3.', '4.')) or str(code).startswith('Group')


def build_sales_report(rows, master, segment='total'):
    """rows: ผลจาก read_sales (ตัด [shift] แล้ว), segment: total / ecom / nonecom"""
    if segment != 'total':
        rows = [r for r in rows if segment_of(r.channel) == segment]

    orders = {}
    for r in rows:
        orders.setdefault(r.order_no, r)
    revenue = sum(o.order_total for o in orders.values())

    ch = defaultdict(lambda: {'revenue': 0.0, 'orders': 0, 'uniforms': 0})
    for o in orders.values():
        ch[o.channel]['revenue'] += o.order_total
        ch[o.channel]['orders'] += 1

    colors, types = defaultdict(int), defaultdict(int)
    uniforms, unknown = 0, set()
    for r in rows:
        p = master.products.get(r.code.upper())
        if p is None:
            unknown.add(r.code)
        line = p.product_line if p else ''
        if is_pants_line(line, r.code):
            uniforms += r.qty
            ch[r.channel]['uniforms'] += r.qty
        if p and p.is_uniform:
            types[line] += r.qty
            # สีที่ขายดี: นับเฉพาะกางเกง/เซ็ต (1 ชุด = 1 กางเกง) — Gong 12 ธ.ค. 2569
            if (is_pants_line(line, r.code) and not line.startswith('4.')
                    and p.color.lower() != 'custom'):
                colors[normalize_color(p.color) or 'ไม่ทราบสี'] += r.qty
        elif p is None:
            pc = parse_code(r.code)
            if (pc.color and pc.color.upper() in COLOR_ALIASES
                    and pc.prefix and PREFIXES[pc.prefix][1] in ('pant', 'set')):
                colors[COLOR_ALIASES[pc.color.upper()]] += r.qty

    emb = sum(o.order_total for o in orders.values() if o.embroidery)
    ecom = sum(v['revenue'] for k, v in ch.items() if segment_of(k) == 'ecom')
    channels = sorted(
        ({'channel': k, **v, 'aov': v['revenue'] / v['orders'] if v['orders'] else 0,
          'share': v['revenue'] / revenue if revenue else 0, 'ecom': segment_of(k) == 'ecom'}
         for k, v in ch.items()),
        key=lambda x: x['uniforms'], reverse=True)
    dates = [r.created for r in rows if r.created]
    return {
        'segment': segment,
        'period': (min(dates), max(dates)) if dates else None,
        'kpi': {'revenue': revenue, 'orders': len(orders),
                'aov': revenue / len(orders) if orders else 0,
                'uniforms': uniforms,
                'customers': len({o.phone for o in orders.values() if o.phone})},
        'segment_split': {'ecom': ecom, 'nonecom': revenue - ecom},
        'channels': channels,
        'top_colors': sorted(colors.items(), key=lambda x: -x[1])[:10],
        'product_types': sorted(types.items(), key=lambda x: -x[1]),
        'embroidery': {'yes': emb, 'no': revenue - emb},
        'unknown_codes': sorted(unknown),
    }
