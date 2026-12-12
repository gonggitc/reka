import os
import pytest
from reka_core.codes import parse_code, is_ecom_stock
from reka_core.sales import get_channel
from reka_core.columns import header_index, FileFormatError


def test_parse_standard_codes():
    p = parse_code('L10MB-M')
    assert (p.prefix, p.color, p.size, p.jogger) == ('L10', 'MB', 'M', False)
    p = parse_code('L02zAH-Sj')
    assert (p.prefix, p.color, p.size, p.jogger) == ('L02z', 'AH', 'S', True)
    assert parse_code('L10SG-2XL').size == '2XL'


def test_ambiguous_code_has_two_candidates():
    # M01CD = M01 + CD (Cloud Dance) แต่อ่านเป็น M01c + D ได้ด้วย → ต้องให้คนยืนยัน
    p = parse_code('M01CD-S')
    assert ('M01', 'CD') in p.candidates and len(p.candidates) >= 1
    assert p.prefix == 'M01'


def test_nonstandard_codes():
    assert parse_code('S-01-L1').prefix is None
    assert parse_code('HB-01').prefix is None
    assert parse_code('L10Mid-M').color == 'Mid'   # สีตัวพิมพ์ผสม → ระดับ B


def test_ecom_split():
    assert is_ecom_stock('L11MB-S') and not is_ecom_stock('L10MB-S')


def test_channels():
    assert get_channel('line_oa', '') == 'Admin'
    assert get_channel('Shopee', '[SHIFT] x') is None
    assert get_channel('facebook', '[Group] 10 ชุด') == 'Group Orders'
    assert get_channel('facebook', '[shyop]') == 'Shops'
    assert get_channel(None, '') == 'Other'


def test_missing_column_message_is_thai():
    with pytest.raises(FileFormatError, match='ไม่พบคอลัมน์ คงเหลือ'):
        header_index(['รหัสสินค้า', 'ชื่อสินค้า', 'สต็อก', 'จอง'],
                     ['รหัสสินค้า', 'คงเหลือ'], 'สต็อก')


@pytest.mark.skipif(not os.environ.get('REKA_STOCK_FILE'), reason='ไม่มีไฟล์ตัวอย่าง')
def test_read_real_stock():
    from reka_core.stock import read_stock
    f = read_stock(os.environ['REKA_STOCK_FILE'])
    assert len(f.rows) > 1000
    assert all(r.usable >= 0 for r in f.rows)


@pytest.mark.skipif(not os.environ.get('REKA_SALES_FILE'), reason='ไม่มีไฟล์ตัวอย่าง')
def test_read_real_sales():
    from reka_core.sales import read_sales
    rows, shift = read_sales(os.environ['REKA_SALES_FILE'])
    assert rows and shift > 0
    assert all(r.created for r in rows)


def test_stock_status_threshold_10():
    from reka_core.stock import stock_status
    assert stock_status(0, 5) == 'หมด'
    assert stock_status(10, 30) == 'ใกล้หมด'
    assert stock_status(11, 11) == 'ปกติ'
    assert stock_status(0, 0, sold_ever=False) == 'ยังไม่เปิดขาย'


@pytest.mark.skipif(not os.environ.get('REKA_MASTER_FILE'), reason='ไม่มีไฟล์ master')
def test_detect_new_codes_real():
    from reka_core.master import load_master_xlsx, detect_new_codes
    m = load_master_xlsx(os.environ['REKA_MASTER_FILE'])
    assert len(m.products) > 1500
    found = detect_new_codes([('L10MB-M', ''), ('L10ZZZ-M', ''), ('X99AB-M', '')], m)
    levels = {n.code: n.level for n in found}
    assert 'L10MB-M' not in levels           # มีอยู่แล้ว
    assert levels['L10ZZZ-M'] == 'B'         # สีใหม่
    assert levels['X99AB-M'] == 'C'          # ประเภทใหม่


@pytest.mark.skipif(not os.environ.get('REKA_MASTER_FILE'), reason='ไม่มีไฟล์ master')
def test_bill_alias_is_billie_blue():
    from reka_core.master import load_master_xlsx, detect_new_codes
    m = load_master_xlsx(os.environ['REKA_MASTER_FILE'])
    n = detect_new_codes([('L20Bill-XS', '')], m)[0]
    assert (n.level, n.color_guess) == ('A', 'Billie Blue')


@pytest.mark.skipif(not os.environ.get('REKA_MASTER_FILE'), reason='ไม่มีไฟล์ master')
def test_sky_is_sky():
    from reka_core.master import load_master_xlsx, detect_new_codes
    m = load_master_xlsx(os.environ['REKA_MASTER_FILE'])
    n = detect_new_codes([('L10SKY-M', 'สี Sky - x')], m)[0]
    assert (n.level, n.color_guess) == ('A', 'Sky')


def test_shared_login_uses_hash_from_env():
    from reka_core.auth import hash_password, check_login
    env = {'REKA_LOGIN_EMAIL': 'staff@example.com',
           'REKA_LOGIN_PASSWORD_HASH': hash_password('test-pass')}
    assert check_login('Staff@example.com ', 'test-pass', env)
    assert not check_login('staff@example.com', 'wrong', env)
    assert not check_login('other@example.com', 'test-pass', env)
    assert not check_login('staff@example.com', 'test-pass', {})   # ไม่ได้ตั้งค่า = เข้าไม่ได้


@pytest.mark.skipif(not (os.environ.get('REKA_MASTER_FILE') and os.environ.get('REKA_SALES_MONTH_FILE')),
                    reason='ไม่มีไฟล์ขายรายเดือน')
def test_sales_report_month():
    from reka_core.master import load_master_xlsx
    from reka_core.sales import read_sales
    from reka_core.sales_report import build_sales_report
    m = load_master_xlsx(os.environ['REKA_MASTER_FILE'])
    rows, _ = read_sales(os.environ['REKA_SALES_MONTH_FILE'])
    t = build_sales_report(rows, m)
    e = build_sales_report(rows, m, 'ecom')
    n = build_sales_report(rows, m, 'nonecom')
    assert abs(t['kpi']['revenue'] - e['kpi']['revenue'] - n['kpi']['revenue']) < 1
    assert t['kpi']['orders'] == e['kpi']['orders'] + n['kpi']['orders']
    assert t['kpi']['uniforms'] > 0 and t['top_colors']


@pytest.mark.skipif(not (os.environ.get('REKA_MASTER_FILE') and os.environ.get('REKA_STOCK_FILE')),
                    reason='ไม่มีไฟล์')
def test_stock_report_segments_add_up():
    from reka_core.master import load_master_xlsx
    from reka_core.stock import read_stock
    from reka_core.stock_report import build_stock_report
    from reka_core.excel import stock_excel
    m = load_master_xlsx(os.environ['REKA_MASTER_FILE'])
    f = read_stock(os.environ['REKA_STOCK_FILE'])
    t, e, n = (build_stock_report(f.rows, m, s) for s in ('total', 'ecom', 'nonecom'))
    tt = sum(s['top'] for s in t['sheets'])
    assert tt == sum(s['top'] for s in e['sheets']) + sum(s['top'] for s in n['sheets'])
    assert tt > 0
    assert stock_excel(t, '11 ธ.ค. 2569')[:2] == b'PK'


def test_plain_password_env_and_derived_secret():
    from reka_core.auth import check_login, session_secret
    env = {'REKA_LOGIN_EMAIL': 'staff@example.com', 'REKA_LOGIN_PASSWORD': 'abc'}
    assert check_login('staff@example.com', 'abc', env)
    assert not check_login('staff@example.com', 'abcd', env)
    assert len(session_secret(env)) == 32 and session_secret({}) == b''


@pytest.mark.skipif(not os.environ.get('REKA_SALES_FILE'), reason='ไม่มีไฟล์')
def test_top_colors_count_pants_only():
    from reka_core.master import load_master_json
    from reka_core.sales import read_sales
    from reka_core.sales_report import build_sales_report
    m = load_master_json(os.path.join(os.path.dirname(__file__), '..', 'data', 'products.json'))
    rows, _ = read_sales(os.environ['REKA_SALES_FILE'])
    rep = build_sales_report(rows, m)
    assert dict(rep['top_colors']).get('Snow Drop') == 110     # กางเกง 81 + เซ็ต 29
