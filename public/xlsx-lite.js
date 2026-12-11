// อ่านไฟล์ .xlsx ในเบราว์เซอร์แบบไม่ใช้ไลบรารีภายนอก (zip + XML) — คืนค่าแถวของ sheet แรก
// รองรับ shared strings, inline strings, ตัวเลข, และวันที่แบบตัวเลข (แปลงเป็น Date ตาม numFmt)
async function readXlsxRows(buf) {
  const dv = new DataView(buf), u8 = new Uint8Array(buf);
  let eocd = -1;
  for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
  if (eocd < 0) throw new Error('ไฟล์นี้ไม่ใช่ไฟล์ Excel (.xlsx)');
  const n = dv.getUint16(eocd + 10, true); let p = dv.getUint32(eocd + 16, true);
  const entries = {};
  const dec = new TextDecoder();
  for (let i = 0; i < n; i++) {
    const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true);
    const nl = dv.getUint16(p + 28, true), el = dv.getUint16(p + 30, true), cl = dv.getUint16(p + 32, true);
    const off = dv.getUint32(p + 42, true), name = dec.decode(u8.subarray(p + 46, p + 46 + nl));
    entries[name] = {method, csize, off}; p += 46 + nl + el + cl;
  }
  async function text(name) {
    const e = entries[name]; if (!e) return null;
    const lh = e.off, start = lh + 30 + dv.getUint16(lh + 26, true) + dv.getUint16(lh + 28, true);
    const data = u8.subarray(start, start + e.csize);
    if (e.method === 0) return dec.decode(data);
    const s = new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    return await new Response(s).text();
  }
  const xml = (s) => new DOMParser().parseFromString(s, 'application/xml');
  // หา sheet แรกจาก workbook rels
  let sheetPath = 'xl/worksheets/sheet1.xml';
  const wb = await text('xl/workbook.xml'), rels = await text('xl/_rels/workbook.xml.rels');
  if (wb && rels) {
    const first = xml(wb).getElementsByTagName('sheet')[0];
    const rid = first && (first.getAttribute('r:id') || first.getAttributeNS('http://schemas.openxmlformats.org/officeDocument/2006/relationships', 'id'));
    for (const r of xml(rels).getElementsByTagName('Relationship')) if (r.getAttribute('Id') === rid) {
      const t = r.getAttribute('Target'); sheetPath = t.startsWith('/') ? t.slice(1) : 'xl/' + t.replace(/^\.\//, '');
    }
  }
  const ss = [];
  const sst = await text('xl/sharedStrings.xml');
  if (sst) for (const si of xml(sst).getElementsByTagName('si')) ss.push(Array.from(si.getElementsByTagName('t')).map((t) => t.textContent).join(''));
  // รูปแบบวันที่จาก styles
  const dateStyle = new Set();
  const st = await text('xl/styles.xml');
  if (st) {
    const d = xml(st), custom = {};
    for (const f of d.getElementsByTagName('numFmt')) custom[f.getAttribute('numFmtId')] = f.getAttribute('formatCode');
    const xfs = d.getElementsByTagName('cellXfs')[0];
    if (xfs) Array.from(xfs.getElementsByTagName('xf')).forEach((xf, i) => {
      const id = +xf.getAttribute('numFmtId');
      if ((id >= 14 && id <= 22) || (custom[id] && /[dmy]/i.test(custom[id].replace(/\[[^\]]*\]|"[^"]*"/g, '')))) dateStyle.add(i);
    });
  }
  const sheet = await text(sheetPath);
  if (!sheet) throw new Error('อ่านข้อมูลในไฟล์ไม่ได้');
  const col = (ref) => { let c = 0; for (const ch of ref) { if (ch >= 'A' && ch <= 'Z') c = c * 26 + ch.charCodeAt(0) - 64; else break; } return c - 1; };
  const rows = [];
  for (const row of xml(sheet).getElementsByTagName('row')) {
    const out = [];
    for (const c of row.getElementsByTagName('c')) {
      const t = c.getAttribute('t'), v = c.getElementsByTagName('v')[0], i = col(c.getAttribute('r') || 'A');
      let val = null;
      if (t === 's') val = ss[+v?.textContent];
      else if (t === 'inlineStr') val = Array.from(c.getElementsByTagName('t')).map((x) => x.textContent).join('');
      else if (t === 'str' || t === 'b' || t === 'e') val = v ? v.textContent : null;
      else if (v) {
        const num = +v.textContent;
        val = dateStyle.has(+c.getAttribute('s')) ? new Date(Math.round((num - 25569) * 864e5) + new Date().getTimezoneOffset() * 6e4) : num;
      }
      out[i] = val;
    }
    for (let k = 0; k < out.length; k++) if (out[k] === undefined) out[k] = null;
    rows[(+row.getAttribute('r') || rows.length + 1) - 1] = out;
  }
  return Array.from(rows, (r) => r || []);
}
