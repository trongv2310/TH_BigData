import {bars, lineChart, scatter} from './charts.js';
import {attachMap, getBoundary, legend, mapMarkup} from './map.js';
import {
  cardHead, dateLabel, empty, escapeHtml as e, figures, get, heading, icon,
  kpi, number, segment, sourceTable, table, timeLabel, wireSegment,
} from './ui.js';

const statusLabels = {done: 'Xong', active: 'Đang làm', pending: 'Chưa ghi nhận'};
const periods = [['day', 'Ngày'], ['month', 'Tháng']];
const trendRegions = ['TP.HCM', 'Cả nước'];
const metricValue = (rows, experiment, metric, option = '', label = '') => rows.find(row =>
  row.thi_nghiem === experiment && row.chi_so === metric && row.phuong_an === option && row.nhan === label)?.gia_tri;
const ratio = (a, b) => Number.isFinite(a) && Number.isFinite(b) && b > 0 ? a / b : null;

function connectMap(host, boundary, signal, onCell, colors) {
  const map = attachMap(host, boundary, onCell, colors);
  window.addEventListener('co-theme', map.render, {signal});
  signal.addEventListener('abort', map.destroy, {once: true});
  return map;
}

export async function overview(main, query, signal) {
  const [data, live] = await Promise.all([get('overview', signal), get('stream/nrt', signal).catch(() => null)]);
  if (signal.aborted) return;
  const recent = live?.latest;
  const values = data.kpi;
  const val = name => values[name]?.gia_tri;
  const storage = val('raw') == null || val('parquet') == null ? '—' : number(val('raw'), 1) + ' → ' + number(val('parquet'), 1);
  const range = data.span.length ? data.span.map(d => d.slice(0, 4)).filter((y, i, a) => a.indexOf(y) === i).join('–') : '—';
  const coverage = values.coverage ? number(val('coverage'), 1) + '%' : '—';
  const stages = data.stages.map(stage => '<a class="stage-item" href="#nhat-ky?stage=' + stage.id +
    '"><span class="stage-id">' + stage.id + '</span><strong>' + e(stage.title) + '</strong><span class="badge ' +
    stage.state + '">' + statusLabels[stage.state] + '</span></a>').join('');
  const completed = data.stages.filter(stage => stage.state === 'done').length;
  const seasonRatio = ratio(val('dry_co'), val('wet_co'));
  const outcomes = [
    ['CO mùa khô / mùa mưa', seasonRatio, 2, '×', '#phan-tich'],
    ['Cụm K-Means', val('clusters'), 0, '', '#phan-tich'],
    ['Ô–ngày vượt P95', val('exceedances'), 0, '', '#phan-tich'],
    ['Độ trễ TB phát lại', val('replay_delay'), 1, ' giây', '#streaming', 'Thí nghiệm · trigger 5 s'],
  ].filter(([, value]) => Number.isFinite(value));
  main.innerHTML = heading('Tổng quan', 'Quan trắc cột CO trên Việt Nam bằng dữ liệu vệ tinh',
    data.updated ? '<span class="time-chip" title="Mốc cập nhật số đo dự án">' + icon('calendar', 15) + ' Số đo ' + e(timeLabel(data.updated)) + '</span>' : '') +
    '<section class="kpi-grid" aria-label="Chỉ số tổng quan">' +
    kpi('Quỹ đạo', number(val('orbits')), 'Sentinel-5P OFFL', 'orbit', '#he-thong?stage=02&experiment=tong_ket_s5p&metric=so_file') +
    kpi('Dòng CO', number(val('rows')), 'Trước lọc QA', 'list', '#he-thong?stage=04&experiment=tao_o_ngay&metric=so_dong_vao') +
    kpi('Thô → Parquet', storage, 'MB · Sentinel-5P', 'stack', '#he-thong?stage=03&experiment=tong_ket_luu_tru&metric=dung_luong') +
    kpi('Ô–ngày', number(val('cells')), 'Sau lọc QA > 0,5', 'grid', '#he-thong?stage=04&experiment=tao_o_ngay&metric=so_dong_o_ngay') +
    kpi('Điểm cháy', number(val('fires')), 'NASA FIRMS · trong khung', 'fire', '#diem-chay') +
    kpi('Phạm vi dữ liệu', range, data.span.length ? data.span.map(dateLabel).join(' – ') : '', 'calendar', '#xu-huong') +
    '</section><div class="layout"><section class="card flush">' +
    cardHead('Cột CO theo ô lưới', data.latest ? 'Ngày quan trắc gần nhất · ' + dateLabel(data.latest) : 'Kết quả tổng hợp Spark batch',
      '<a href="#ban-do" class="button">Mở bản đồ ' + icon('arrow', 15) + '</a>') +
    '<div id="overview-map">' + (data.latest ? mapMarkup('preview') : data.season_image
      ? '<img class="img-frame" src="' + e(data.season_image) + '" alt="Cột CO mùa khô và mùa mưa trên Việt Nam, có quần đảo Hoàng Sa và Trường Sa">' : empty('Chưa có dữ liệu bản đồ')) + '</div>' +
    '<div class="map-footer">' + (data.latest ? legend() : '<span class="small muted">Bản đồ theo mùa · GĐ04</span>') +
    '<span class="small muted" title="Tỷ lệ trung bình ô đất liền Việt Nam có cột CO dùng được mỗi ngày">Độ phủ TB trên đất liền <b>' + coverage + '</b></span></div></section>' +
    '<div class="stack"><section class="card">' + cardHead('Tiến độ đồ án', completed + '/' + data.stages.length + ' giai đoạn đã hoàn tất',
      '<a class="button" href="#nhat-ky">Nhật ký</a>') + '<div class="stage-list">' + stages + '</div></section>' +
    (outcomes.length ? '<section class="card">' + cardHead('Kết quả nổi bật') + '<div class="stage-list">' +
      outcomes.map(([label, value, digits, unit, href, note]) => '<a class="result-item" href="' + href +
        '"><span>' + e(label) + (note ? '<br><small>' + e(note) + '</small>' : '') +
        '</span><strong>' + number(value, digits) + unit + '</strong></a>').join('') +
      '</div></section>' : '') +
    (recent ? '<section class="card" id="overview-live">' + cardHead('Dữ liệu thật mới nhất', 'Sentinel-5P NRTI · lượt bay qua Việt Nam',
      '<a class="button" href="#streaming?nguon=that">Xem</a>') +
      '<div class="stage-list"><a class="result-item" href="#streaming?nguon=that"><span>Giờ chụp · quỹ đạo ' + e(String(recent.quy_dao)) +
      '</span><strong>' + e(timeLabel(recent.captured)) + '</strong></a>' +
      '<a class="result-item" href="#streaming?nguon=that"><span>Ô đất liền vượt P95</span><strong>' + number(recent.alerts) + '</strong></a>' +
      '<a class="result-item" href="#ban-do?period=nrt"><span>Trễ NASA</span><strong>' + number(recent.nasa_minutes, 0) + ' phút</strong></a></div></section>' : '') +
    '<section class="card">' + cardHead('Nguồn quan trắc') +
    '<div class="tile-list"><span class="badge">Sentinel-5P</span><span class="badge">NASA FIRMS</span><span class="badge">Open-Meteo</span></div>' +
    '<p class="small muted">Giá trị trên bản đồ là cột CO trong khí quyển, đơn vị mol/m².</p></section></div></div>';
  if (!data.latest) return;
  const target = main.querySelector('#overview-map');
  try {
    const [boundary, slice] = await Promise.all([getBoundary(), get('map/slice?period=' + data.latest, signal)]);
    if (signal.aborted) return;
    connectMap(target, boundary, signal).set(slice);
  } catch (error) {
    if (!signal.aborted) target.innerHTML = empty('Không tải được lát cắt CO', error.message, 'error');
  }
}

export async function coMap(main, query, signal) {
  const [catalog, boundary, live] = await Promise.all([get('map/catalog', signal), getBoundary(),
    get('stream/nrt', signal).catch(() => null)]);
  if (signal.aborted) return;
  const liveDays = [...(live?.days || [])].reverse();
  const steps = liveDays.length ? [...periods, ['nrt', 'Dữ liệu thật']] : periods;
  const datesFor = value => value === 'month' ? catalog.months : value === 'nrt' ? liveDays : catalog.days;
  let mode = query.get('period') === 'nrt' && liveDays.length ? 'nrt' : query.get('period')?.length === 7 ? 'month' : 'day';
  let dates = datesFor(mode);
  let index = Math.max(0, dates.indexOf(query.get('period')));
  if (!dates.includes(query.get('period'))) index = Math.max(0, dates.length - 1);
  let mapRequest;
  let cellRequest;
  const cancel = () => { mapRequest?.abort(); cellRequest?.abort(); };
  signal.addEventListener('abort', cancel, {once: true});
  main.innerHTML = heading('Bản đồ CO', 'Lưới 0,1° · Sentinel-5P TROPOMI và NASA FIRMS') +
    '<div class="layout"><section class="card flush">' + cardHead('Việt Nam', 'Chọn ô lưới để xem chuỗi thời gian',
      '<span id="map-count" class="badge" aria-live="polite">Đang tải</span>') +
    '<div class="period-controls"><div class="controls">' + segment('Bước thời gian', steps, mode) +
    '<label class="toggle"><input id="map-fires" type="checkbox"' + (query.get('fires') === '1' ? ' checked' : '') +
    (catalog.has_fires ? '' : ' disabled') + '> Điểm cháy FIRMS</label></div>' +
    '<div class="slider"><label for="map-time">Ngày / tháng</label><input type="range" id="map-time" min="0" aria-describedby="map-period">' +
    '<output class="badge" id="map-period" for="map-time"></output></div>' +
    '<div class="slider"><label for="map-date">Đến mốc</label><input id="map-date" type="date" class="button"></div></div>' +
    '<div id="main-map">' + mapMarkup() + '</div><div class="map-footer">' + legend() +
    '<span id="fire-key" class="map-fire-key" hidden></span></div></section>' +
    '<div class="stack"><section class="card">' + cardHead('Chuỗi của ô lưới', 'Cột CO · mol/m²') +
    '<div id="cell-series" aria-live="polite">' + empty('Chọn một ô trên bản đồ', 'Dùng phím mũi tên và Enter khi tập trung vào bản đồ.') + '</div></section>' +
    '<section class="card">' + cardHead('Cách đọc bản đồ') +
    '<p class="small muted">Tháng là trung bình các ô–ngày có CO. Vùng trống trong khung là nơi thiếu quan trắc hợp lệ. Điểm cháy lấy từ bảng FIRMS độc lập.</p>' +
    '<details class="disclosure"><summary>Phạm vi quan trắc</summary><div class="note">Khung dữ liệu 102,1–109,5°Đ và 8,2–23,4°B. Hoàng Sa và Trường Sa ở ngoài khung cắt của bộ dữ liệu.</div></details></section></div></div>';
  const cell = main.querySelector('#cell-series');
  const slider = main.querySelector('#map-time');
  const time = main.querySelector('#map-period');
  const pick = main.querySelector('#map-date');
  const toggle = main.querySelector('#map-fires');
  const count = main.querySelector('#map-count');
  const fireKey = main.querySelector('#fire-key');

  const map = connectMap(main.querySelector('#main-map'), boundary, signal, async (lat, lon, row) => {
    cellRequest?.abort();
    cellRequest = new AbortController();
    const request = cellRequest.signal;
    const y = number(8.2 + (lat + .5) / 10, 2);
    const x = number(102.1 + (lon + .5) / 10, 2);
    const title = '<p><b>' + y + '°B · ' + x + '°Đ</b></p><p class="small muted">' +
      (row ? number(row[2], 5) + ' mol/m² trong kỳ đang mở' : 'Ô thiếu CO trong kỳ đang mở') + '</p>';
    cell.innerHTML = title + empty('Đang đọc chuỗi của ô');
    try {
      const data = await get('map/cell/' + lat + '/' + lon, request);
      if (request.aborted || signal.aborted) return;
      cell.innerHTML = title + '<div class="spacer">' + (!data.rows.length ? empty('Ô chưa có quan trắc trong bộ dữ liệu') : '') + '</div>' +
        '<p class="card-foot">' + number(data.rows.length) + ' ngày có CO</p>';
      if (data.rows.length) {
        const points = new Map(data.rows);
        const calendar = calendarDays(catalog.days[0], catalog.days.at(-1));
        lineChart(cell.querySelector('.spacer'), calendar, [{name: 'Cột CO', values: calendar.map(day => points.get(day))}],
          {compact: true, shortDates: true, title: 'Chuỗi cột CO của ô'});
      }
    } catch (error) { if (!request.aborted) cell.innerHTML = title + empty('Không tải được chuỗi', error.message, 'error'); }
  });

  let timer;
  async function showFrame() {
    clearTimeout(timer);
    const period = dates[index];
    slider.max = Math.max(0, dates.length - 1);
    slider.value = index;
    slider.disabled = !dates.length;
    slider.setAttribute('aria-valuetext', dateLabel(period));
    pick.value = period || '';
    time.textContent = dateLabel(period);
    if (!catalog.has_cells && !catalog.has_fires) {
      count.textContent = 'Chờ dữ liệu';
      return;
    }
    count.textContent = 'Đang tải';
    mapRequest?.abort();
    mapRequest = new AbortController();
    const request = mapRequest.signal;
    try {
      const path = mode === 'nrt' ? 'stream/nrt/map?day=' + period + '&fires=' + (toggle.checked && period === liveDays.at(-1))
        : 'map/slice?period=' + period + '&fires=' + toggle.checked;
      const data = period ? await get(path, request) : {cells: [], fires: [], fire_count: 0};
      if (request.aborted || signal.aborted) return;
      map.set(data);
      count.textContent = data.cells.length ? number(data.cells.length) + ' ô có CO' + (mode === 'nrt' ? ' · dữ liệu thật' : '') : 'Chưa có CO';
      fireKey.hidden = !toggle.checked && mode !== 'nrt';
      fireKey.textContent = mode === 'nrt' ? (!toggle.checked ? 'Viền đỏ: ô đất liền vượt P95' : period === liveDays.at(-1) ? '● ' + number(data.fire_count) + ' điểm cháy FIRMS 24 giờ qua · viền đỏ: vượt P95'
        : 'FIRMS 24 giờ chỉ vẽ cho ngày mới nhất · viền đỏ: vượt P95') :
        '● ' + number(data.fire_count) + (mode === 'month' ? ' điểm cháy · gộp theo ô' : ' điểm cháy');
    } catch (error) {
      if (!request.aborted && !signal.aborted) {
        map.set({cells: [], fires: []});
        count.textContent = 'Không tải được';
        fireKey.hidden = false;
        fireKey.textContent = error.message;
      }
    }
  }
  const resetPicker = () => {
    pick.type = mode === 'month' ? 'month' : 'date';
    pick.min = dates[0] || '';
    pick.max = dates.at(-1) || '';
    pick.disabled = !dates.length;
  };
  wireSegment(main.querySelector('.segment'), value => {
    const previous = dates[index];
    mode = value;
    dates = datesFor(mode);
    const match = mode === 'month' ? dates.indexOf(previous?.slice(0, 7)) :
      dates.findLastIndex(day => day.startsWith(previous || ''));
    index = match < 0 ? Math.max(0, dates.length - 1) : match;
    resetPicker();
    showFrame();
  });
  slider.addEventListener('input', () => {
    index = Number(slider.value);
    time.textContent = dateLabel(dates[index]);
    slider.setAttribute('aria-valuetext', time.textContent);
    mapRequest?.abort();
    clearTimeout(timer);
    timer = setTimeout(showFrame, 85);
  });
  pick.addEventListener('change', () => {
    if (!pick.value) return;
    const match = dates.indexOf(pick.value);
    if (match === -1) {
      pick.setCustomValidity('Không có quan trắc CO tại mốc này.');
      pick.reportValidity();
      pick.value = dates[index];
      pick.setCustomValidity('');
      return;
    }
    index = match;
    showFrame();
  });
  toggle.addEventListener('change', showFrame);
  signal.addEventListener('abort', () => clearTimeout(timer), {once: true});
  resetPicker();
  await showFrame();
}

function calendarDays(start, end) {
  if (!start || !end) return [];
  const first = Date.parse(start);
  const last = Date.parse(end);
  const day = 86400000;
  if (!Number.isFinite(first) || !Number.isFinite(last) || last < first || last - first > 3660 * day) return [];
  return Array.from({length: Math.floor((last - first) / day) + 1}, (_, i) => new Date(first + i * day).toISOString().slice(0, 10));
}

function trendChart(node, source, field, labels, options) {
  let dates = [...new Set(source.map(row => row.period))].sort();
  if (dates[0]?.length === 10) dates = calendarDays(dates[0], dates.at(-1));
  const byKey = new Map(source.map(row => [row.region + '/' + row.period, row[field]]));
  const series = labels.map(name => ({name, values: dates.map(day => byKey.get(name + '/' + day))}));
  lineChart(node, dates, series, options);
}

export async function trends(main, query, signal) {
  const data = await get('trends', signal);
  if (signal.aborted) return;
  const seasonItems = [
    ['mua_kho_t1_t4', 'Mùa khô · T1–T4'],
    ['mua_mua_t6_t10', 'Mùa mưa · T6–T10'],
  ].flatMap(([option, caption]) => trendRegions.map((region, index) => {
    const row = data.seasons.findLast(item => item.nhan === region && item.phuong_an === option);
    return row && {name: caption + ' · ' + region, value: row.gia_tri, color: index === 0 ? 'var(--accent-strong)' : 'var(--blue)'};
  })).filter(Boolean);
  main.innerHTML = heading('TP.HCM & xu hướng', 'So sánh cột CO TP.HCM với cả nước và thời tiết Open-Meteo') +
    '<div class="stack"><section class="card">' + cardHead('Cột CO trung bình', 'mol/m² · Ô có ít nhất 50% đất liền Việt Nam',
      segment('Bước thời gian', [['month', 'Tháng'], ['day', 'Ngày']], 'month')) + '<div id="co-trend"></div></section>' +
    '<div class="layout equal"><section class="card">' + cardHead('Mùa khô và mùa mưa', 'Trung bình các tháng trong mùa · mol/m²') +
    bars(seasonItems, 4) + '</section><section class="card">' + cardHead('Phạm vi so sánh') +
    '<p class="muted small">TP.HCM theo ranh giới GADM 4.1 trước sáp nhập tháng 7/2025. Chuỗi dùng cột CO trung bình của các ô–ngày có quan trắc.</p>' +
    '<p class="card-foot">Gió lúc 13:00 giờ Việt Nam, mưa cộng theo ngày. Biểu đồ hiển thị giá trị trung bình trên các ô ghép được với dữ liệu CO.</p></section></div>' +
    '<div class="layout equal"><section class="card">' + cardHead('Tốc độ gió', 'm/s') +
    '<div id="wind-trend"></div></section><section class="card">' + cardHead('Lượng mưa', 'mm/ngày') +
    '<div id="rain-trend"></div></section></div></div>';
  function update(mode) {
    const source = mode === 'day' ? data.daily : data.monthly;
    trendChart(main.querySelector('#co-trend'), source, 'co', trendRegions,
      {shortDates: mode === 'day', title: 'Cột CO TP.HCM và cả nước', digits: 4});
    trendChart(main.querySelector('#wind-trend'), source, 'wind', trendRegions,
      {zero: true, compact: true, shortDates: mode === 'day', title: 'Tốc độ gió', digits: 2});
    trendChart(main.querySelector('#rain-trend'), source, 'rain', trendRegions,
      {zero: true, compact: true, shortDates: mode === 'day', title: 'Lượng mưa', digits: 2});
  }
  wireSegment(main.querySelector('.segment'), update);
  update('month');
}

function mainCorrelation(rows) {
  const value = rows.find(row => row.vung === 'Cả nước' && row.mua === 'ca_nam' && Number(row.tre_ngay) === 0)?.r;
  return value == null || value === '' ? '' : 'r = ' + number(Number(value), 3);
}

export async function fire(main, query, signal) {
  const [data, overviewData, boundary] = await Promise.all([get('analysis/fire', signal), get('overview', signal), getBoundary()]);
  if (signal.aborted) return;
  const scopes = Object.keys(data.preview);
  const defaultRegion = scopes.includes('Cả nước') ? 'Cả nước' : scopes[0];
  const primary = mainCorrelation(data.lag);
  main.innerHTML = heading('CO & điểm cháy', 'So sánh quan trắc Sentinel-5P với phát hiện cháy NASA FIRMS') +
    '<div class="stack"><div class="layout"><section class="card">' + cardHead('Tương quan chuỗi ngày · còn mùa vụ', 'Pearson r · một quan sát ghép cặp cho mỗi ngày và vùng') +
    '<p class="note">' + (data.preview['Cả nước']?.['0']?.r == null ? '' :
      '<b>r = ' + number(data.preview['Cả nước']['0'].r, 3) + '</b> cùng ngày trên toàn quốc. ') +
    'Chuỗi tổng hợp còn ảnh hưởng mùa vụ.' + (primary ? ' <a href="#phan-tich">Kết luận chính GĐ05</a> dùng ô–ngày, CO đã trừ nền tháng (' +
      primary + ' cùng ngày).' : '') + '</p><div class="spacer"></div>' +
    (scopes.length ? '<div class="controls"><label class="field"><span>Vùng</span><select id="fire-region">' +
      scopes.map(region => '<option' + (region === defaultRegion ? ' selected' : '') + '>' + e(region) + '</option>').join('') +
      '</select></label><div class="field"><span>Cháy trước ngày đo CO</span>' + segment('Độ trễ ngày', [['0', '0 ngày'], ['1', '1 ngày'], ['2', '2 ngày']], '0') +
      '</div></div><div id="lag-result"></div><div id="fire-chart" class="spacer"></div>' : empty('Chưa có chuỗi ngày theo vùng')) +
    '<details class="disclosure"><summary>Cách ghép theo ngày</summary><div class="note">Cháy được đếm theo ngày giờ Việt Nam từ FIRMS độc lập. Với độ trễ d, ghép số điểm cháy ngày t − d với cột CO ngày t. Ngày trong kỳ xuất có CO nhưng không ghi nhận cháy nhận giá trị 0 cho số điểm cháy. Hệ số mô tả tương quan giữa hai chuỗi tổng hợp theo vùng.</div></details></section>' +
    '<section class="card flush">' + cardHead('Bản đồ minh họa', overviewData.latest ? dateLabel(overviewData.latest) + ' · CO và FIRMS' : 'CO và FIRMS',
      '<a class="button" href="#ban-do?fires=1">Mở bản đồ</a>') + '<div id="fire-map">' +
    (overviewData.latest ? mapMarkup('compact') : empty('Chờ lát cắt bản đồ')) +
    '</div><div class="map-footer">' + legend() + '<span class="map-fire-key" id="fire-map-key">● FIRMS</span></div></section></div>' +
    (data.lag.length || data.figures.length ? '<section class="card">' + cardHead('Tương quan trên ô–ngày · GĐ05',
      'So độ lệch cột CO theo tháng với điểm cháy lân cận',
      '<a class="button" href="#phan-tich">Lọc theo mùa và vùng</a>') +
      (data.lag.length ? '<details class="disclosure"><summary>Xem bảng số đo Spark</summary><div>' +
        sourceTable(data.lag) + '</div></details>' : '') +
      (data.figures.length ? '<details class="disclosure"><summary>Xem hình phân tích</summary><div>' +
        figures(data.figures) + '</div></details>' : '') + '</section>' : '') + '</div>';
  if (scopes.length) {
    const select = main.querySelector('#fire-region');
    let lag = '0';
    function update() {
      const lags = data.preview[select.value];
      const selection = lags[lag];
      main.querySelector('#lag-result').innerHTML = '<div class="kpi-grid three">' +
        Object.entries(lags).map(([delay, {r, points}]) => kpi('Độ trễ ' + delay + ' ngày', number(r, 3),
          number(points.length) + ' ngày ghép', 'trend')).join('') + '</div>';
      scatter(main.querySelector('#fire-chart'), selection.points);
    }
    select.addEventListener('change', update);
    wireSegment(main.querySelector('.segment'), option => { lag = option; update(); });
    update();
  }
  if (overviewData.latest) {
    const host = main.querySelector('#fire-map');
    try {
      const slice = await get('map/slice?fires=true&period=' + overviewData.latest, signal);
      if (signal.aborted) return;
      connectMap(host, boundary, signal).set(slice);
      main.querySelector('#fire-map-key').textContent = '● ' + number(slice.fire_count) + ' điểm cháy';
    } catch (error) { if (!signal.aborted) host.innerHTML = empty('Không tải được bản đồ', error.message, 'error'); }
  }
}

const seasons = [['ca_nam', 'Cả năm'], ['kho', 'Mùa khô · T1–4'], ['mua', 'Mùa mưa · T6–10']];
const modelLabels = {khi_hau_o_thang: 'Mốc khí hậu ô–tháng', linear_regression: 'Hồi quy tuyến tính', gbt: 'GBT'};
const clusterColors = ['#2673aa', '#4bb7a3', '#fdc76f', '#ea7861', '#9849a0', '#a9c1ec'];

function correlationPanel(rows) {
  const regions = ['Cả nước', 'Tây Bắc', 'Hà Nội', 'TP.HCM', 'ĐBSCL'].filter(region => rows.some(row => row.vung === region));
  if (!regions.length) return empty('Chờ bảng tương quan GĐ05');
  return '<div class="controls"><label class="field"><span>Vùng</span><select id="ml-region">' +
    regions.map(region => '<option>' + e(region) + '</option>').join('') +
    '</select></label><label class="field"><span>Mùa</span><select id="ml-season">' +
    seasons.map(([key, label]) => '<option value="' + key + '">' + label + '</option>').join('') +
    '</select></label></div><div id="ml-correlation" aria-live="polite"></div>' +
    '<details class="disclosure"><summary>Cách đo tương quan</summary><div class="note">' +
    'Pearson r giữa độ lệch cột CO so với trung bình của chính ô trong tháng và log(1 + số điểm cháy trong 3×3 ô). ' +
    'Ở độ trễ d, điểm cháy xảy ra trước ngày đo CO d ngày. |r| càng gần 0 thì liên hệ tuyến tính càng yếu.</div></details>';
}

export async function ml(main, query, signal) {
  const data = await get('analysis/ml', signal);
  if (signal.aborted) return;
  const measure = (experiment, metric, option, label) => metricValue(data.metrics, experiment, metric, option, label);
  const dry = metricValue(data.seasons, 'co_theo_mua', 'co_tb', 'mua_kho_t1_t4', 'Cả nước');
  const wet = metricValue(data.seasons, 'co_theo_mua', 'co_tb', 'mua_mua_t6_t10', 'Cả nước');
  const seasonalRatio = ratio(dry, wet);
  const selectedK = measure('kmeans', 'k_chon');
  const silhouette = measure('kmeans', 'silhouette', 'kmeans', 'k=' + selectedK);
  const baseline = data.models.find(row => row.mo_hinh === 'khi_hau_o_thang');
  const gbt = data.models.find(row => row.mo_hinh === 'gbt');
  const rmseRatio = baseline && gbt ? ratio(Number(gbt.rmse), Number(baseline.rmse)) : null;
  const gain = rmseRatio === null ? null : (1 - rmseRatio) * 100;
  const clusterIds = [...new Set(data.cluster_cells.map(row => row[2]))].sort((a, b) => a - b);
  const exceeds = measure('nguong', 'so_o_ngay', 'vuot_nguong');
  const regular = measure('nguong', 'so_o_ngay', 'binh_thuong');
  const p95Share = ratio(exceeds, exceeds + regular);
  const p95Total = measure('nguong', 'so_o_thang');
  const fireNear = measure('nguong', 'ti_le_co_chay_gan', 'vuot_nguong');
  const fireRegular = measure('nguong', 'ti_le_co_chay_gan', 'binh_thuong');
  const primary = mainCorrelation(data.correlations);
  const waiting = empty('Chờ bảng xuất GĐ05');

  main.innerHTML = heading('Phân tích & ML', 'Mùa vụ, điểm cháy và ước lượng cột CO trên dữ liệu vệ tinh') +
    '<div class="stack"><div class="layout"><section class="card">' +
    cardHead('Tương quan ô–ngày · CO trừ nền tháng', 'Kết quả Pearson chính của GĐ05 · các ô đất liền Việt Nam') +
    (primary ? '<p class="note"><b>Kết luận chính · ' + primary + '</b> cùng ngày trên toàn quốc, sau khi trừ trung bình tháng của từng ô. ' +
      '<a href="#diem-chay">Tương quan chuỗi ngày</a> còn ảnh hưởng mùa vụ.</p><div class="spacer"></div>' : '') +
    correlationPanel(data.correlations) + '</section><section class="card">' +
    cardHead('Mùa khô và mùa mưa', 'Cột CO trung bình cả nước · mol/m²') +
    (seasonalRatio === null ? waiting : '<p class="result-badge">' + number(seasonalRatio, 2) + ' lần vào mùa khô so với mùa mưa</p>' +
      '<div class="spacer">' + bars([
        {name: 'Mùa khô · T1–4', value: dry},
        {name: 'Mùa mưa · T6–10', value: wet, color: 'var(--blue)'},
      ], 5) + '</div>') + '</section></div>' +
    '<div class="layout equal"><section class="card">' + cardHead('Phân cụm K-Means', 'Cột CO theo 12 tháng và số điểm cháy · ô chạm đất liền') +
    (clusterIds.length ? '<div id="cluster-map">' + mapMarkup('compact') + '</div><div class="series-legend spacer">' +
      clusterIds.map(id => {
        const count = data.clusters.find(row => Number(row.cum) === id)?.so_o;
        const description = id === 0 ? ' · CO thấp hơn' : id === 1 ? ' · CO cao hơn' : '';
        return '<span><i style="--series:' + clusterColors[id % clusterColors.length] + '"></i>Cụm ' + id + description +
          (count == null ? '' : ' · ' + number(count) + ' ô') + '</span>';
      }).join('') + '</div>' : waiting) +
    (Number.isFinite(silhouette) ? '<p class="note"><b>k = ' + number(selectedK) + '</b> có điểm silhouette cao nhất (' +
      number(silhouette, 3) + ') trong các giá trị k = 2–8 đã thử. Điểm càng cao thì các cụm càng tách biệt.</p>' +
      '<details class="disclosure"><summary>Điểm silhouette theo số cụm</summary><div>' +
      bars(data.metrics.filter(row => row.thi_nghiem === 'kmeans' && row.chi_so === 'silhouette' && row.phuong_an === 'kmeans')
        .sort((a, b) => a.nhan.localeCompare(b.nhan)).map(row => ({name: row.nhan, value: row.gia_tri})), 3) + '</div></details>' : '') +
    '</section><section class="card">' + cardHead('GBT và mốc khí hậu', 'Huấn luyện trên năm 2024 · đánh giá trên năm 2025') +
    (gain === null ? '' : '<p class="note"><b>GBT giảm RMSE ' + number(gain, 1) +
      '%</b> so với mốc khí hậu ô–tháng. Mức cải thiện thấp hơn mục tiêu giảm 10%.</p>') +
    (data.models.length ? '<div class="spacer">' + table(['Mô hình', 'RMSE', 'MAE', 'R²'],
      data.models.map(row => [e(modelLabels[row.mo_hinh] || row.mo_hinh), number(row.rmse, 5, 5), number(row.mae, 5, 5), number(row.r2, 3, 3)])) +
      '</div><p class="card-foot">RMSE và MAE tính theo mol/m². Mốc khí hậu dùng trung bình của từng ô và tháng năm 2024.' +
      (gbt ? ' Tập đánh giá có ' + number(gbt.so_dong_test) + ' dòng.' : '') + '</p>' : waiting) + '</section></div>' +
    (data.forecast.length ? '<section class="card">' + cardHead('Quan trắc và ước lượng cột CO', 'mol/m² · Tập kiểm tra năm 2025',
      segment('Vùng ước lượng', [['Cả nước', 'Cả nước'], ['TP.HCM', 'TP.HCM']], 'Cả nước')) +
      '<div id="forecast-chart"></div></section>' : '') +
    '<section class="card">' + cardHead('Ô–ngày vượt ngưỡng P95', 'Chỉ tính ô có ít nhất 50% diện tích là đất liền Việt Nam') +
    (p95Share === null ? '' : '<div class="kpi-grid three">' +
      kpi('Ngưỡng lịch sử', number(p95Total), 'Ô–tháng', 'grid') +
      kpi('Ô–ngày vượt ngưỡng', number(exceeds), number(p95Share * 100, 1) + '% ô–ngày được xét', 'trend') +
      kpi('Có điểm cháy gần', number(fireNear, 2) + '%', 'Ô trong ngưỡng · ' + number(fireRegular, 2) + '%', 'fire') + '</div>') +
    (data.threshold_available && data.latest ? '<div class="controls"><label class="field"><span>Ngày quan trắc</span><input type="date" id="p95-day" min="' +
      e(data.first_day) + '" max="' + e(data.latest) + '" value="' + e(data.latest) + '"></label></div><div id="p95-list" aria-live="polite"></div>' : waiting) +
    '<details class="disclosure"><summary>Cách đặt ngưỡng</summary><div class="note">P95 là phân vị 95 của cột CO lịch sử theo từng ô và tháng. ' +
    'Ô–tháng có dưới 10 quan trắc dùng ngưỡng vùng cùng tháng.</div></details>' +
    (data.anomalies.length ? '<details class="disclosure"><summary>Ô vượt ngưỡng theo tháng và vùng</summary><div>' +
      table(['Tháng', 'Vùng', 'Ô–ngày vượt ngưỡng', 'Có cháy gần'], data.anomalies.map(row => [
        e(dateLabel(row.thang)), e(row.vung), number(row.so_o_ngay_vuot), number(row.ti_le_co_chay_gan * 100, 1) + '%',
      ])) + '</div></details>' : '') + '</section>' +
    (data.metrics.length ? '<a href="#he-thong?stage=05">Xem toàn bộ số đo GĐ05 →</a>' : '') + '</div>';

  const regionInput = main.querySelector('#ml-region');
  if (regionInput) {
    const seasonInput = main.querySelector('#ml-season');
    const host = main.querySelector('#ml-correlation');
    function renderCorrelation() {
      const rows = data.correlations.filter(row => row.vung === regionInput.value && row.mua === seasonInput.value)
        .sort((a, b) => a.tre_ngay - b.tre_ngay);
      host.innerHTML = '<div class="kpi-grid three">' + rows.map(row => kpi(
        row.tre_ngay === 0 ? 'Cùng ngày' : 'Trễ ' + row.tre_ngay + ' ngày', number(row.r, 3),
        number(row.n) + ' ô–ngày', 'trend')).join('') + '</div>';
    }
    regionInput.addEventListener('change', renderCorrelation);
    seasonInput.addEventListener('change', renderCorrelation);
    renderCorrelation();
  }

  if (data.forecast.length) {
    function renderForecast(region) {
      const subset = data.forecast.filter(row => row.vung === region);
      const lookup = new Map(subset.map(row => [row.ngay, row]));
      const days = [...lookup.keys()].sort();
      const dates = calendarDays(days[0], days.at(-1));
      const series = [['Quan trắc', 'co_thuc_te'], ['GBT', 'co_gbt'], ['Mốc khí hậu ô–tháng', 'co_khi_hau']]
        .map(([name, key]) => ({name, values: dates.map(day => {
          const value = lookup.get(day)?.[key];
          return value == null || value === '' ? null : Number(value);
        })}));
      lineChart(main.querySelector('#forecast-chart'), dates, series, {shortDates: true, title: 'Quan trắc, GBT và mốc khí hậu', digits: 4});
    }
    wireSegment(main.querySelector('#forecast-chart').closest('section').querySelector('.segment'), renderForecast);
    renderForecast('Cả nước');
  }

  const dateInput = main.querySelector('#p95-day');
  if (dateInput) {
    const list = main.querySelector('#p95-list');
    let request;
    signal.addEventListener('abort', () => request?.abort(), {once: true});
    async function updateAlerts() {
      if (!dateInput.value || !dateInput.validity.valid) return;
      request?.abort();
      request = new AbortController();
      const local = request.signal;
      list.innerHTML = empty('Đang đọc ngưỡng cho ngày này');
      try {
        const result = await get('analysis/ml/anomalies?day=' + dateInput.value, local);
        if (local.aborted || signal.aborted) return;
        const rows = table(['Vùng / ô', 'Cột CO · mol/m²', 'Ngưỡng P95', 'Mức vượt'], result.rows.map(row => [
          e(row.vung === 'khác' ? 'Vùng khác' : row.vung) + '<br><small class="muted">' + row.o_lat + ' / ' + row.o_lon + '</small>',
          number(row.co_tb, 5), number(row.nguong, 5), number(row.vuot_pct, 1) + '%',
        ]));
        list.innerHTML = result.rows.length ? '<p><b>' + number(result.count) + ' ô vượt ngưỡng</b></p>' +
          '<details class="disclosure"><summary>Xem các ô vượt cao nhất</summary><div>' + rows + '</div></details>' :
          empty(result.available ? 'Chưa ghi nhận ô vượt ngưỡng trong ngày' : 'Chờ bảng ngưỡng P95');
      } catch (error) { if (!local.aborted) list.innerHTML = empty('Không tải được ngưỡng', error.message, 'error'); }
    }
    dateInput.addEventListener('change', updateAlerts);
    await updateAlerts();
  }
  if (clusterIds.length) {
    const boundary = await getBoundary();
    if (!signal.aborted) {
      const palette = Object.fromEntries(clusterIds.map(id => [id, clusterColors[id % clusterColors.length]]));
      connectMap(main.querySelector('#cluster-map'), boundary, signal, null, palette).set({cells: data.cluster_cells, fires: []});
    }
  }
}
function alertExcess(row) {
  if (Number.isFinite(row.vuot_pct)) return row.vuot_pct;
  const quotient = ratio(row.co_tb, row.nguong);
  return quotient === null ? null : Math.max(0, (quotient - 1) * 100);
}

function satelliteTime(value) {
  if (!value) return '—';
  const utc = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(value) ? value : value + 'Z';
  return timeLabel(utc, true);
}

function newBatchRun(batches, i) {
  if (!i) return false;
  const current = batches[i];
  const previous = batches[i - 1];
  const gap = Date.parse(current.thoi_diem) - Date.parse(previous.thoi_diem);
  return gap > 30000 || (Number.isFinite(current.batch) && Number.isFinite(previous.batch) && current.batch <= previous.batch);
}

export async function stream(main, query, signal) {
  const live = await get('stream/nrt', signal).catch(() => null);
  if (signal.aborted) return;
  const asked = query.get('nguon');
  const hasLive = Boolean(live && (live.passes.length || live.running));
  let source = ['that', 'phat_lai'].includes(asked) ? asked : live?.mode === 'phat_lai' || !hasLive ? 'phat_lai' : 'that';
  main.innerHTML = heading('Gần thời gian thực', 'Kafka và Spark Structured Streaming',
    segment('Nguồn dữ liệu', [['that', 'Dữ liệu thật'], ['phat_lai', 'Phát lại']], source)) +
    '<div id="stream-body">' + empty('Đang đọc trạng thái') + '</div>';
  const host = main.querySelector('#stream-body');
  let view;
  const show = first => {
    view?.abort();
    view = new AbortController();
    host.dataset.source = source;
    host.innerHTML = empty('Đang đọc trạng thái');
    (source === 'that' ? liveStream : replayStream)(host, view.signal, first).catch(error => {
      if (!view.signal.aborted) host.innerHTML = empty('Không đọc được dữ liệu streaming', error.message, 'error');
    });
  };
  signal.addEventListener('abort', () => view?.abort(), {once: true});
  wireSegment(main.querySelector('.page-head .segment'), value => {
    source = value;
    history.replaceState(null, '', '#streaming?nguon=' + source);
    show();
  });
  show(live);
}

function duration(seconds) {
  if (!Number.isFinite(seconds)) return '—';
  return seconds < 120 ? number(seconds, 0) + ' giây' : number(seconds / 60, 1) + ' phút';
}

const clock = value => timeLabel(value).split(' ')[0];

async function liveStream(host, signal, first) {
  const boundary = await getBoundary();
  let data = first || await get('stream/nrt', signal);
  let orbit = null;
  let fires = true;
  let timer;
  let mapRequest;
  let map;
  let signature;
  signal.addEventListener('abort', () => { clearTimeout(timer); mapRequest?.abort(); }, {once: true});

  function paint() {
    const latest = data.latest;
    const live = data.latest_live;
    const next = data.next_pass;
    const state = data.state || {};
    const selected = data.passes.find(item => item.quy_dao === orbit) || latest;
    orbit = selected?.quy_dao ?? null;
    const status = data.running ? ['done', 'Đang hỏi NASA mỗi ' + number((state.chu_ky_s || 600) / 60) + ' phút']
      : data.mode === 'nrt' ? ['bad', 'Producer không phản hồi'] : ['', 'Producer dữ liệu thật đang tắt'];
    const delays = data.passes.map(item => item.nasa_minutes).filter(Number.isFinite);
    const expected = next ? Date.parse(next.chup_du_kien) : NaN;
    // chỉ hiện lượt kế tiếp khi nó chưa có trong dữ liệu (lượt gần nhất cũ hơn mốc dự kiến)
    const waiting = Number.isFinite(expected) && (!latest || expected > Date.parse(latest.captured) + 3600e3);
    const window = delays.length ? [Math.min(...delays), Math.max(...delays)] : [45, 65];
    const nextText = waiting ? 'chụp khoảng ' + timeLabel(next.chup_du_kien) + ', có trên NASA khoảng ' +
      clock(new Date(expected + window[0] * 60e3)) + '–' + clock(new Date(expected + window[1] * 60e3)) : '';
    const alerts = data.alerts.filter(row => row.quy_dao === orbit).sort((a, b) => b.vuot_pct - a.vuot_pct);
    const alertRows = alerts.map(row => [
      e(satelliteTime(row.gio_quet_utc)),
      '<b>' + e(row.tinh || row.vung_trong_tam || row.vung || '—') + '</b>' +
        (row.vung_trong_tam && row.tinh ? '<br><small class="muted">' + e(row.vung_trong_tam) + '</small>' : ''),
      e(number(row.co_tb, 5) + ' / ' + number(row.nguong, 5)),
      e(number(row.vuot_pct, 1) + '%'),
    ]);
    const alertHeaders = ['Giờ chụp', 'Tỉnh', 'Cột CO / P95', 'Mức vượt'];
    const passRows = data.passes.map(item => [
      e(timeLabel(item.captured)), e(String(item.quy_dao)), e(number(item.pixels)), e(number(item.alerts)),
      e(number(item.nasa_minutes, 0) + ' phút'), e(duration(item.processing_seconds)),
      e(item.system_seconds == null ? '—' : duration(item.system_seconds)),
      item.backfill ? 'Nạp bù' : '<span class="badge done">Trực tiếp</span>',
    ]);
    const options = data.passes.filter(item => item.cells).map(item => '<option value="' + item.quy_dao + '"' +
      (item.quy_dao === orbit ? ' selected' : '') + '>' + e(timeLabel(item.captured) + ' · QĐ ' + item.quy_dao) + '</option>').join('');
    host.dataset.latestPass = latest?.quy_dao ?? '';
    host.innerHTML = '<div class="kpi-grid four">' +
      kpi('Lượt bay gần nhất', latest ? timeLabel(latest.captured) : '—', latest ? 'Giờ chụp · quỹ đạo ' + latest.quy_dao : 'Chưa có dữ liệu thật', 'orbit') +
      kpi('Cảnh báo lượt này', number(latest?.alerts), latest ? number(latest.pixels) + ' điểm ảnh · ô đất liền VN' : 'Chờ dữ liệu', 'stream') +
      kpi('Trễ NASA', number(latest?.nasa_minutes, 0), latest ? 'phút · chụp → có trên NASA' : 'Chờ dữ liệu', 'calendar') +
      (live ? kpi('Trễ hệ thống', duration(live.system_seconds), 'có trên NASA → cảnh báo · lượt ' + clock(live.captured), 'trend')
        : kpi('Trễ xử lý', duration(latest?.processing_seconds), latest ? 'thấy file → cảnh báo · lượt nạp bù' : 'Chờ dữ liệu', 'trend')) +
      '</div><div class="nrt-strip"><span id="stream-status" class="badge ' + status[0] + '">' + status[1] + '</span>' +
      '<span class="badge live-source">Dữ liệu thật · Sentinel-5P NRTI</span>' +
      (state.hoi_luc ? '<span class="small muted">Hỏi NASA lúc ' + e(clock(state.hoi_luc)) +
        (data.running && state.hoi_ke_tiep ? ' · lần kế ' + e(clock(state.hoi_ke_tiep)) : '') + '</span>' : '') +
      (nextText ? '<span id="nrt-next" class="small"><b>Lượt kế tiếp (ước tính):</b> ' + e(nextText) + '</span>' : '') +
      '<button type="button" class="button" id="refresh-stream">' + icon('reset', 15) + ' Làm mới</button></div>' +
      '<div class="layout"><section class="card flush">' +
      cardHead('Cột CO lượt bay', selected ? 'Chụp ' + timeLabel(selected.captured) + ' · lưới 0,1°' : 'Chưa có lượt bay',
        options ? '<label class="field"><span>Lượt bay</span><select id="nrt-pass">' + options + '</select></label>' : '') +
      '<div class="period-controls"><label class="toggle"><input id="nrt-fires" type="checkbox"' + (fires ? ' checked' : '') +
      (data.fires ? '' : ' disabled') + '> Điểm cháy FIRMS 24 giờ qua</label></div>' +
      '<div id="nrt-map">' + (selected ? mapMarkup('compact') : empty('Chưa có dữ liệu thật', 'Bật: bash pipeline/infra/demo_stream.sh bat_that')) + '</div>' +
      '<div class="map-footer">' + legend() + '<span class="small muted"><span class="mark-key"></span> Ô đất liền vượt P95 ô–tháng</span>' +
      '<span id="nrt-fire-key" class="map-fire-key"></span></div></section>' +
      '<div class="stack"><section class="card">' + cardHead('Cảnh báo lượt bay', number(selected?.alerts ?? 0) + ' ô đất liền Việt Nam vượt P95 · xếp theo mức vượt') +
      (alertRows.length ? '<div id="nrt-alerts" class="stream-alert-table">' + table(alertHeaders, alertRows.slice(0, 8)) + '</div>' +
        (alertRows.length > 8 ? '<details class="disclosure"><summary>Xem thêm ' + number(alertRows.length - 8) +
          ' ô vượt cao nhất</summary><div class="stream-alert-table">' + table(alertHeaders, alertRows.slice(8)) + '</div></details>' : '')
        : empty(selected ? 'Lượt bay này không có ô vượt ngưỡng' : 'Chưa có cảnh báo thật')) +
      '<p class="card-foot">Giờ Việt Nam. Ngưỡng P95 ô–tháng tính từ batch 2024–2025.</p></section></div></div>' +
      '<section class="card spacer">' + cardHead('Các lượt bay đã nhận', 'Trễ NASA: chụp → có trên NASA. Trễ hệ thống: có trên NASA → cảnh báo.') +
      (passRows.length ? '<div id="nrt-passes">' + table(['Giờ chụp', 'Quỹ đạo', 'Điểm ảnh', 'Cảnh báo', 'Trễ NASA', 'Trễ xử lý', 'Trễ hệ thống', 'Cách nhận'], passRows) + '</div>'
        : empty('Chưa nhận lượt bay nào')) +
      '<p class="card-foot">Nạp bù: file đã có trên NASA trước khi bật producer, nên chỉ đo được trễ NASA và trễ xử lý.' +
      (data.fires ? ' FIRMS: ' + number(data.fires.so_diem) + ' điểm cháy trong khung, tải lúc ' + e(timeLabel(data.fires.tai_luc)) + '.' : '') + '</p></section>';
    host.querySelector('#refresh-stream').addEventListener('click', () => update(true));
    host.querySelector('#nrt-pass')?.addEventListener('change', event => { orbit = Number(event.target.value); paint(); });
    host.querySelector('#nrt-fires').addEventListener('change', event => { fires = event.target.checked; loadMap(); });
    map = selected ? connectMap(host.querySelector('#nrt-map'), boundary, signal) : null;
    loadMap();
  }

  async function loadMap() {
    if (!map || orbit == null) return;
    mapRequest?.abort();
    mapRequest = new AbortController();
    const request = mapRequest.signal;
    const key = host.querySelector('#nrt-fire-key');
    try {
      const slice = await get('stream/nrt/map?orbit=' + orbit + '&fires=' + fires, request);
      if (request.aborted || signal.aborted) return;
      map.set(slice);
      key.textContent = fires ? '● ' + number(slice.fire_count) + ' điểm cháy 24 giờ' : '';
    } catch (error) {
      if (!request.aborted && !signal.aborted) key.textContent = error.message;
    }
  }

  async function update(force = false) {
    clearTimeout(timer);
    try {
      if (force || signature) data = await get('stream/nrt', signal);
      if (signal.aborted) return;
      const next = JSON.stringify([data.passes.map(item => [item.quy_dao, item.cells, item.alerts]), data.state?.hoi_luc, data.running]);
      if (force || next !== signature) { signature = next; paint(); }
    } catch (error) {
      if (!signal.aborted) host.querySelector('#stream-status')?.replaceChildren('Không đọc được trạng thái');
    }
    if (!signal.aborted) timer = setTimeout(update, 30000);
  }
  await update();
}

async function replayStream(host, signal) {
  let timer;
  let pending = false;
  let minimumOnly = true;
  signal.addEventListener('abort', () => clearTimeout(timer), {once: true});

  function renderStream(data) {
    const state = data.state || {};
    const status = String(state.status || state.trang_thai || '').toLowerCase();
    const now = state.updated_at || state.cap_nhat;
    const running = ['running', 'live', 'active', 'dang_chay', 'đang chạy'].includes(status);
    const replay = ['replay', 'phat_lai', 'phát lại'].includes(status) || (running && state.mode === 'replay');
    const active = running && !replay;
    const text = replay ? 'Đang nhận lô phát lại' : active ? 'Đang nhận dữ liệu gần thực' : 'Demo streaming đang tắt';
    const latency = state.latency_seconds ?? state.do_tre_giay;
    const throughput = state.rows_per_second ?? state.throughput;
    const delay5 = metricValue(data.metrics, 'stream', 'do_tre_tb', 'trigger_5s');
    const delay30 = metricValue(data.metrics, 'stream', 'do_tre_tb', 'trigger_30s');
    const fastest = data.metrics.find(row => row.thi_nghiem === 'stream' &&
      row.chi_so === 'producer_ban_ghi_moi_giay' && row.phuong_an === 'toi_da_5s')?.gia_tri;
    const alertRows = data.alerts.map(row => ({row, excess: alertExcess(row)}))
      .filter(({excess}) => !minimumOnly || (excess !== null && excess >= 1))
      .map(({row, excess}) => {
        const region = row.vung_trong_tam || row.vung;
        const place = row.tinh || region || '—';
        const secondary = [region && region !== place ? region : '',
          row.o_lat != null && row.o_lon != null ? 'Ô ' + row.o_lat + ' / ' + row.o_lon : ''].filter(Boolean);
        const land = Number.isFinite(row.ty_le_dat_vn)
          ? ' title="' + number(row.ty_le_dat_vn * 100, 1) + '% diện tích ô là đất liền Việt Nam"' : '';
        const displayExcess = excess === null ? '—' : excess < .1 ? '< 0,1%' : number(excess, 2) + '%';
        return [
          e(timeLabel(row.thoi_gian_canh_bao, true)),
          e(satelliteTime(row.gio_quet_utc)),
          '<b' + land + '>' + e(place) + '</b>' + (secondary.length ? '<br><small class="muted">' +
            e(secondary.join(' · ')) + '</small>' : ''),
          e(number(row.co_tb, 5) + ' / ' + number(row.nguong, 5)),
          e(displayExcess),
        ];
      });
    const alertHeaders = ['Giờ ghi cảnh báo', 'Giờ quét vệ tinh', 'Tỉnh / vùng', 'Cột CO / P95', 'Mức vượt'];
    const check = data.cross_check;
    const liveStatus = '<span id="stream-status" class="badge ' + (replay || active ? 'done' : '') + '">' + text + '</span>';
    const moreAlertsOpen = host.querySelector('#more-stream-alerts')?.open;
    const focusFilter = document.activeElement?.id === 'min-stream-excess';
    host.dataset.updated = now || '';
    host.dataset.latestAlert = data.alerts[0]?.thoi_gian_canh_bao || '';
    host.innerHTML = '<div class="kpi-grid three">' +
      kpi('Độ trễ TB', number(latency, 2), state.p95_seconds != null ? 'giây · P95 ' + number(state.p95_seconds, 2)
        : latency == null ? 'Chờ số đo' : 'giây', 'calendar') +
      kpi('Thông lượng xử lý lô', number(throughput, 0), 'bản ghi/giây xử lý', 'trend') +
      kpi('Cảnh báo của lô gần nhất', number(state.batch_alerts), state.batch != null ? 'Lô ' + state.batch : 'Chờ số đo', 'stream') +
      '</div><p class="stream-config muted small"><span class="badge">Phát lại file OFFL 03/2025</span> Trigger 10 s · producer gửi 1.000 bản ghi/s</p><section class="card">' +
      cardHead('Cảnh báo gần nhất', now ? 'Lô cập nhật ' + timeLabel(now, true) : '',
        liveStatus + '<button type="button" class="button" id="refresh-stream">' + icon('reset', 15) + ' Làm mới</button>') +
      '<label class="toggle"><input type="checkbox" id="min-stream-excess"' + (minimumOnly ? ' checked' : '') +
      '> Chỉ hiện vượt ≥ 1%</label>' +
      (alertRows.length ? '<div id="stream-alerts" class="stream-alert-table">' + table(alertHeaders, alertRows.slice(0, 8)) + '</div>' :
        empty(data.alerts.length && minimumOnly ? 'Chưa có cảnh báo vượt từ 1%' : 'Chưa ghi nhận cảnh báo')) +
      (alertRows.length > 8 ? '<details id="more-stream-alerts" class="disclosure"' + (moreAlertsOpen ? ' open' : '') +
        '><summary>Xem thêm cảnh báo</summary><div class="stream-alert-table">' +
        table(alertHeaders, alertRows.slice(8)) + '</div></details>' : '') +
      '<p class="card-foot">Hai cột giờ đều theo giờ Việt Nam. Chỉ hiện ô có ít nhất 50% đất liền Việt Nam. Cột CO tính theo mol/m². Tự làm mới mỗi 10 giây.</p></section>' +
      (check ? '<section id="stream-cross-check" class="card spacer">' + cardHead('Kiểm chéo với batch', 'Ô trong Việt Nam · phát lại tháng 03/2025') +
        '<div class="result-item"><span>Khớp theo batch</span><strong>' + number(check.batch_match_pct, 2) + '% · ' +
        number(check.chung) + '/' + number(check.canh_bao_batch) + '</strong></div>' +
        '<div class="result-item"><span>Khớp theo stream</span><strong>' + number(check.stream_match_pct, 2) + '% · ' +
        number(check.chung) + '/' + number(check.canh_bao_stream) + '</strong></div>' +
        '<p class="card-foot">Một quỹ đạo có thể nằm trong hai lô, khiến một phần của ô vượt ngưỡng.</p></section>' : '') +
      (data.batches.length ? '<section class="card spacer">' + cardHead('Độ trễ theo lô', 'Các lô xử lý gần nhất · giây') +
        '<div id="stream-chart"></div></section>' : '') +
      (delay5 == null || delay30 == null ? '' : '<section class="card spacer">' + cardHead('Đối chứng phát lại', 'Độ trễ trung bình trong hệ thống',
        '<a class="button" href="#he-thong?stage=06&experiment=stream&metric=do_tre_tb">Xem số đo</a>') +
        '<div class="result-item"><span>Chu kỳ 5 giây / 30 giây</span><strong>' + number(delay5, 1) +
        ' / ' + number(delay30, 1) + ' giây</strong></div>' +
        (fastest == null ? '' : '<div class="result-item"><span>Tốc độ gửi cao nhất của producer</span><strong>' +
          number(fastest) + ' bản ghi/giây</strong></div>') + '</section>');
    if (data.batches.length) lineChart(host.querySelector('#stream-chart'),
      data.batches.map(batch => timeLabel(batch.thoi_diem, true).split(' ')[0]), [
        {name: 'Trung bình', values: data.batches.map(batch => batch.do_tre_tb_s)},
        {name: 'P95', values: data.batches.map(batch => batch.do_tre_p95_s)},
      ], {dateFormat: value => value, title: 'Độ trễ theo lô', digits: 2, breakBefore: i => newBatchRun(data.batches, i)});
    host.querySelector('#refresh-stream').addEventListener('click', update);
    const filter = host.querySelector('#min-stream-excess');
    filter.addEventListener('change', () => {
      minimumOnly = filter.checked;
      renderStream(data);
    });
    if (focusFilter) filter.focus({preventScroll: true});
  }

  async function update() {
    if (pending) return;
    pending = true;
    clearTimeout(timer);
    try {
      const data = await get('analysis/stream', signal);
      if (signal.aborted) return;
      renderStream(data);
    } catch (error) {
      if (!signal.aborted) host.innerHTML = empty('Không đọc được tệp streaming', error.message, 'error');
    } finally {
      pending = false;
    }
    if (!signal.aborted) timer = setTimeout(update, 10000);
  }
  await update();
}
