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
pip install -r requirements-dev.txt
REKA_STOCK_FILE=/path/stock.xlsx REKA_SALES_FILE=/path/sales.xlsx pytest
```
ห้าม commit ไฟล์ข้อมูลจริงเข้า repo (มีข้อมูลลูกค้า)

## รันในเครื่อง
```
pip install -r requirements-dev.txt
export REKA_LOGIN_EMAIL=... REKA_SESSION_SECRET=<สุ่ม 32 ตัวอักษรขึ้นไป>
export REKA_LOGIN_PASSWORD_HASH=$(cd backend && python -m reka_core.auth)
python dev.py   # เปิด http://localhost:8000
```

## Deploy (Vercel ฟรี)
1. Vercel → Add New → Project → Import `reka` (Application Preset ต้องเป็น FastAPI)
2. Settings → Environment Variables: `REKA_LOGIN_EMAIL` และ `REKA_LOGIN_PASSWORD` (หรือ `REKA_LOGIN_PASSWORD_HASH`), ใส่ `REKA_SESSION_SECRET` เพิ่มได้ถ้าต้องการ
3. Redeploy

ไฟล์ Excel ถูกอ่านในเบราว์เซอร์ (`public/xlsx-lite.js`) แล้วส่งเฉพาะคอลัมน์ที่ใช้ไปที่ API
ชื่อ/ที่อยู่ลูกค้าไม่ถูกส่ง และเบอร์โทรถูก hash ก่อนส่ง
