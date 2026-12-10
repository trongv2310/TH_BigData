import {bars} from './charts.js';
import {markdown} from './markdown.js';
import {cardHead, empty, escapeHtml as e, get, heading, icon, number, pretty, segment, table, timeLabel, wireSegment} from './ui.js';

const priorities = [
  ['03', 'tong_ket_luu_tru', 'dung_luong', 'Dung lượng'],
  ['03', 'dinh_dang', 'thoi_gian_q2', 'Định dạng & nén'],
  ['03', 'phan_vung', 'thoi_gian_loc_1_ngay', 'Phân vùng'],
  ['03', 'nhan_ban', 'dung_luong_that', 'Nhân bản HDFS'],
  ['04', 'shuffle_partitions', 'thoi_gian_job', 'Phân vùng & AQE'],
  ['04', 'so_executor', 'thoi_gian_job', 'Số executor'],
  ['06', 'stream', 'do_tre_tb', 'Kafka & Spark'],
  ['06', 'chay_lai_toan_bo', 'thoi_gian_buoc', 'Chạy lại pipeline'],
];
const unitLabels = {'dong': 'dòng', 'file': 'tệp', 'diem anh': 'điểm ảnh', 'diem chay': 'điểm cháy',
  'ngay': 'ngày', 'o': 'ô', 'mol/m2': 'mol/m²', 'ban ghi': 'bản ghi', 'ban ghi/s': 'bản ghi/s',
  'canh bao': 'cảnh báo', 'o-ngay': 'ô–ngày', 'o-thang': 'ô–tháng', 'cum': 'cụm'};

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
const option = (value, label, tip = '') => '<option value="' + e(value) + '"' +
  (tip ? ' title="' + e(tip) + '"' : '') + '>' + e(label) + '</option>';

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

function glossary(terms, key) {
  if (!key) return ['—', ''];
  return terms[key] || [pretty(key), 'Mã gốc trong số đo: ' + key];
}

function term(terms, key) {
  const [name, tip] = glossary(terms, key);
  return tip ? '<abbr class="metric-term" title="' + e(tip) + '" tabindex="0" aria-label="' + e(name + '. ' + tip) +
    '">' + e(name) + '</abbr>' : e(name);
}

function scope(terms, key) {
  return Object.hasOwn(terms, key) ? term(terms, key) : e(key);
}

function dataFlow(items) {
  const show = (measure, digits) => {
    if (!measure) return '<span class="muted" title="Chưa có số đo">—</span>';
    return '<span title="' + e(measure.source) + '">' + number(measure.value, digits) + ' ' +
      e(unitLabels[measure.unit] || measure.unit) + '</span>';
  };
  return '<ol class="flow-list">' +
    items.map(item => '<li><div><h3>' + e(item.title) + '</h3><p>' + e(item.detail) + '</p></div>' +
      '<strong>' + show(item.volume, 1) + '</strong><small>' + show(item.count, 0) + '</small></li>').join('') + '</ol>';
}

function pager(name, label) {
  return '<div class="pagination" id="' + name + '-pager" hidden><span class="small muted" data-page-label></span>' +
    '<div><button class="button" type="button" data-prev aria-label="' + label + ' trước">Trước</button>' +
    '<button class="button" type="button" data-next aria-label="' + label + ' sau">Sau</button></div></div>';
}

export async function metrics(main, query, signal) {
  const [data, project] = await Promise.all([get('metrics/catalog', signal), get('overview', signal)]);
  if (signal.aborted) return;
  const metricTerms = data.metric_terms;
  const optionTerms = data.option_terms;
  main.innerHTML = heading('Hệ thống Big Data', 'Lưu trữ, xử lý phân tán và toàn bộ số đo của đồ án',
    '<span class="time-chip">' + icon('stack', 15) + ' ' + number(data.count) + ' số đo</span>') +
    '<div class="stack"><section class="card">' + cardHead('5V của dữ liệu') + fiveV(project.kpi) + '</section>' +
    '<section class="card">' + cardHead('Dòng chảy dữ liệu') + dataFlow(data.flow) + '</section>' +
    (Number.isFinite(data.rerun_seconds) ? '<section class="card">' + cardHead('Chạy lại pipeline', 'Từ khởi động cụm đến kiểm tra số dòng',
      '<a class="button" href="#he-thong?stage=06&experiment=chay_lai_toan_bo&metric=thoi_gian_buoc">Thời gian từng bước</a>') +
      '<p class="result-badge">' + number(data.rerun_seconds / 60, 1) + ' phút</p>' +
      (data.rerun_figure ? '<details class="disclosure"><summary>Xem hình thời gian theo bước</summary><div><img class="img-frame" loading="lazy" src="' +
        e(data.rerun_figure) + '" alt="Biểu đồ thời gian từng bước khi chạy lại pipeline"></div></details>' : '') + '</section>' : '') +
    '<section class="card">' + cardHead('Thí nghiệm và số đo', '', '<a class="button" href="#nhat-ky">Mở nhật ký</a>') +
    '<div class="tile-list" id="shortcuts">' + priorities.map(([stage, experiment, metric, title]) =>
      '<button type="button" class="button" data-test="' + stage + '/' + experiment + '/' + metric + '">' + title + '</button>').join('') +
    '</div><div class="controls"><label class="field"><span>Giai đoạn</span><select id="stage-filter"></select></label>' +
    '<label class="field"><span>Thí nghiệm</span><select id="experiment-filter"></select></label>' +
    '<label class="field"><span>Chỉ số</span><select id="metric-filter"></select></label>' +
    '<label class="field wide"><span>Tìm số đo</span><input id="metric-search" type="search" maxlength="150" placeholder="Ví dụ · Parquet + zstd"></label></div>' +
    '<div id="metric-grid" aria-live="polite"></div>' + pager('summary', 'Trang tổng hợp') +
    '<div id="metric-chart"></div><div id="metric-context"></div>' +
    '<details class="disclosure" id="raw-details"><summary>Xem từng lần đo</summary><div id="raw-grid" aria-live="polite"></div>' +
    pager('raw', 'Trang từng lần đo') + '</details></section></div>';

  const stageNode = main.querySelector('#stage-filter');
  const expNode = main.querySelector('#experiment-filter');
  const metricNode = main.querySelector('#metric-filter');
  const search = main.querySelector('#metric-search');
  const context = main.querySelector('#metric-context');
  const chart = main.querySelector('#metric-chart');
  const rawDetails = main.querySelector('#raw-details');
  const views = {
    summary: {node: main.querySelector('#metric-grid'), pager: main.querySelector('#summary-pager'), page: 1, size: 8},
    raw: {node: main.querySelector('#raw-grid'), pager: main.querySelector('#raw-pager'), page: 1, size: 15},
  };
  let timer;
  signal.addEventListener('abort', () => {
    for (const view of Object.values(views)) view.request?.abort();
    clearTimeout(timer);
  }, {once: true});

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
    metricNode.innerHTML = option('', 'Tất cả chỉ số') + choices.map(key => [key, ...glossary(metricTerms, key)])
      .sort((a, b) => a[1].localeCompare(b[1], 'vi')).map(([key, name, tip]) => option(key, name, tip)).join('');
    metricNode.value = metric;
  }

  function showEvidence(stage, experiment) {
    if (!experiment) { context.innerHTML = ''; return; }
    const detail = data.evidence[experiment];
    context.innerHTML = '<details class="disclosure"><summary>Đối chiếu thí nghiệm</summary><div class="note"><b>' +
      e(label(experiment, data.evidence)) + '</b>' + (detail?.[1] ? '<br>' + e(detail[1]) : '') +
      (detail?.[2] ? '<br><span>Kỳ vọng · ' + e(detail[2]) + '</span>' : '') +
      (detail?.[3] ? '<br><span>Kết quả · ' + e(detail[3]) + '</span>' : '') +
      (detail?.[4] ? '<br><span class="badge ' + statusClass(detail[4]) + '">' + e(detail[4]) + '</span>' : '') +
      (stage ? ' <a href="#nhat-ky?stage=' + e(stage) + '&section=e">Nhật ký GĐ' + e(stage) + '</a>' : '') + '</div></details>';
  }

  function showChart(rows, selected) {
    chart.innerHTML = rows.length > 1 ? '<details class="disclosure"><summary>Biểu đồ so sánh</summary><div>' +
      '<p class="series-legend">' + term(metricTerms, selected) + '</p>' +
      bars(rows.map(row => ({
        name: [row.phuong_an && glossary(optionTerms, row.phuong_an)[0],
          row.nhan && (optionTerms[row.nhan]?.[0] || row.nhan)].filter(Boolean).join(' · '),
        unit: unitLabels[row.don_vi] || row.don_vi, value: row.mean,
        note: 'Trung bình ' + row.count + ' lượt đo',
      })), 4) + '</div></details>' : '';
  }

  function cells(row, stage, experiment, metric) {
    const optionLabel = row.phuong_an ? term(optionTerms, row.phuong_an) : '';
    const sampleLabel = row.nhan ? scope(optionTerms, row.nhan) : '';
    return [
      ...(stage ? [] : ['<a href="#nhat-ky?stage=' + e(row.giai_doan) + '">' + e(row.giai_doan) + '</a>']),
      ...(metric && experiment ? [] : ['<b>' + term(metricTerms, row.chi_so) + '</b>' + (experiment ? '' :
        '<br><small class="muted">' + e(label(row.thi_nghiem, data.evidence)) + '</small>')]),
      optionLabel && sampleLabel ? optionLabel + '<br><small class="muted">' + sampleLabel + '</small>' :
        optionLabel || sampleLabel || '—',
    ];
  }

  const display = value => e(typeof value === 'number' ? number(value, 8) : value ?? '—');
  const displayMean = row => row.mean === null ? display(row.latest) :
    '<span title="' + display(row.mean) + '">' + number(row.mean, Math.abs(row.mean) < .001 ? 8 : 4) + '</span>';

  async function update(name) {
    const view = views[name];
    const summary = name === 'summary';
    view.request?.abort();
    view.request = new AbortController();
    const local = view.request.signal;
    const stage = stageNode.value;
    const experiment = expNode.value;
    const metric = metricNode.value;
    metricNode.title = glossary(metricTerms, metric)[1];
    if (summary) showEvidence(stage, experiment);
    view.node.innerHTML = empty('Đang lọc số đo');
    view.pager.hidden = true;
    const params = new URLSearchParams({stage, experiment, metric, search: search.value.trim(), page: view.page, size: view.size, view: name});
    try {
      const result = await get('metrics/rows?' + params, local);
      if (local.aborted || signal.aborted) return;
      if (summary) showChart(result.chart, metric);
      const valueHeaders = summary ? ['Trung bình', 'Min–max', 'Lượt đo'] : ['Giá trị', 'Lần chạy'];
      const headers = [...(stage ? [] : ['GĐ']), ...(metric && experiment ? [] : ['Chỉ số']),
        'Phương án / nhãn', ...valueHeaders];
      view.node.innerHTML = result.rows.length
        ? table(headers, result.rows.map(row => {
          const unit = ' <small class="muted">' + e(unitLabels[row.don_vi] || row.don_vi) + '</small>';
          if (summary) return [...cells(row, stage, experiment, metric),
            '<b>' + displayMean(row) + '</b>' + unit,
            row.minimum === null ? '—' : row.minimum === row.maximum ? display(row.minimum) :
              display(row.minimum) + ' – ' + display(row.maximum),
            number(row.count)];
          return [...cells(row, stage, experiment, metric), '<b>' + display(row.gia_tri) + '</b>' + unit,
            '<details><summary>' + e(timeLabel(row.thoi_diem)) + '</summary><small class="mono">' +
            e(row.lan_chay) + '</small><p>' + e(row.ghi_chu || 'Không có ghi chú cho dòng này.') + '</p></details>'];
        }))
        : empty('Không có số đo trong bộ lọc', experiment ? 'Các số đo sẽ hiện khi được ghi vào tệp nguồn.' : 'Thay bộ lọc để xem dữ liệu.');
      const pages = Math.max(1, Math.ceil(result.total / view.size));
      view.pager.hidden = !result.total;
      view.pager.querySelector('[data-page-label]').textContent = summary
        ? number(result.total) + ' nhóm · ' + number(result.measurements) + ' lượt đo · ' + view.page + '/' + pages
        : number(result.total) + ' lượt đo · ' + view.page + '/' + pages;
      view.pager.querySelector('[data-prev]').disabled = view.page <= 1;
      view.pager.querySelector('[data-next]').disabled = view.page >= pages;
    } catch (error) {
      if (!local.aborted) view.node.innerHTML = empty('Không lọc được số đo', error.message, 'error');
    }
  }

  function firstPage() {
    clearTimeout(timer);
    chart.innerHTML = '';
    views.summary.page = views.raw.page = 1;
    update('summary');
    if (rawDetails.open) update('raw');
  }
  for (const [name, view] of Object.entries(views)) {
    view.pager.addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button) return;
      view.page += button.hasAttribute('data-next') ? 1 : -1;
      update(name);
    });
  }
  rawDetails.addEventListener('toggle', () => {
    if (rawDetails.open) update('raw');
    else views.raw.request?.abort();
  });
  stageNode.addEventListener('change', () => { setFilters(stageNode.value); firstPage(); });
  expNode.addEventListener('change', () => { setFilters(stageNode.value, expNode.value); firstPage(); });
  metricNode.addEventListener('change', firstPage);
  search.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(firstPage, 180); });
  main.querySelector('#shortcuts').addEventListener('click', event => {
    const button = event.target.closest('[data-test]');
    if (!button) return;
    setFilters(...button.dataset.test.split('/'));
    firstPage();
  });
  setFilters(query.get('stage') || '', query.get('experiment') || '', query.get('metric') || '');
  await update('summary');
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
    '<div class="journal-nav" id="journal-nav"></div></aside><article class="card" id="journal-document"></article></div>' +
    '<dialog class="journal-lightbox" aria-label="Ảnh nhật ký"><form method="dialog"><button type="submit" class="button" autofocus>Đóng ảnh</button></form>' +
    '<figure><img alt=""><figcaption></figcaption></figure></dialog>';
  const navigation = main.querySelector('#journal-nav');
  const documentHost = main.querySelector('#journal-document');
  const lightbox = main.querySelector('.journal-lightbox');
  documentHost.addEventListener('click', event => {
    const preview = event.target.closest('.journal-image')?.querySelector('img');
    if (!preview) return;
    const enlarged = lightbox.querySelector('img');
    enlarged.src = preview.currentSrc || preview.src;
    enlarged.alt = preview.alt;
    lightbox.querySelector('figcaption').textContent = preview.alt;
    lightbox.showModal();
  });
  lightbox.addEventListener('click', event => {
    if (event.target === lightbox) lightbox.close();
  });
  signal.addEventListener('abort', () => { if (lightbox.open) lightbox.close(); }, {once: true});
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
