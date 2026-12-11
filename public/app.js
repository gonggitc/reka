// Reka Analytics — หน้าเว็บ (ภาษาไทย)
const $ = (s) => document.querySelector(s);
const STOCK_COLS = ['รหัสสินค้า', 'ชื่อสินค้า', 'สต็อก', 'จอง', 'คงเหลือ'];
const SALES_COLS = ['รหัสสินค้า', 'สินค้า', 'ราคา', 'จำนวน', 'เลขที่ออเดอร์', 'ยอดขายออเดอร์',
  'เบอร์โทร', 'ช่องทางติดต่อ', 'หมายเหตุ', 'วันที่สร้าง'];
const COLOR_HEX = {'Espresso Black':'#2c1810','Midnight Blue':'#191970','Space Grey':'#6b7280','Ether':'#9bb7d4',
  'Sapwood':'#c8a882','Aldehyde':'#8fbc8f','Purple Iris':'#7b5ea7','Heartwood':'#8b4513','Ash Blue':'#b0c4de',
  'Blush Pink':'#ffb6c1','Lunar':'#c8c8d4','Grey Matter':'#9ca3af','New Alpine Green':'#6b8e6b','French Taupe':'#b09080',
  'Glacier Grey':'#c0c8d0','Billie Blue':'#4169e1','Forest Green':'#228b22','Sun Kissed':'#f4a460','Cloud Dance':'#f0f0f8',
  'Navy Blue':'#003080','Americano':'#6f4e37','Honeydew':'#cfe0a8','Sky':'#87ceeb'};
const HOWTO = {
  stock: `<ol><li>เข้าสู่ระบบ <a href="https://shipnity.com" target="_blank" rel="noopener">shipnity.com</a></li>
    <li>ไปที่เมนู <b>สินค้า</b> &gt; <b>ดึงรายงานสินค้า</b></li>
    <li>กด <b>Export File</b> &gt; <b>ไฟล์เดียว</b> &gt; <b>Export File</b></li>
    <li>นำไฟล์ที่ได้มาอัปโหลดด้านล่าง</li></ol>`,
  sales: `<ol><li>เข้าสู่ระบบ <a href="https://shipnity.com" target="_blank" rel="noopener">shipnity.com</a></li>
    <li>ไปที่เมนู <b>ประวัติ</b> &gt; <b>สินค้าในออเดอร์</b></li>
    <li>เปลี่ยน <b>วันที่สร้าง</b> เป็นช่วงวันที่ที่ต้องการดึงข้อมูล</li>
    <li>กด <b>ส่งออกข้อมูล</b> &gt; <b>ไฟล์เดียว</b> &gt; <b>Export File</b></li>
    <li>นำไฟล์ที่ได้มาอัปโหลดด้านล่าง</li></ol>`,
};
let tab = 'stock', last = null;
$('#howto').innerHTML = HOWTO.stock;   // last = {kind, rows, newCodes}
const fmt = (n) => Math.round(n).toLocaleString('th-TH');
const baht = (n) => n >= 1e6 ? '฿' + (n / 1e6).toFixed(2) + 'M' : '฿' + fmt(n);
const pct = (a, b) => b ? (a / b * 100).toFixed(1) + '%' : '—';
const esc = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));

async function api(path, body, raw) {
  const r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(body || {}), credentials: 'same-origin'});
  if (r.status === 401 && path !== '/api/login') { show(false); throw new Error('กรุณาเข้าสู่ระบบใหม่'); }
  if (!r.ok) { let d; try { d = (await r.json()).detail; } catch { d = 'เกิดข้อผิดพลาด (' + r.status + ')'; } throw new Error(d); }
  return raw ? r.blob() : r.json();
}

function show(loggedIn) {
  $('#login').hidden = loggedIn; $('#app').hidden = !loggedIn; $('#nav').hidden = !loggedIn;
}

$('#loginForm').onsubmit = async (e) => {
  e.preventDefault(); $('#loginErr').textContent = '';
  const f = new FormData(e.target);
  try { await api('/api/login', {email: f.get('email'), password: f.get('password')}); show(true); }
  catch (err) { $('#loginErr').textContent = err.message; }
};
$('#logout').onclick = async () => { await api('/api/logout'); show(false); };
fetch('/api/me', {credentials: 'same-origin'}).then((r) => show(r.ok)).catch(() => show(false));

document.querySelectorAll('nav [data-tab]').forEach((b) => b.onclick = () => {
  document.querySelectorAll('nav [data-tab]').forEach((x) => x.classList.toggle('on', x === b));
  tab = b.dataset.tab; last = null;
  $('#title').textContent = tab === 'stock' ? 'รายงานสต็อก' : 'รายงานยอดขาย';
  $('#hint').textContent = tab === 'stock' ? 'อัปโหลดไฟล์สต็อก (เช่น Data_10-12-2026.xlsx)'
    : 'อัปโหลดไฟล์ยอดขายรายเดือน — ข้อมูลส่วนตัวลูกค้า (ชื่อ ที่อยู่) จะไม่ถูกส่งออกจากเครื่องคุณ';
  $('#howto').innerHTML = HOWTO[tab];
  $('#file').value = ''; $('#report').innerHTML = ''; $('#codes').innerHTML = ''; $('#err').textContent = '';
});

async function sha(s) {
  const b = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
  return Array.from(new Uint8Array(b).slice(0, 12)).map((x) => x.toString(16).padStart(2, '0')).join('');
}
const p2 = (n) => String(n).padStart(2, '0');
const cellStr = (v) => v instanceof Date
  ? `${p2(v.getDate())}/${p2(v.getMonth() + 1)}/${v.getFullYear()} ${p2(v.getHours())}:${p2(v.getMinutes())}`
  : v === null || v === undefined ? null : String(v);

async function readFile(file, cols) {
  const all = await readXlsxRows(await file.arrayBuffer());
  const head = (all[0] || []).map((h) => String(h ?? '').trim());
  const missing = cols.filter((c) => !head.includes(c));
  if (missing.length) throw new Error('ไฟล์ไม่ครบ: ไม่พบคอลัมน์ ' + missing.join(', ') +
    (tab === 'stock' && head.includes('เลขที่ออเดอร์') ? ' — ไฟล์นี้น่าจะเป็นไฟล์ยอดขาย ลองเปลี่ยนไปที่แท็บรายงานยอดขาย' : '') +
    (tab === 'sales' && head.includes('คงเหลือ') ? ' — ไฟล์นี้น่าจะเป็นไฟล์สต็อก ลองเปลี่ยนไปที่แท็บรายงานสต็อก' : ''));
  const ix = cols.map((c) => head.indexOf(c));
  const rows = [cols];
  const phoneCol = cols.indexOf('เบอร์โทร'), nameCol = cols.indexOf('สินค้า');
  const cache = {};
  for (const r of all.slice(1)) {
    if (!r || r[ix[0]] == null || r[ix[0]] === '') continue;
    const out = ix.map((i) => cellStr(r[i]));
    if (phoneCol >= 0 && out[phoneCol]) out[phoneCol] = cache[out[phoneCol]] ??= await sha(out[phoneCol]);
    if (nameCol >= 0 && out[nameCol]) out[nameCol] = out[nameCol].slice(0, 140);
    rows.push(out);
  }
  return rows;
}

function confirmed() { return JSON.parse(localStorage.getItem('reka_confirmed') || '[]'); }

async function run() {
  $('#err').textContent = ''; $('#busy').hidden = false;
  try {
    const body = {rows: last.rows, segment: $('#segment').value, confirmed: confirmed()};
    const rep = await api('/api/' + last.kind, body);
    last.rep = rep;
    const pending = rep.new_codes.filter((n) => n.level !== 'A' && !confirmed().some((c) => c.code === n.code) && !last.skipped?.includes(n.code));
    renderCodes(rep.new_codes, pending);
    if (pending.length) { $('#report').innerHTML = ''; return; }
    $('#report').innerHTML = last.kind === 'stock' ? stockHtml(rep) : salesHtml(rep);
    bindReport();
  } catch (err) { $('#err').textContent = err.message; }
  finally { $('#busy').hidden = true; }
}

$('#file').onchange = async (e) => {
  const file = e.target.files[0]; if (!file) return;
  if (!$('#uploader').value.trim()) { $('#err').textContent = 'กรุณากรอกชื่อผู้อัปโหลดก่อน'; e.target.value = ''; return; }
  $('#err').textContent = ''; $('#busy').hidden = false; $('#report').innerHTML = ''; $('#codes').innerHTML = '';
  try { last = {kind: tab, rows: await readFile(file, tab === 'stock' ? STOCK_COLS : SALES_COLS), file: file.name, skipped: []}; await run(); }
  catch (err) { $('#err').textContent = err.message; $('#busy').hidden = true; }
};
$('#segment').onchange = () => last && run();

function renderCodes(all, pending) {
  if (!all.length) { $('#codes').innerHTML = ''; return; }
  const auto = all.filter((n) => n.level === 'A');
  const groups = {};
  pending.forEach((n) => { const k = (n.color_abbr || n.code) + '|' + n.level; (groups[k] ??= []).push(n); });
  let h = '<div class="card"><h2>รหัสสินค้าใหม่ในไฟล์นี้</h2>';
  if (auto.length) h += `<p><span class="lvl A">A</span> เพิ่มอัตโนมัติ ${auto.length} รหัส: ` +
    esc([...new Set(auto.map((n) => n.color_guess))].join(', ')) + '</p>';
  if (Object.keys(groups).length) {
    h += '<p class="warn">มีรหัสที่ระบบไม่แน่ใจ กรุณายืนยันชื่อสีหรือกด "ข้ามไปก่อน" ก่อนดูรายงาน</p><table><tr><th>ระดับ</th><th>รหัส</th><th>เหตุผล</th><th>ชื่อสี</th><th></th></tr>';
    Object.entries(groups).forEach(([k, ns], i) => {
      h += `<tr><td><span class="lvl ${ns[0].level}">${ns[0].level}</span></td>
        <td>${esc(ns.slice(0, 3).map((n) => n.code).join(', '))}${ns.length > 3 ? ` และอีก ${ns.length - 3} รหัส` : ''}</td>
        <td>${esc(ns[0].reason)}</td><td><input data-g="${i}" value="${esc(ns[0].color_guess || '')}" placeholder="พิมพ์ชื่อสี"></td>
        <td class="actions"><button data-ok="${i}">ยืนยัน</button><button class="sec" data-skip="${i}">ข้ามไปก่อน</button></td></tr>`;
    });
    h += '</table><p class="foot">ช่วงทดลอง: การยืนยันจะจำไว้ในเครื่องนี้ และจะบันทึกถาวรพร้อมชื่อผู้ยืนยันเมื่อเชื่อมฐานข้อมูลแล้ว</p>';
  }
  $('#codes').innerHTML = h + '</div>';
  const list = Object.values(groups);
  document.querySelectorAll('[data-ok]').forEach((b) => b.onclick = () => {
    const i = +b.dataset.ok, color = document.querySelector(`[data-g="${i}"]`).value.trim();
    if (!color) { alertRow(b, 'กรุณาพิมพ์ชื่อสี'); return; }
    const by = $('#uploader').value.trim();
    localStorage.setItem('reka_confirmed', JSON.stringify(confirmed().concat(
      list[i].map((n) => ({code: n.code, color, by, at: new Date().toISOString()})))));
    run();
  });
  document.querySelectorAll('[data-skip]').forEach((b) => b.onclick = () => {
    last.skipped.push(...list[+b.dataset.skip].map((n) => n.code)); run();
  });
}
function alertRow(b, msg) { b.textContent = msg; setTimeout(() => b.textContent = 'ยืนยัน', 1500); }

function stockHtml(r) {
  const tot = r.sheets.reduce((a, s) => ({top: a.top + s.top, pant: a.pant + s.pant, out: a.out + s.out, low: a.low + s.low}), {top: 0, pant: 0, out: 0, low: 0});
  let h = `<div class="card"><h2>สรุปสต็อก — ${esc(r.segment_th)} · ${esc(r.generated)}</h2>`;
  r.warnings.forEach((w) => h += `<p class="warn">${esc(w)}</p>`);
  if (last.skipped.length) h += `<p class="warn">ข้ามรหัสที่ยังไม่ยืนยัน ${last.skipped.length} รหัส — ไม่รวมในรายงานนี้</p>`;
  h += `<div class="kpis"><div class="kpi"><b>${fmt(tot.top)}</b><span>เสื้อคงเหลือ</span></div>
    <div class="kpi"><b>${fmt(tot.pant)}</b><span>กางเกงคงเหลือ</span></div>
    <div class="kpi" style="border-color:#dc2626"><b>${fmt(tot.out)}</b><span>SKU หมด</span></div>
    <div class="kpi" style="border-color:#d97706"><b>${fmt(tot.low)}</b><span>SKU ใกล้หมด (1–${r.low_max} ชิ้น)</span></div>
    <div class="kpi" style="border-color:var(--gold)"><b>${r.sheets.reduce((a, s) => a + s.colors.length, 0)}</b><span>สี × ประเภท</span></div></div>
    <h3>แยกตามประเภทสินค้า</h3><table><tr><th>ประเภทสินค้า</th><th class="n">จำนวนสี</th><th class="n">เสื้อ</th><th class="n">กางเกง</th><th class="n">หมด</th><th class="n">ใกล้หมด</th></tr>`;
  r.sheets.forEach((s) => h += `<tr><td>${esc(s.sheet)}</td><td class="n">${s.colors.length}</td><td class="n">${fmt(s.top)}</td><td class="n">${fmt(s.pant)}</td><td class="n">${s.out}</td><td class="n">${s.low}</td></tr>`);
  h += `</table><div class="actions noprint"><button id="xlsx">ดาวน์โหลด Excel</button><button class="sec" id="onlyLow">แสดงเฉพาะที่หมด / ใกล้หมด</button></div></div>`;
  r.sheets.filter((s) => s.colors.length).forEach((s) => {
    h += `<details><summary>${esc(s.sheet)} <span class="pill หมด">หมด ${s.out}</span><span class="pill ใกล้หมด">ใกล้หมด ${s.low}</span></summary><div>
      <table><tr><th>สี</th><th>ไซส์</th><th class="n">เสื้อ</th><th class="n">กางเกง</th><th>สถานะ</th></tr>`;
    s.colors.forEach((c) => {
      c.rows.forEach((x) => h += `<tr class="st-${x.status}" data-st="${x.status}"><td><span class="dot" style="background:${COLOR_HEX[c.color] || '#888'}"></span>${esc(c.color)}</td><td>${x.size}</td><td class="n">${x.top}</td><td class="n">${x.pant}</td><td><span class="pill ${x.status}">${x.status}</span></td></tr>`);
      h += `<tr class="sub"><td>${esc(c.color)} — รวม (${c.rows.length} ไซส์)</td><td></td><td class="n">${fmt(c.top)}</td><td class="n">${fmt(c.pant)}</td><td></td></tr>`;
    });
    h += `<tr class="tot"><td>รวม — ${s.colors.length} สี</td><td></td><td class="n">${fmt(s.top)}</td><td class="n">${fmt(s.pant)}</td><td></td></tr></table></div></details>`;
  });
  return h;
}

function bar(v, max, color) { return `<div class="bar"><i style="width:${max ? v / max * 100 : 0}%;background:${color}"></i></div>`; }

function salesHtml(r) {
  const k = r.kpi, rev = k.revenue || 1;
  let h = `<div class="card"><div class="actions noprint" style="float:right"><button id="pdf">พิมพ์ / บันทึก PDF</button></div>
    <h2>รายงานยอดขาย — ${esc(r.period_th || '')}</h2><p class="hint">ช่องทาง: ${esc({total: 'ทั้งหมด', ecom: 'E-commerce', nonecom: 'Non-e-commerce'}[r.segment])} · ตัดแถว [shift] ออก ${r.excluded_shift} แถว</p>
    <div class="kpis"><div class="kpi"><b>${baht(k.revenue)}</b><span>ยอดขายรวม</span></div>
    <div class="kpi" style="border-color:var(--teal-l)"><b>${fmt(k.orders)}</b><span>จำนวนออเดอร์</span></div>
    <div class="kpi" style="border-color:var(--pink)"><b>฿${fmt(k.aov)}</b><span>มูลค่าเฉลี่ย/ออเดอร์</span></div>
    <div class="kpi" style="border-color:var(--green)"><b>${fmt(k.uniforms)}</b><span>ชุดที่ขายได้</span></div>
    <div class="kpi" style="border-color:var(--gold)"><b>${fmt(k.customers)}</b><span>ลูกค้า</span></div></div>`;
  const e = r.segment_split.ecom, n = r.segment_split.nonecom;
  if (r.segment === 'total') h += `<h3>E-commerce / Non-e-commerce</h3><div class="split">
    <div style="width:${e / rev * 100}%;background:var(--teal)">E-commerce ${baht(e)} (${pct(e, rev)})</div>
    <div style="width:${n / rev * 100}%;background:var(--pink)">Non-e-commerce ${baht(n)} (${pct(n, rev)})</div></div>`;
  const maxU = Math.max(...r.channels.map((c) => c.uniforms), 1);
  h += `<h3>ช่องทางการขาย</h3><table><tr><th>ช่องทาง</th><th class="n">ยอดขาย</th><th class="n">ชุด</th><th class="n">เฉลี่ย/ออเดอร์</th><th class="n">สัดส่วน</th><th></th></tr>`;
  r.channels.forEach((c) => h += `<tr><td style="color:${c.ecom ? 'var(--teal)' : 'var(--navy)'};font-weight:${c.ecom ? 700 : 400}">${esc(c.channel)}</td><td class="n">${baht(c.revenue)}</td><td class="n">${fmt(c.uniforms)}</td><td class="n">฿${fmt(c.aov)}</td><td class="n">${pct(c.revenue, rev)}</td><td>${bar(c.uniforms, maxU, c.ecom ? 'var(--teal-l)' : 'var(--pink)')}</td></tr>`);
  const maxC = Math.max(...r.top_colors.map((c) => c[1]), 1), maxT = Math.max(...r.product_types.map((c) => c[1]), 1);
  h += `</table><div class="two"><div><h3>สีที่ขายดี</h3><table>`;
  r.top_colors.forEach(([c, u]) => h += `<tr><td><span class="dot" style="background:${COLOR_HEX[c] || '#888'}"></span>${esc(c)}</td><td class="n">${fmt(u)}</td><td>${bar(u, maxC, COLOR_HEX[c] || '#888')}</td></tr>`);
  h += `</table></div><div><h3>ประเภทสินค้า</h3><table>`;
  r.product_types.slice(0, 10).forEach(([t, u]) => h += `<tr><td>${esc(t)}</td><td class="n">${fmt(u)}</td><td>${bar(u, maxT, 'var(--teal-l)')}</td></tr>`);
  const y = r.embroidery.yes, no = r.embroidery.no;
  h += `</table></div></div><h3>การปักชื่อ</h3><div class="split">
    <div style="width:${y / rev * 100}%;background:var(--teal)">ปักชื่อ ${baht(y)} (${pct(y, rev)})</div>
    <div style="width:${no / rev * 100}%;background:#9ca3af">ไม่ปักชื่อ ${baht(no)} (${pct(no, rev)})</div></div>`;
  if (r.unknown_codes.length) h += `<p class="warn">รหัสที่ไม่มีในฐานข้อมูล ${r.unknown_codes.length} รหัส (ไม่นับในสี/ประเภทสินค้า): ${esc(r.unknown_codes.slice(0, 8).join(', '))}</p>`;
  return h + `<p class="foot">สร้างโดย Reka Analytics · ไฟล์: ${esc(last.file)} · อัปโหลดโดย ${esc($('#uploader').value)} · หน่วยเงิน: บาท</p></div>`;
}

function bindReport() {
  const x = $('#xlsx');
  if (x) x.onclick = async () => {
    const blob = await api('/api/stock', {rows: last.rows, segment: $('#segment').value, confirmed: confirmed(), format: 'xlsx'}, true);
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob);
    a.download = `Reka_Stock_${last.rep.generated.replace(/\s/g, '_')}.xlsx`; a.click();
  };
  const o = $('#onlyLow');
  if (o) o.onclick = () => {
    const on = o.classList.toggle('on');
    o.textContent = on ? 'แสดงทั้งหมด' : 'แสดงเฉพาะที่หมด / ใกล้หมด';
    document.querySelectorAll('tr[data-st="ปกติ"]').forEach((t) => t.hidden = on);
    if (on) document.querySelectorAll('details').forEach((d) => d.open = true);
  };
  const p = $('#pdf');
  if (p) p.onclick = () => window.print();
}
