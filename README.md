# Reka Analytics — เว็บไซต์ภายใน

เว็บไซต์ภาษาไทยสำหรับพนักงาน Reka Scrubs: อัปโหลดไฟล์สต็อก / ยอดขาย แล้วได้รายงานทันที
ข้อมูลทั้งหมดเก็บในระบบ (ไม่ใช้ Google Drive)

## โครงสร้าง
- `backend/reka_core/` — ตรรกะการอ่านไฟล์และคำนวณรายงาน (ย้ายมาจาก skill reka-analytics)
  - `columns.py` — ตรวจหัวคอลัมน์ของไฟล์ แจ้งเป็นภาษาไทยเมื่อคอลัมน์หาย
  - `stock.py` — อ่านไฟล์สต็อก (`Data_DD-MM-YYYY.xlsx`)
  - `sales.py` — อ่านไฟล์ยอดขาย + จัดกลุ่มช่องทาง
  - `codes.py` — แยกรหัสสินค้า `{prefix}{สี}-{ไซส์}[j]`
- `frontend/` — (กำลังทำ) Next.js หน้าเว็บภาษาไทย

## ทดสอบ
```
cd backend
pip install -r requirements.txt
REKA_STOCK_FILE=/path/stock.xlsx REKA_SALES_FILE=/path/sales.xlsx pytest
```
ห้าม commit ไฟล์ข้อมูลจริงเข้า repo (มีข้อมูลลูกค้า)
