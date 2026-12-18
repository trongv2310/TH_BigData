import {icon, number} from './ui.js';

const MIN_LAT = 8.2;
const MIN_LON = 102.1;
const MAX_LAT = 23.4;
const MAX_LON = 109.5;
const STEP = .1;
const SCALE_COLORS = [[37,59,119], [44,119,161], [76,182,168], [242,211,122], [237,120,85]];
const FILL = new Map();
let boundaryPromise;

export function getBoundary() {
  if (!boundaryPromise) boundaryPromise = fetch('/api/map/boundary').then(response => response.ok ? response.json() : null).catch(() => null);
  return boundaryPromise;
}

function color(co) {
  const index = Math.min(99, Math.max(0, Math.round((co - .02) / .04 * 99)));
  if (!FILL.has(index)) {
    const position = index / 99 * (SCALE_COLORS.length - 1);
    const from = Math.min(SCALE_COLORS.length - 2, Math.floor(position));
    const next = position - from;
    const rgb = SCALE_COLORS[from].map((value, channel) => Math.round(value + next * (SCALE_COLORS[from + 1][channel] - value)));
    FILL.set(index, 'rgb(' + rgb.join(',') + ')');
  }
  return FILL.get(index);
}

export function mapMarkup(kind = '') {
  return '<div class="map-frame ' + kind + '"><canvas aria-label="Bản đồ cột CO Việt Nam, Hoàng Sa và Trường Sa"></canvas>' +
    '<span class="map-hint">GADM 4.1 · WGS84</span><div class="map-tooltip" role="tooltip" hidden></div>' +
    (kind === 'preview' || kind === 'compact' ? '' : '<div class="map-controls">' +
      '<button type="button" class="icon-button" data-map="zoom-in" title="Phóng to" aria-label="Phóng to">' + icon('plus', 16) + '</button>' +
      '<button type="button" class="icon-button" data-map="zoom-out" title="Thu nhỏ" aria-label="Thu nhỏ">' + icon('minus', 16) + '</button>' +
      '<button type="button" class="icon-button" data-map="reset" title="Đặt lại bản đồ" aria-label="Đặt lại bản đồ">' + icon('reset', 16) + '</button></div>') +
    '</div>';
}

export function legend() {
  return '<div class="legend-ramp" aria-label="Cột CO từ 0,020 đến 0,060 mol trên mét vuông"><div class="ramp"></div>' +
    '<div class="ramp-labels"><span>≤0,020</span><span>mol/m²</span><span>≥0,060</span></div></div>';
}

export function attachMap(container, boundary, onCell, paintedColors = null) {
  const canvas = container.querySelector('canvas');
  const ctx = canvas.getContext('2d');
  const tip = container.querySelector('.map-tooltip');
  let frame = {cells: [], fires: []};
  let lookup = new Map();
  let hovered = null;
  let chosen = null;
  let view = {zoom: 1, x: 0, y: 0};
  let transform;
  let drag;
  let suppressClick = false;
  const theme = () => getComputedStyle(document.documentElement);
  const getColor = (style, name) => style.getPropertyValue(name).trim();

  function render() {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    const dpr = Math.min(devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const style = theme();
    const refWidth = width < 480 ? 16 : 17.7;
    const longitude = width < 480 ? 108.6 : 108.55;
    const unit = Math.min((width - 22) / refWidth, (height - 42) / 17) * view.zoom;
    const x = lon => width / 2 + (lon - longitude) * unit + view.x;
    const y = lat => height / 2 - (lat - 15.1) * unit + view.y;
    transform = {x, y, unit};
    ctx.fillStyle = getColor(style, '--ocean');
    ctx.fillRect(0, 0, width, height);
    ctx.strokeStyle = getColor(style, '--graticule');
    ctx.fillStyle = getColor(style, '--hint');
    ctx.lineWidth = .65;
    ctx.font = '10px system-ui';
    ctx.setLineDash([3, 5]);
    const axisGutter = 7;
    let priorLabelEnd = 0;
    for (let lon = 96; lon <= 126; lon += 2) {
      const position = x(lon);
      if (position < 0 || position > width) continue;
      ctx.beginPath(); ctx.moveTo(position, 0); ctx.lineTo(position, height); ctx.stroke();
      const longitudeLabel = lon + '°Đ';
      const labelWidth = ctx.measureText(longitudeLabel).width;
      const left = Math.max(axisGutter, Math.min(position - labelWidth / 2, width - labelWidth - axisGutter));
      if (left >= priorLabelEnd + axisGutter) {
        ctx.fillText(longitudeLabel, left, height - 32);
        priorLabelEnd = left + labelWidth;
      }
    }
    for (let lat = 2; lat <= 30; lat += 2) {
      const position = y(lat);
      if (position < 0 || position > height) continue;
      ctx.beginPath(); ctx.moveTo(0, position); ctx.lineTo(width, position); ctx.stroke();
      if (position >= 15 && position <= height - 44) ctx.fillText(lat + '°B', axisGutter, position - 4);
    }
    ctx.setLineDash([]);
    const path = new Path2D();
    for (const feature of boundary?.features || []) {
      const geometry = feature.geometry;
      if (!geometry) continue;
      const polygons = geometry.type === 'MultiPolygon' ? geometry.coordinates : geometry.type === 'Polygon' ? [geometry.coordinates] : [];
      for (const polygon of polygons) {
        for (const ring of polygon) {
          if (!ring.length) continue;
          path.moveTo(x(ring[0][0]), y(ring[0][1]));
          for (const [lon, lat] of ring.slice(1)) path.lineTo(x(lon), y(lat));
          path.closePath();
        }
      }
    }
    ctx.fillStyle = getColor(style, '--land');
    ctx.fill(path, 'evenodd');
    const cellSize = unit * STEP;
    for (const [iy, ix, value] of frame.cells) {
      ctx.fillStyle = paintedColors ? (paintedColors[value] || '#73859c') : color(value);
      ctx.fillRect(x(MIN_LON + ix * STEP), y(MIN_LAT + (iy + 1) * STEP), cellSize + .24, cellSize + .24);
    }
    if (frame.marks?.length) {
      // ô vượt ngưỡng P95 ô–tháng (dữ liệu thật): viền đỏ quanh ô
      ctx.strokeStyle = '#e0313b';
      ctx.lineWidth = Math.max(1.1, Math.min(2.2, cellSize * .28));
      for (const [iy, ix] of frame.marks) ctx.strokeRect(x(MIN_LON + ix * STEP), y(MIN_LAT + (iy + 1) * STEP), cellSize, cellSize);
    }
    ctx.strokeStyle = getColor(style, '--border-map');
    ctx.lineWidth = .9;
    ctx.stroke(path);
    ctx.globalAlpha = .6;
    ctx.setLineDash([4, 4]);
    ctx.strokeRect(x(MIN_LON), y(MAX_LAT), unit * (MAX_LON - MIN_LON), unit * (MAX_LAT - MIN_LAT));
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
    for (const [lat, lon, count] of frame.fires) {
      ctx.beginPath();
      ctx.arc(x(lon), y(lat), Math.min(5.7, 1.7 + Math.log(count + 1)), 0, 2 * Math.PI);
      ctx.fillStyle = '#ffd381';
      ctx.fill();
      ctx.strokeStyle = '#8e3d20';
      ctx.lineWidth = .7;
      ctx.stroke();
    }
    if ((chosen || hovered) && onCell) {
      const [iy, ix] = chosen || hovered;
      ctx.strokeStyle = '#fff4a0';
      ctx.lineWidth = 2;
      ctx.strokeRect(x(MIN_LON + ix * STEP), y(MIN_LAT + (iy + 1) * STEP), cellSize, cellSize);
    }
    function label(lon, lat, name, isIsland = false) {
      const px = x(lon);
      const py = y(lat);
      if (px < 0 || px > width || py < 0 || py > height) return;
      ctx.fillStyle = getColor(style, isIsland ? '--accent' : '--ink');
      ctx.beginPath(); ctx.arc(px, py, isIsland ? 2.8 : 2, 0, Math.PI * 2); ctx.fill();
      ctx.font = (isIsland ? '650 ' : '600 ') + (width < 420 ? '10px' : '11.5px') + ' system-ui';
      ctx.strokeStyle = getColor(style, '--ocean');
      ctx.lineWidth = 3.5;
      ctx.lineJoin = 'round';
      const lx = Math.min(px + 6, width - ctx.measureText(name).width - 5);
      ctx.strokeText(name, lx, py - 4); ctx.fillText(name, lx, py - 4);
      if (isIsland) {
        ctx.font = '10px system-ui';
        ctx.strokeText('(Việt Nam)', lx, py + 9); ctx.fillText('(Việt Nam)', lx, py + 9);
      }
    }
    label(105.84, 21.03, 'Hà Nội');
    label(106.70, 10.78, 'TP.HCM');
    label(112.0, 16.5, 'QĐ. Hoàng Sa', true);
    label(114.0, 10.0, 'QĐ. Trường Sa', true);
  }

  function point(event) {
    if (!transform) return null;
    const rect = canvas.getBoundingClientRect();
    const {x, y, unit} = transform;
    const ix = Math.floor((event.clientX - rect.left - x(MIN_LON)) / (unit * STEP));
    const iy = Math.floor((y(MIN_LAT) - (event.clientY - rect.top)) / (unit * STEP));
    return ix >= 0 && ix < 74 && iy >= 0 && iy < 152 ? [iy, ix] : null;
  }

  function clickCell(cell) {
    if (cell) {
      chosen = cell;
      render();
      onCell?.(...cell, lookup.get(cell.join('/')));
    }
  }

  if (onCell) canvas.tabIndex = 0;
  canvas.addEventListener('pointerdown', event => {
    if (view.zoom > 1 && event.pointerType === 'mouse') {
      drag = {x: event.clientX, y: event.clientY, startX: view.x, startY: view.y};
      canvas.setPointerCapture(event.pointerId);
    }
  });
  canvas.addEventListener('pointermove', event => {
    if (drag) {
      if (Math.hypot(event.clientX - drag.x, event.clientY - drag.y) > 3) {
        suppressClick = true;
        view.x = drag.startX + event.clientX - drag.x;
        view.y = drag.startY + event.clientY - drag.y;
        render();
      }
      tip.hidden = true;
      return;
    }
    const next = point(event);
    if (onCell && String(next) !== String(hovered)) {
      hovered = next;
      render();
    }
    const row = next && lookup.get(next.join('/'));
    tip.hidden = !row;
    if (!row) return;
    const rect = canvas.getBoundingClientRect();
    tip.innerHTML = paintedColors ? '<strong>Cụm ' + number(row[2]) + '</strong>' :
      '<strong>' + number(row[2], 5) + ' mol/m²</strong><small>' + (row[3] == null ? 'dự báo' : number(row[3]) + ' điểm ảnh') +
      (row[4] ? ' · P95 ' + number(row[4], 5) + (row[2] > row[4] ? ' · vượt ' + number(100 * (row[2] / row[4] - 1), 1) + '%' : '') : '') +
      '</small>';
    tip.style.left = Math.max(4, Math.min(rect.width - tip.offsetWidth - 4, event.clientX - rect.left + 11)) + 'px';
    tip.style.top = Math.max(4, Math.min(rect.height - tip.offsetHeight - 4, event.clientY - rect.top + 11)) + 'px';
  });
  for (const name of ['pointerup', 'pointercancel']) canvas.addEventListener(name, () => { drag = null; });
  canvas.addEventListener('pointerleave', () => {
    tip.hidden = true;
    if (hovered) { hovered = null; render(); }
  });
  if (onCell) {
    canvas.addEventListener('click', event => {
      if (!suppressClick) clickCell(point(event));
      suppressClick = false;
    });
    canvas.addEventListener('keydown', event => {
      const steps = {ArrowUp: [1, 0], ArrowDown: [-1, 0], ArrowRight: [0, 1], ArrowLeft: [0, -1]};
      if (steps[event.key]) {
        event.preventDefault();
        const [lat, lon] = chosen || hovered || [68, 46];
        const [dy, dx] = steps[event.key];
        chosen = [Math.max(0, Math.min(151, lat + dy)), Math.max(0, Math.min(73, lon + dx))];
        render();
      }
      if (['Enter', ' '].includes(event.key)) { event.preventDefault(); clickCell(chosen || [68, 46]); }
    });
  }
  for (const button of container.querySelectorAll('[data-map]')) button.addEventListener('click', () => {
    if (button.dataset.map === 'reset') view = {zoom: 1, x: 0, y: 0};
    else {
      view.zoom = Math.max(1, Math.min(4, view.zoom * (button.dataset.map === 'zoom-in' ? 1.45 : 1 / 1.45)));
      if (view.zoom === 1) view = {zoom: 1, x: 0, y: 0};
    }
    render();
  });
  const resize = new ResizeObserver(render);
  resize.observe(canvas);
  render();
  return {
    set(data) {
      frame = data;
      lookup = new Map(frame.cells.map(row => [row[0] + '/' + row[1], row]));
      canvas.dataset.ready = 'true';
      render();
    },
    render,
    destroy() { resize.disconnect(); },
  };
}
