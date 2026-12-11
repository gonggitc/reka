"""รายงานสต็อก (ไม่มี velocity) — จัดเข้า sheet, บวก Online Set bonus, แยก segment ตาม prefix"""
import re
from collections import defaultdict
from .codes import parse_code, PREFIXES, SIZES, ECOM_SET_PREFIXES
from .master import COLOR_ALIASES
from .sales_report import normalize_color
from .stock import stock_status, LOW_STOCK_MAX

SHEETS = ['Men Crew', 'Men Straight', 'Men Zippolo', 'Women Jogger', 'Women Straight',
          'Women Zippolo', 'Women Zippolo Jogger', 'Women Zippolo Barrel', 'Women Barrel']
SHEET_TH = {
    'Men Crew': 'ชาย ปกกลม', 'Men Straight': 'ชาย ขาตรง', 'Men Zippolo': 'ชาย Zippolo',
    'Women Jogger': 'หญิง Jogger', 'Women Straight': 'หญิง ขาตรง',
    'Women Zippolo': 'หญิง Zippolo', 'Women Zippolo Jogger': 'หญิง Zippolo Jogger',
    'Women Zippolo Barrel': 'หญิง Zippolo Barrel', 'Women Barrel': 'หญิง Barrel',
}
SEGMENT_TH = {'total': 'ทั้งหมด', 'ecom': 'E-commerce', 'nonecom': 'Non-e-commerce'}
_LABEL = re.compile(r'^(2XL|XL|XS|S|M|L)(j?)')


def _size(row, pc):
    """อ่านไซส์จากชื่อสินค้าก่อน (รหัสเดียวกันอาจมีทั้ง S และ Sj) ถ้าอ่านไม่ได้ใช้จากรหัส"""
    m = _LABEL.match(row.size_label or '')
    if m:
        return m.group(1), bool(m.group(2)) or pc.jogger
    return pc.size, pc.jogger


def build_stock_report(stock_rows, master, segment='total', low_max=LOW_STOCK_MAX):
    items = []          # (prefix, color_abbr, color_name, size, jogger, qty, code)
    unknown, skipped = set(), 0
    cmap = master.color_map()
    for r in stock_rows:
        pc = parse_code(r.code)
        p = master.products.get(r.code.upper())
        if p is not None and not p.is_uniform:
            skipped += 1
            continue
        if not pc.prefix or not pc.size:
            if p is None:
                unknown.add(r.code)
            else:
                skipped += 1        # มีใน master แต่ไม่ใช่รหัสรูปแบบ ไซส์ (เช่น Custom, Group)
            continue
        abbr = pc.color.upper()
        name = (p.color if p and p.color else None) or COLOR_ALIASES.get(abbr)
        if name is None and len(cmap.get(abbr, ())) == 1:
            name = next(iter(cmap[abbr]))       # ระดับ A: สีที่มีอยู่แล้ว
        if name is None:
            unknown.add(r.code)
            name = abbr
        size, j = _size(r, pc)
        items.append((pc.prefix, abbr, normalize_color(name), size, j, r.usable, r.code))

    colors_of = defaultdict(set)
    for pfx, abbr, *_ in items:
        colors_of[pfx].add(abbr)

    def sheet_for(pfx, abbr, j):
        if pfx in ('L10', 'L11'):
            if j:
                return 'Women Jogger'
            if pfx == 'L10' and abbr in colors_of['L03'] and abbr not in colors_of['L01']:
                return 'Women Barrel'
            return 'Women Straight'
        if pfx == 'L20':
            if j:
                return 'Women Zippolo Jogger'
            return 'Women Zippolo Barrel' if abbr in colors_of['L03z'] else 'Women Zippolo'
        return PREFIXES[pfx][0]

    grid = defaultdict(lambda: {'top': 0, 'pant': 0})
    names = {}
    for pfx, abbr, name, size, j, qty, code in items:
        is_set = pfx in ECOM_SET_PREFIXES
        if segment == 'ecom' and not is_set:
            continue
        if segment == 'nonecom' and is_set:
            continue
        sheet = sheet_for(pfx, abbr, j)
        key = (sheet, abbr, size)
        names[key] = name
        role = PREFIXES[pfx][1]
        if role in ('top', 'set'):
            grid[key]['top'] += qty
        if role in ('pant', 'set'):
            grid[key]['pant'] += qty

    order = {s: i for i, s in enumerate(SIZES)}
    sheets = []
    for sheet in SHEETS:
        keys = sorted((k for k in grid if k[0] == sheet),
                      key=lambda k: (names[k].lower(), order.get(k[2], 99)))
        colors = []
        for k in keys:
            if not colors or colors[-1]['abbr'] != k[1]:
                colors.append({'abbr': k[1], 'color': names[k], 'rows': []})
            g = grid[k]
            colors[-1]['rows'].append({'size': k[2], 'top': g['top'], 'pant': g['pant'],
                                       'status': stock_status(g['top'], g['pant'], low_max=low_max)})
        for c in colors:
            c['top'] = sum(x['top'] for x in c['rows'])
            c['pant'] = sum(x['pant'] for x in c['rows'])
        allrows = [x for c in colors for x in c['rows']]
        sheets.append({
            'sheet': sheet, 'name_th': SHEET_TH[sheet], 'colors': colors,
            'top': sum(c['top'] for c in colors), 'pant': sum(c['pant'] for c in colors),
            'out': sum(1 for x in allrows if x['status'] == 'หมด'),
            'low': sum(1 for x in allrows if x['status'] == 'ใกล้หมด'),
        })
    return {'segment': segment, 'segment_th': SEGMENT_TH[segment], 'low_max': low_max,
            'sheets': sheets, 'unknown_codes': sorted(unknown), 'skipped_non_uniform': skipped}
