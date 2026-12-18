export const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[char]));

export const number = (value, digits = 0, minimumDigits = 0) => value === null || value === undefined || value === ''
  ? '—' : new Intl.NumberFormat('vi-VN', {maximumFractionDigits: digits, minimumFractionDigits: minimumDigits}).format(value);

export function dateLabel(date) {
  if (!date) return '—';
  const [year, month, day] = String(date).slice(0, 10).split('-');
  return day ? day + '/' + month + '/' + year : month ? month + '/' + year : year;
}
export const timeLabel = (value, withSeconds = false) => {
  const stamp = value ? new Date(value) : null;
  return stamp && Number.isFinite(stamp.getTime())
    ? stamp.toLocaleString('vi-VN', {timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit',
      ...(withSeconds ? {second: '2-digit'} : {}), day: '2-digit', month: '2-digit', year: 'numeric'}) : '—';
};

export async function get(path, signal) {
  const response = await fetch('/api/' + path, {signal, cache: 'no-store'});
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(typeof data.detail === 'string' ? data.detail : 'Không tải được dữ liệu.');
  }
  return response.json();
}

const strokes = {
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
  map: '<path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15m6-12v15"/>',
  trend: '<path d="M3 3v18h18M7 15l4-4 4 2 5-6m-4 0h4v4"/>',
  fire: '<path d="M12 22a7 7 0 0 0 7-7c0-3-1.5-5.5-4-8 0 2-1 3-2 3 .5-3-1-6-3-8 0 4-5 7-5 13a7 7 0 0 0 7 7Z"/><path d="M9 18c0-2 2-3 3-5 2 2 3 3 3 5a3 3 0 1 1-6 0Z"/>',
  nodes: '<circle cx="12" cy="4" r="2"/><circle cx="4" cy="18" r="2"/><circle cx="20" cy="18" r="2"/><circle cx="12" cy="12" r="2"/><path d="M12 6v4m-2 3-5 4m9-4 5 4"/>',
  stream: '<path d="M4 17a2 2 0 1 0 0 4 2 2 0 0 0 0-4Z M3 10a11 11 0 0 1 11 11M3 3a18 18 0 0 1 18 18"/>',
  stack: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7"/>',
  book: '<path d="M5 4h12a2 2 0 0 1 2 2v14H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Zm-1 13a2 2 0 0 1 2-2h13M8 8h7m-7 3h5"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/>',
  moon: '<path d="M20 15.7A8.5 8.5 0 0 1 8.3 4 8.5 8.5 0 1 0 20 15.7Z"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18"/>',
  orbit: '<circle cx="12" cy="12" r="3"/><ellipse cx="12" cy="12" rx="10" ry="5" transform="rotate(-35 12 12)"/>',
  list: '<path d="M9 6h12M9 12h12M9 18h12M3 6h2m-2 6h2m-2 6h2"/>',
  arrow: '<path d="M4 12h15m-5-5 5 5-5 5"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  plus: '<path d="M5 12h14m-7-7v14"/>',
  minus: '<path d="M5 12h14"/>',
  reset: '<path d="M4 8a8 8 0 1 1 0 8M4 4v4h4"/>',
  chat: '<path d="M5 18.5 3 21V6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H6Z"/><path d="M8 9h8m-8 4h5"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  trash: '<path d="M4 7h16m-10 4v6m4-6v6M6 7l1 13h10l1-13M9 7V4h6v3"/>',
  send: '<path d="M4 12 20 4l-6 16-3-7Z"/><path d="m11 13 9-9"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>'
};
export const icon = (name, size = 18) => '<svg width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + (strokes[name] || strokes.list) + '</svg>';

export const heading = (title, note = '', extra = '') =>
  '<div class="page-head"><div><h1>' + escapeHtml(title) + '</h1>' +
  (note ? '<p>' + escapeHtml(note) + '</p>' : '') + '</div>' + (extra ? '<aside>' + extra + '</aside>' : '') + '</div>';

const askItem = '<button type="button" class="ask-item" title="Hỏi trợ lý về mục này" aria-label="Hỏi trợ lý về mục này">?</button>';

export const cardHead = (title, note = '', extra = '') =>
  '<div class="card-head"><div><h2>' + escapeHtml(title) + askItem + '</h2>' +
  (note ? '<p>' + escapeHtml(note) + '</p>' : '') + '</div>' + extra + '</div>';

export const empty = (title, note = '', state = '') =>
  '<div class="empty ' + state + '" role="status"><b>' + escapeHtml(title) + '</b>' +
  (note ? '<span>' + escapeHtml(note) + '</span>' : '') + '</div>';

export const kpi = (label, value, foot, symbol, href = '') => {
  const element = href ? 'a href="' + escapeHtml(href) + '"' : 'div';
  return '<' + element + ' class="kpi"><span class="kpi-name">' + icon(symbol, 15) +
    escapeHtml(label) + askItem + '</span><strong class="kpi-value">' + escapeHtml(value) +
    '</strong><small class="kpi-foot">' + escapeHtml(foot) + '</small></' + (href ? 'a' : 'div') + '>';
};

export function segment(label, options, current) {
  return '<div class="segment" role="group" aria-label="' + escapeHtml(label) + '">' +
    options.map(([key, title]) => '<button type="button" data-value="' + escapeHtml(key) +
      '" aria-pressed="' + String(key === current) + '">' + escapeHtml(title) + '</button>').join('') + '</div>';
}

export function wireSegment(node, update) {
  node.addEventListener('click', event => {
    const button = event.target.closest('button[data-value]');
    if (!button || button.getAttribute('aria-pressed') === 'true') return;
    for (const item of node.querySelectorAll('button')) item.setAttribute('aria-pressed', String(item === button));
    update(button.dataset.value);
  });
}

export function table(headers, body) {
  if (!body.length) return empty('Chưa có dòng dữ liệu');
  return '<div class="table-scroll" tabindex="0" role="region" aria-label="Bảng dữ liệu"><table><thead><tr>' +
    headers.map(text => '<th scope="col">' + escapeHtml(text) + '</th>').join('') +
    '</tr></thead><tbody>' + body.map(row => '<tr>' + row.map(value => '<td>' + value + '</td>').join('') + '</tr>').join('') +
    '</tbody></table></div>';
}

export const pretty = key => ({
  ngay: 'Ngày', do_tre: 'Độ trễ', lag: 'Độ trễ', vung: 'Vùng', co_tb: 'Cột CO TB', phuong_an: 'Phương án',
  rmse: 'RMSE', mae: 'MAE', r2: 'R²', p95: 'P95', n: 'Cỡ mẫu', cum: 'Cụm', o_lat: 'Ô vĩ độ', o_lon: 'Ô kinh độ',
  mo_hinh: 'Mô hình', thoi_gian: 'Thời gian', so_diem_chay: 'Điểm cháy', pearson: 'Pearson r', spearman: 'Spearman ρ',
  thang: 'Tháng', co: 'Cột CO', co_p95: 'Cột CO P95', frp: 'FRP', silhouette: 'Silhouette',
  tre_ngay: 'Độ trễ (ngày)', r: 'Pearson r', nguong: 'Ngưỡng P95', vuot_pct: 'Mức vượt (%)',
  nguon_nguong: 'Nguồn ngưỡng', so_o_ngay_vuot: 'Ô–ngày vượt ngưỡng',
}[key] || key.replaceAll('_', ' ').replace(/^./, char => char.toLocaleUpperCase('vi')));

export function sourceTable(rows, limit = 50) {
  if (!rows.length) return empty('Chưa có bảng kết quả');
  const subset = rows.slice(0, limit);
  const keys = [...new Set(subset.flatMap(row => Object.keys(row)))];
  return table(keys.map(pretty), subset.map(row => keys.map(key => {
    const value = row[key];
    return escapeHtml(typeof value === 'number' ? number(value, 6) : value === null || value === undefined ? '—'
      : typeof value === 'object' ? JSON.stringify(value) : value);
  })));
}

export function figures(images) {
  return '<div class="figure-grid">' + images.map(img => '<figure><a href="' + escapeHtml(img.url) +
    '" target="_blank" rel="noopener"><img loading="lazy" src="' + escapeHtml(img.url) + '" alt="' +
    escapeHtml(img.title) + '"></a><figcaption>' + escapeHtml(img.title) + '</figcaption></figure>').join('') + '</div>';
}
