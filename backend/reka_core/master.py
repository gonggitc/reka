"""ฐานข้อมูลรหัสสินค้า (แทน Product_code_fixed.xlsx) + ตัวตรวจจับรหัสใหม่ 3 ระดับ"""
from dataclasses import dataclass, field
import re
import openpyxl
from .codes import parse_code, SIZES

NON_UNIFORM_LINES = ('others', 'underscrubs', 'shoes', 'gown', 'suit')


@dataclass
class Product:
    code: str
    color: str
    product_line: str
    size: str

    @property
    def is_uniform(self):
        pl = (self.product_line or '').lower()
        return bool(pl) and not any(x in pl for x in NON_UNIFORM_LINES)


@dataclass
class Master:
    products: dict = field(default_factory=dict)   # CODE(upper) -> Product

    def color_map(self):
        """(prefix-independent) รหัสสี -> set ของชื่อสี ที่พบใน master"""
        out = {}
        for p in self.products.values():
            pc = parse_code(p.code)
            if pc.color and p.color:
                out.setdefault(pc.color.upper(), set()).add(p.color)
        # ใช้ชื่อสีที่เดาได้จากรหัสอื่นที่ใช้รหัสสีเดียวกัน
    by_abbr = {}
    for n in out:
        if n.color_abbr and n.color_guess:
            by_abbr.setdefault(n.color_abbr.upper(), n.color_guess)
    for n in out:
        if n.color_abbr and not n.color_guess:
            n.color_guess = by_abbr.get(n.color_abbr.upper())
    return out

    def prefix_lines(self):
        """prefix -> product line ที่พบ"""
        out = {}
        for p in self.products.values():
            pc = parse_code(p.code)
            if pc.prefix and p.product_line:
                out.setdefault(pc.prefix, set()).add(p.product_line)
        # ใช้ชื่อสีที่เดาได้จากรหัสอื่นที่ใช้รหัสสีเดียวกัน
    by_abbr = {}
    for n in out:
        if n.color_abbr and n.color_guess:
            by_abbr.setdefault(n.color_abbr.upper(), n.color_guess)
    for n in out:
        if n.color_abbr and not n.color_guess:
            n.color_guess = by_abbr.get(n.color_abbr.upper())
    return out


def load_master_xlsx(path) -> Master:
    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).active
    it = ws.iter_rows(values_only=True)
    h = [str(x).strip() if x else '' for x in next(it)]
    i = {n: k for k, n in enumerate(h)}
    m = Master()
    for r in it:
        code = str(r[i['รหัสสินค้า']] or '').strip()
        if not code:
            continue
        size = str(r[i['Size']] or '')
        size = re.sub(r'^\d+\.', '', size)  # "1.XS" -> "XS"
        m.products[code.upper()] = Product(code, str(r[i['Color']] or '').strip(),
                                           str(r[i['Product']] or '').strip(), size)
    return m


def color_from_name(name: str):
    """เดาชื่อสีจากชื่อสินค้าในไฟล์ขาย เช่น '... สี Space Grey - ...'"""
    m = re.search(r'สี\s*([A-Za-z][A-Za-z ]+?)\s*(?:[-–(]|$)', name or '')
    if m:
        return m.group(1).strip()
    m = re.search(r',\s*([A-Za-z][A-Za-z ]+?)\s+Color', name or '')
    return m.group(1).strip() if m else None


@dataclass
class NewCode:
    code: str
    level: str            # 'A' มั่นใจ, 'B' ไม่แน่ใจ, 'C' ไม่รู้จัก
    reason: str           # ภาษาไทย แสดงให้ผู้อัปโหลด
    prefix: str | None = None
    color_abbr: str | None = None
    color_guess: str | None = None
    size: str | None = None


def detect_new_codes(codes_with_names, master: Master):
    """codes_with_names: iterable ของ (code, ชื่อสินค้าในไฟล์ หรือ '')"""
    cmap = master.color_map()
    plines = master.prefix_lines()
    names = {}
    for code, name in codes_with_names:
        code = str(code or '').strip()
        if code and code.upper() not in master.products:
            g = color_from_name(name)
            if code not in names or (g and not names[code]):
                names[code] = g
    out = []
    for code, guess in names.items():
        pc = parse_code(code)
        if not pc.prefix or pc.prefix not in plines:
            out.append(NewCode(code, 'C', 'ไม่รู้จักประเภทสินค้า ต้องเลือกประเภทเอง',
                               size=pc.size, color_guess=guess))
            continue
        abbr = pc.color.upper()
        known = cmap.get(abbr)
        if len(pc.candidates) > 1:
            lvl, why = 'B', 'อ่านรหัสได้มากกว่าหนึ่งแบบ'
        elif not pc.color.isupper():
            lvl, why = 'B', f'รหัสสี "{pc.color}" ไม่ใช่รูปแบบมาตรฐาน'
        elif not known:
            lvl, why = 'B', f'สีใหม่ "{abbr}" ยังไม่มีในระบบ'
        elif len(known) > 1:
            lvl, why = 'B', f'รหัสสี "{abbr}" ใช้กับหลายชื่อสี: ' + ', '.join(sorted(known))
        elif guess and guess.replace(' ', '').lower() != next(iter(known)).replace(' ', '').lower():
            lvl, why = 'B', f'ชื่อสีในไฟล์ "{guess}" ไม่ตรงกับ "{next(iter(known))}"'
        elif pc.size not in SIZES:
            lvl, why = 'B', f'ไซส์ "{pc.size}" ไม่อยู่ในรายการ'
        else:
            lvl, why = 'A', f'เพิ่มไซส์/ประเภทใหม่ของสี {next(iter(known))} ที่มีอยู่แล้ว'
        out.append(NewCode(code, lvl, why, pc.prefix, pc.color,
                           next(iter(known)) if known and len(known) == 1 and lvl == 'A' else guess,
                           pc.size))
    # ใช้ชื่อสีที่เดาได้จากรหัสอื่นที่ใช้รหัสสีเดียวกัน
    by_abbr = {}
    for n in out:
        if n.color_abbr and n.color_guess:
            by_abbr.setdefault(n.color_abbr.upper(), n.color_guess)
    for n in out:
        if n.color_abbr and not n.color_guess:
            n.color_guess = by_abbr.get(n.color_abbr.upper())
    return out
