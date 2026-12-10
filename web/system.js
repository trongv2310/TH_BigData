import {bars} from './charts.js';
import {markdown} from './markdown.js';
import {cardHead, empty, escapeHtml as e, get, heading, icon, number, pretty, segment, table, timeLabel, wireSegment} from './ui.js';

const priorities = [
  ['03', 'tong_ket_luu_tru', 'dung_luong', 'Dung lượng'],
  ['03', 'dinh_dang', 'thoi_gian_q2', 'Định dạng & nén'],
  ['03', 'phan_vung', 'thoi_gian_loc_1_ngay', 'Phân vùng'],
  ['03', 'nhan_ban', 'dung_luong_that', 'Nhân bản HDFS'],
  ['04', 'shuffle_partitions', 'thoi_gian_job', 'Partitions & AQE'],
  ['04', 'so_executor', 'thoi_gian_job', 'Spark executors'],
];
const unitLabels = {'dong': 'dòng', 'diem anh': 'điểm ảnh', 'diem chay': 'điểm cháy', 'ngay': 'ngày', 'o': 'ô', 'mol/m2': 'mol/m²'};

function label(experiment, evidence) {
  const details = evidence[experiment];
  return details ? details[0] : pretty(experiment);
}
function statusClass(status) {
  return status === 'Đạt' ? 'done' : status === 'Không' ? 'bad' : 'active';
}
const groupedMetrics = (groups, stage) => {
  if (stage) return groups[stage] || {};
  return Object.assign({}, ...Object.values(groups));
};
const option = (value, label) => '<option value="' + e(value) + '">' + e(label) + '</option>';

function fiveV(kpi) {
  const volume = kpi.rows ? number(kpi.rows.gia_tri) + ' dòng CO trước lọc QA.' : 'Quỹ đạo, số dòng và dung lượng.';
  const veracity = kpi.coverage ? number(kpi.coverage.gia_tri, 1) + '% ô đất liền có CO dùng được mỗi ngày (TB).' : 'Ngưỡng QA và độ phủ.';
  return '<div class="v-grid">' +
    [['Volume', volume, 'he-thong?stage=03&experiment=tong_ket_luu_tru&metric=dung_luong'],
      ['Velocity', 'Độ trễ và thông lượng Kafka–Spark.', 'streaming'],
      ['Variety', 'NetCDF · CSV · JSON → Parquet.', 'he-thong?stage=03&experiment=dinh_dang'],
      ['Veracity', veracity, 'he-thong?stage=04&experiment=tao_o_ngay&metric=ti_le_giu_lai'],
      ['Value', 'Xu hướng cột CO, điểm cháy và cảnh báo.', 'xu-huong']].map(([name, definition, href]) =>
      '<a class="v-item" href="#' + href + '"><strong>' + name + '</strong><p>' + e(definition) + '</p></a>').join('') + '</div>';
}

export async function metrics(main, query, signal) {
  const [data, project] = await Promise.all([get('metrics/catalog', signal), get('overview', signal)]);
  if (signal.aborted) return;
  main.innerHTML = heading('Hệ thống Big Data', 'Lưu trữ, xử lý phân tán và toàn bộ số đo của đồ án',
    '<span class="time-chip">' + icon('stack', 15) + ' ' + number(data.count) + ' số đo</span>') +
    '<div class="stack"><section class="card">' + cardHead('5V của dữ liệu') + fiveV(project.kpi) + '</section>' +
    '<section class="card">' + cardHead('Thí nghiệm và số đo', '', '<a class="button" href="#nhat-ky">Mở nhật ký</a>') +
    '<div class="tile-list" id="shortcuts">' + priorities.map(([stage, experiment, metric, title]) =>
      '<button type="button" class="button" data-test="' + stage + '/' + experiment + '/' + metric + '">' + title + '</button>').join('') +
    '</div><div class="controls"><label class="field"><span>Giai đoạn</span><select id="stage-filter"></select></label>' +
    '<label class="field"><span>Thí nghiệm</span><select id="experiment-filter"></select></label>' +
    '<label class="field"><span>Chỉ số</span><select id="metric-filter"></select></label>' +
    '<label class="field wide"><span>Tìm trong phương án, nhãn và ghi chú</span><input id="metric-search" type="search" maxlength="150" placeholder="Ví dụ · parquet_zstd"></label></div>' +
    '<div id="metric-context"></div><div id="metric-chart"></div><div id="metric-grid" aria-live="polite"></div>' +
    '<div class="pagination"><span class="small muted" id="page-label"></span><div><button class="button" type="button" id="previous-page">Trước</button>' +
    '<button class="button" type="button" id="next-page">Sau</button></div></div></section></div>';

  const stageNode = main.querySelector('#stage-filter');
  const expNode = main.querySelector('#experiment-filter');
  const metricNode = main.querySelector('#metric-filter');
  const search = main.querySelector('#metric-search');
  const context = main.querySelector('#metric-context');
  const chart = main.querySelector('#metric-chart');
  const grid = main.querySelector('#metric-grid');
  const previous = main.querySelector('#previous-page');
  const next = main.querySelector('#next-page');
  const pageLabel = main.querySelector('#page-label');
  let page = 1;
  let request;
  let timer;
  signal.addEventListener('abort', () => { request?.abort(); clearTimeout(timer); }, {once: true});

  const stages = [...new Set([...Object.keys(data.stages), ...Object.keys(data.groups)])].sort();
  stageNode.innerHTML = option('', 'Tất cả giai đoạn') + stages.map(key => option(key, 'GĐ' + key + ' · ' + (data.stages[key] || key))).join('');

  function setFilters(stage = '', experiment = '', metric = '') {
    stageNode.value = stages.includes(stage) ? stage : '';
    const group = groupedMetrics(data.groups, stageNode.value);
    const experiments = Object.keys(group).sort();
    const requested = experiment && !experiments.includes(experiment) ? [experiment] : [];
    expNode.innerHTML = option('', 'Tất cả thí nghiệm') + [...experiments, ...requested].map(key => option(key, label(key, data.evidence))).join('');
    expNode.value = experiment;
    const experimentMetrics = group[experiment] || {};
    const choices = experiment ? Object.keys(experimentMetrics)
      : [...new Set(Object.values(group).flatMap(items => Object.keys(items)))];
    if (metric && !choices.includes(metric)) choices.push(metric);
    metricNode.innerHTML = option('', 'Tất cả chỉ số') + choices.sort().map(key => option(key, pretty(key))).join('');
    metricNode.value = metric;
  }

  async function update() {
    request?.abort();
    request = new AbortController();
    const local = request.signal;
    const stage = stageNode.value;
    const experiment = expNode.value;
    const selected = metricNode.value;
    const detail = data.evidence[experiment];
    const href = '#nhat-ky?stage=' + e(stage) + '&section=e';
    chart.innerHTML = '';
    context.innerHTML = experiment ? '<div class="note"><b>' + e(label(experiment, data.evidence)) +
      '</b>' + (detail?.[1] ? '<br>' + e(detail[1]) : '') +
      ((detail?.[2] || detail?.[3]) ? '<br>' +
        (detail[2] ? '<span>Kỳ vọng · ' + e(detail[2]) + '</span>' : '') +
        (detail[3] ? '<br><span>Kết quả · ' + e(detail[3]) + '</span>' : '') : '') +
      (detail?.[4] ? '<br><span class="badge ' + statusClass(detail[4]) + '">' + e(detail[4]) + '</span>' :
        '<br><span class="small">Xem bảng kết quả bên dưới và đối chiếu trong nhật ký khi có.</span>') +
      (stage ? ' <a href="' + href + '">Đối chiếu nhật ký GĐ' + e(stage) + '</a>' : '') + '</div><div class="spacer"></div>' : '';
    grid.innerHTML = empty('Đang lọc số đo');
    previous.disabled = next.disabled = true;
    const params = new URLSearchParams({stage, experiment, metric: selected, search: search.value.trim(), page, size: 30});
    try {
      const result = await get('metrics/rows?' + params, local);
      if (local.aborted || signal.aborted) return;
      if (result.chart.length > 1) {
        chart.innerHTML = '<details class="disclosure" open><summary>So sánh ' + e(pretty(selected).toLocaleLowerCase('vi')) +
          '</summary><div>' + bars(result.chart.map(row => ({...row, unit: unitLabels[row.unit] || row.unit,
            note: 'Trung bình ' + row.n + ' số đo trong bộ lọc'})), 4) + '</div>' +
          '<p class="card-foot">Trung bình các dòng cùng phương án và nhãn. Mở ghi chú để xem phạm vi từng phép đo.</p></details><div class="spacer"></div>';
      }
      grid.innerHTML = result.rows.length
        ? table(['GĐ', 'Thí nghiệm / chỉ số', 'Phương án / nhãn', 'Giá trị', 'Lần chạy'], result.rows.map(row => [
          '<a href="#nhat-ky?stage=' + e(row.giai_doan) + '">' + e(row.giai_doan) + '</a>',
          '<b>' + e(pretty(row.chi_so)) + '</b><br><small class="muted">' + e(label(row.thi_nghiem, data.evidence)) + '</small>',
          e([row.phuong_an, row.nhan].filter(Boolean).join(' · ') || '—'),
          '<b>' + e(typeof row.gia_tri === 'number' ? number(row.gia_tri, 8) : row.gia_tri) + '</b> ' +
            '<span class="muted">' + e(unitLabels[row.don_vi] || row.don_vi) + '</span>',
          '<details><summary>' + e(timeLabel(row.thoi_diem)) + '</summary><small class="mono">' +
            e(row.lan_chay) + '</small><p>' + e(row.ghi_chu || 'Không có ghi chú cho dòng này.') + '</p></details>',
        ])) : empty('Không có số đo trong bộ lọc', experiment ? 'Các số đo sẽ hiện khi được ghi vào tệp nguồn.' : 'Thay bộ lọc để xem dữ liệu.');
      const pages = Math.max(1, Math.ceil(result.total / 30));
      pageLabel.textContent = number(result.total) + ' dòng · Trang ' + number(page) + '/' + number(pages);
      previous.disabled = page <= 1;
      next.disabled = page >= pages;
    } catch (error) { if (!local.aborted) grid.innerHTML = empty('Không lọc được số đo', error.message, 'error'); }
  }
  const firstPage = () => { page = 1; update(); };
  stageNode.addEventListener('change', () => { setFilters(stageNode.value); firstPage(); });
  expNode.addEventListener('change', () => { setFilters(stageNode.value, expNode.value); firstPage(); });
  metricNode.addEventListener('change', firstPage);
  search.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(firstPage, 180); });
  previous.addEventListener('click', () => { page--; update(); });
  next.addEventListener('click', () => { page++; update(); });
  main.querySelector('#shortcuts').addEventListener('click', event => {
    const button = event.target.closest('[data-test]');
    if (!button) return;
    setFilters(...button.dataset.test.split('/'));
    firstPage();
  });
  setFilters(query.get('stage') || '', query.get('experiment') || '', query.get('metric') || '');
  await update();
}

export async function journal(main, query, signal) {
  const docs = await get('journal', signal);
  if (signal.aborted) return;
  const match = docs.find(doc => doc.group + '/' + doc.name === query.get('doc'));
  const stage = query.get('stage');
  const byStage = stage ? docs.find(doc => doc.group === 'nhat-ky' && doc.name.startsWith(stage + '-')) : null;
  let group = match?.group || 'nhat-ky';
  let selected = match || byStage || (stage ? null : docs.findLast(doc => doc.group === group));
  let request;
  signal.addEventListener('abort', () => request?.abort(), {once: true});
  main.innerHTML = heading('Nhật ký', 'Theo dõi lựa chọn, số đo và kết quả qua từng giai đoạn') +
    '<div class="layout journal-layout"><aside class="card">' + cardHead('Tài liệu dự án') +
    segment('Loại tài liệu', [['nhat-ky', 'Nhật ký'], ['quyet-dinh', 'Quyết định']], group) +
    '<div class="journal-nav" id="journal-nav"></div></aside><article class="card" id="journal-document"></article></div>';
  const navigation = main.querySelector('#journal-nav');
  const documentHost = main.querySelector('#journal-document');
  function showNav() {
    const entries = docs.filter(doc => doc.group === group);
    navigation.innerHTML = entries.length ? entries.map(doc => '<button type="button" data-journal="' +
      e(doc.name) + '" aria-current="' + String(doc === selected) + '">' + e(doc.title) + '</button>').join('') :
      empty('Chưa có tài liệu');
  }
  async function showDocument(section = '') {
    request?.abort();
    if (!selected) {
      documentHost.innerHTML = empty(stage ? 'Chưa có nhật ký GĐ' + stage : 'Chưa có tài liệu');
      return;
    }
    request = new AbortController();
    const local = request.signal;
    const doc = selected;
    documentHost.innerHTML = empty('Đang đọc tài liệu');
    try {
      const body = await get('journal/' + doc.group + '/' + encodeURIComponent(doc.name), local);
      if (local.aborted || signal.aborted) return;
      const links = doc.sections.map((caption, index) =>
        '<button type="button" class="button" data-section="' + index + '">' + e(caption.replace(/^\([a-f]\)\s*/, '')) + '</button>').join('');
      documentHost.innerHTML = (links ? '<nav class="section-links" aria-label="Các mục tài liệu">' + links + '</nav>' : '') +
        '<div class="journal-body">' + markdown(body.markdown, doc.group) + '</div>';
      const jump = index => documentHost.querySelector('#journal-section-' + index)?.scrollIntoView({block: 'start'});
      documentHost.querySelector('.section-links')?.addEventListener('click', event => {
        const button = event.target.closest('[data-section]');
        if (button) jump(button.dataset.section);
      });
      if (section) {
        const index = doc.sections.findIndex(caption => caption.startsWith('(' + section + ')'));
        if (index >= 0) jump(index);
      }
    } catch (error) {
      if (!local.aborted) documentHost.innerHTML = empty('Không đọc được tài liệu', error.message, 'error');
    }
  }
  navigation.addEventListener('click', event => {
    const button = event.target.closest('[data-journal]');
    if (!button) return;
    selected = docs.find(doc => doc.group === group && doc.name === button.dataset.journal);
    showNav();
    showDocument();
  });
  wireSegment(main.querySelector('.segment'), value => {
    group = value;
    selected = docs.findLast(doc => doc.group === group);
    showNav();
    showDocument();
  });
  showNav();
  await showDocument(query.get('section') || '');
}
