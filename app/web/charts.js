import {dateLabel, empty, escapeHtml as e, number} from './ui.js';

const colors = ['var(--accent-strong)', 'var(--blue)', 'var(--gold)', 'var(--red)'];
const BOX = {w: 720, h: 255, left: 62, top: 13, right: 16, bottom: 39};

const seriesLegend = series => '<div class="series-legend">' + series.map((line, i) => '<span><i style="--series:' +
  colors[i % colors.length] + '"></i>' + e(line.name) + '</span>').join('') + '</div>';

function scale(values, minAtZero) {
  let min = Math.min(...values);
  let max = Math.max(...values);
  if (minAtZero) min = Math.min(0, min);
  if (min === max) { const d = Math.abs(min) * .05 || 1; min -= d; max += d; }
  return [min, max + (max - min) * .035];
}

function yGrid(box, low, high, digits) {
  const {w, h, left, top, right, bottom} = box;
  return Array.from({length: 5}, (_, i) => {
    const y = top + (h - top - bottom) * i / 4;
    return '<path class="chart-grid" d="M' + left + ' ' + y + 'H' + (w - right) + '"/>' +
      '<text class="chart-label" x="' + (left - 7) + '" y="' + (y + 4) + '" text-anchor="end">' +
      number(high - (high - low) * i / 4, digits) + '</text>';
  }).join('');
}

function chartFrame(box, title, contents) {
  return '<div class="chart-wrap"><svg class="chart-svg" role="img" aria-label="' + e(title) +
    '" viewBox="0 0 ' + box.w + ' ' + box.h + '">' + contents +
    '</svg><div class="chart-tip" role="tooltip" hidden></div></div>';
}

export function lineChart(node, dates, series, options = {}) {
  const defined = series.flatMap(line => line.values.filter(Number.isFinite));
  if (!dates.length || !defined.length) {
    node.innerHTML = empty('Chưa có số liệu cho phần này');
    return;
  }
  const box = options.compact ? {...BOX, h: 205} : BOX;
  const {w, h, left, top, right, bottom} = box;
  const [low, high] = scale(defined, options.zero);
  const pixels = w - left - right;
  const label = options.dateFormat || dateLabel;
  const x = i => left + (dates.length === 1 ? pixels / 2 : i / (dates.length - 1) * pixels);
  const y = value => top + (high - value) / (high - low) * (h - top - bottom);
  const labelCount = Math.min(dates.length, options.compact ? 4 : 6);
  const indexes = labelCount === 1 ? [0] : Array.from({length: labelCount}, (_, i) => Math.round(i * (dates.length - 1) / (labelCount - 1)));
  const abbreviate = (d, i) => options.shortDates && i > 0 && i < dates.length - 1 ? label(d).slice(0, 5) : label(d);
  const xLabels = indexes.map(i => '<text class="chart-label" x="' + x(i) + '" y="' + (h - 13) + '" text-anchor="' +
    (i === 0 && indexes.length > 1 ? 'start' : i === dates.length - 1 && indexes.length > 1 ? 'end' : 'middle') + '">' +
    e(abbreviate(dates[i], i)) + '</text>').join('');
  const paths = series.map((line, index) => {
    const color = colors[index % colors.length];
    let connected = false;
    const path = line.values.map((value, i) => {
      if (!Number.isFinite(value)) { connected = false; return ''; }
      const command = connected && !options.breakBefore?.(i) ? 'L' : 'M';
      connected = true;
      return command + x(i).toFixed(2) + ' ' + y(value).toFixed(2);
    }).join(' ');
    const dots = (line.values.length < 65 || options.dots) ? line.values.map((value, i) => Number.isFinite(value)
      ? '<circle cx="' + x(i) + '" cy="' + y(value) + '" r="2.5" fill="' + color + '"/>' : '').join('') : '';
    return '<path d="' + path + '" fill="none" stroke="' + color + '" stroke-width="2" vector-effect="non-scaling-stroke"/>' + dots;
  }).join('');
  const cursor = '<path class="crosshair" stroke="var(--muted)" stroke-dasharray="4 4" visibility="hidden"/>';
  node.innerHTML = (series.length > 1 ? seriesLegend(series) : '') + chartFrame(box, options.title || 'Biểu đồ chuỗi thời gian',
    yGrid(box, low, high, options.digits ?? 3) + xLabels + paths + cursor);
  const svg = node.querySelector('svg');
  const tip = node.querySelector('.chart-tip');
  const cross = node.querySelector('.crosshair');
  svg.addEventListener('pointermove', event => {
    const rect = svg.getBoundingClientRect();
    const widthRatio = rect.width / w;
    const pos = (event.clientX - rect.left) / widthRatio;
    const index = Math.round(Math.max(0, Math.min(1, (pos - left) / pixels)) * (dates.length - 1));
    cross.setAttribute('visibility', 'visible');
    cross.setAttribute('d', 'M' + x(index) + ' ' + top + 'V' + (h - bottom));
    tip.hidden = false;
    tip.innerHTML = '<b>' + e(label(dates[index])) + '</b>' + series.map(line =>
      '<br>' + e(line.name) + ' · ' + e(number(line.values[index], options.digits ?? 4))).join('');
    tip.style.left = Math.max(0, Math.min(rect.width - tip.offsetWidth, x(index) * widthRatio + 8)) + 'px';
    tip.style.top = '8px';
  });
  svg.addEventListener('pointerleave', () => { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); });
}

export function scatter(node, points) {
  if (!points.length) { node.innerHTML = empty('Chưa có quan sát ghép cặp'); return; }
  const box = BOX;
  const {w, h, left, top, right, bottom} = box;
  const [low, high] = scale(points.map(point => point[1]), false);
  const maxX = Math.max(1, ...points.map(point => point[0]));
  const x = value => left + (w - left - right) * value / maxX;
  const y = value => top + (high - value) / (high - low) * (h - top - bottom);
  const marks = points.map(([count, co, day]) => '<circle cx="' + x(count).toFixed(2) + '" cy="' +
    y(co).toFixed(2) + '" r="2.8" fill="var(--accent-strong)" fill-opacity=".55"><title>' +
    e(dateLabel(day)) + ' · ' + number(count) + ' điểm · ' + number(co, 5) + ' mol/m²</title></circle>').join('');
  const labels = Array.from({length: 5}, (_, index) => {
    const value = maxX * index / 4;
    return '<text class="chart-label" x="' + x(value) + '" y="' + (h - 19) + '" text-anchor="middle">' +
      number(value, maxX < 4 ? 1 : 0) + '</text>';
  }).join('');
  node.innerHTML = chartFrame(box, 'Cột CO theo số điểm cháy',
    yGrid(box, low, high, 3) + marks + labels +
    '<text class="chart-label" x="' + (w + left) / 2 + '" y="' + (h - 2) + '" text-anchor="middle">Điểm cháy FIRMS</text>');
}

export function bars(items, digits = 2) {
  if (!items.length) return empty('Chưa có số đo');
  const max = Math.max(1e-9, ...items.map(item => Math.abs(item.value)));
  return '<div class="bars">' + items.map(item => '<div class="bar-row" title="' + e(item.note || '') + '"><span>' +
    e(item.name) + '</span><div class="bar-track"><div class="bar-fill" style="width:' + Math.abs(item.value) / max * 100 +
    '%;--series:' + (item.color || 'var(--accent-strong)') + '"></div></div><strong>' +
    number(item.value, digits) + (item.unit ? ' ' + e(item.unit) : '') + '</strong></div>').join('') + '</div>';
}

export function skillChart(node, rows, threshold) {
  // ACC theo tầm: đường mô hình, đường giữ CO gần nhất, vạch ngưỡng; cột nền tô các tầm đạt tiêu chí
  const box = {w: 360, h: 190, left: 38, top: 12, right: 12, bottom: 34};
  const {w, h, left, top, right, bottom} = box;
  const n = rows.length;
  const step = (w - left - right) / n;
  const x = i => left + step * (i + .5);
  const y = value => top + (h - top - bottom) * (1 - Math.max(0, Math.min(1, value)));
  const grid = [0, .2, .4, .6, .8, 1].map(value => '<path class="chart-grid" d="M' + left + ' ' + y(value) + 'H' + (w - right) + '"/>' +
    '<text class="chart-label" x="' + (left - 6) + '" y="' + (y(value) + 4) + '" text-anchor="end">' + number(value, 1) + '</text>').join('');
  const shade = rows.map((row, i) => row.passed ? '<rect x="' + (left + step * i + 1) + '" y="' + top + '" width="' + (step - 2) +
    '" height="' + (h - top - bottom) + '" fill="var(--accent-wash)"/>' : '').join('');
  const line = (key, color, dash) => '<path d="' + rows.map((row, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(row[key])).join('') +
    '" fill="none" stroke="' + color + '" stroke-width="2.4"' + (dash ? ' stroke-dasharray="5 4"' : '') + '/>' +
    rows.map((row, i) => '<circle cx="' + x(i) + '" cy="' + y(row[key]) + '" r="3.2" fill="' + color + '"><title>+' + row.h + ' ngày: ACC ' +
      number(row[key], 2) + '</title></circle>').join('');
  const labels = rows.map((row, i) => '<text class="chart-label" x="' + x(i) + '" y="' + (h - bottom + 16) + '" text-anchor="middle">' +
    (row.h === 1 ? 'Mai' : '+' + row.h) + '</text>').join('') +
    '<text class="chart-label" x="' + (w + left) / 2 + '" y="' + (h - 3) + '" text-anchor="middle">Tầm dự báo (ngày)</text>';
  const limit = '<path d="M' + left + ' ' + y(threshold) + 'H' + (w - right) + '" stroke="var(--red)" stroke-width="1.6" stroke-dasharray="6 4"/>' +
    '<text class="chart-label" x="' + (w - right - 4) + '" y="' + (y(threshold) - 5) + '" text-anchor="end" fill="var(--red)">ngưỡng ' + number(threshold, 1) + '</text>';
  node.innerHTML = seriesLegend([{name: 'Mô hình'}, {name: 'Giữ CO gần nhất'}]) +
    chartFrame(box, 'ACC theo tầm dự báo', shade + grid + limit + line('acc_persistence', 'var(--blue)', true) + line('acc', 'var(--accent-strong)') + labels);
}
