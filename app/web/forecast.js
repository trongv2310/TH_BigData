import {lineChart, skillChart} from './charts.js';
import {attachMap, getBoundary, legend, mapMarkup} from './map.js';
import {cardHead, dateLabel, empty, escapeHtml as e, get, heading, kpi, number, segment, table, timeLabel, wireSegment} from './ui.js';

const horizonName = h => Number(h) === 1 ? 'Ngày mai' : '+' + h + ' ngày';
const regions = ['Cả nước', 'Hà Nội', 'TP.HCM', 'Tây Bắc', 'ĐBSCL'];
const methods = {
  hgb: 'mô hình', giu_co_gan_nhat: 'giữ CO gần nhất', khi_hau_o_thang: 'khí hậu ô–tháng',
  tron_khi_hau_do_lech: 'khí hậu + độ lệch hôm nay',
};
const pct = value => (value > 0 ? '−' : '+') + number(Math.abs(value), 1) + '%';

export async function forecast(main, query, signal) {
  const [data, boundary] = await Promise.all([get('forecast', signal), getBoundary()]);
  if (signal.aborted) return;
  // chỉ các tầm đạt tiêu chí chọn tầm (huan_luyen.py); một tầm thì bỏ nút chọn
  const horizons = (data.choice?.horizons || data.tests.map(test => test.h)).map(h => [String(h), horizonName(h)]);
  let horizon = horizons.some(([key]) => key === query.get('tam')) ? query.get('tam') : '1';
  let region = regions.includes(query.get('vung')) ? query.get('vung') : 'Cả nước';
  const run = data.run;
  main.innerHTML = heading('Dự báo cột CO', run ? 'Mốc ' + dateLabel(run.ngay_moc) + ' · chạy ' + timeLabel(run.chay_luc)
    : 'Chưa chạy dự báo trên dữ liệu thật', !run ? '' : horizons.length > 1 ? segment('Tầm dự báo', horizons, horizon)
    : '<span class="badge done">' + e(horizons[0]?.[1] || 'Ngày mai') + '</span>') + '<div id="forecast-body"></div>';
  const host = main.querySelector('#forecast-body');
  if (!run) {
    host.innerHTML = empty('Chưa có dự báo', 'Chạy: py -3.13 pipeline/du_bao/chay_nrt.py (cần dữ liệu thật từ demo_stream.sh bat_that)');
    return;
  }
  let map;
  let request;
  signal.addEventListener('abort', () => request?.abort(), {once: true});

  function paint() {
    const item = run.horizons.find(entry => String(entry.h) === horizon);
    const test = data.tests.find(entry => String(entry.h) === horizon);
    const latestDay = data.observed.at(-1);
    const national = item.vung['Cả nước'].co_tb;
    const measured = latestDay?.['Cả nước']?.co_tb;
    const measuredDays = run.nguon.co.ngay_co_so_do || [];
    const stale = measuredDays.includes(run.ngay_moc) ? null : measuredDays.at(-1);
    const method = item.phuong_phap === 'hgb' ? 'Mô hình HistGradientBoosting' : 'Mốc ' + (methods[item.phuong_phap] || item.phuong_phap) + ' (mô hình không hơn mốc)';
    host.innerHTML = '<div class="kpi-grid four">' +
      kpi('Ngày dự báo', dateLabel(item.ngay_dich), 'Tầm ' + item.h + ' ngày sau mốc', 'calendar') +
      kpi('Ô vượt P95', number(item.so_o_vuot_p95), 'trên ' + number(item.so_o_du_bao) + ' ô đất liền VN', 'stream') +
      kpi('Cả nước (dự báo)', number(national, 4), measured != null ? 'mol/m² · đo ' + dateLabel(latestDay.day) + ': ' + number(measured, 4) : 'mol/m²', 'trend') +
      kpi('Sai số test 2025', test ? number(test.model.rmse, 4) : '—', test ? 'RMSE · ' + pct(test.improvement_pct) + ' so với mốc tốt nhất' : 'Chưa đánh giá', 'nodes') +
      '</div>' +
      '<div class="layout"><section class="card flush">' +
      cardHead('Cột CO dự báo ' + dateLabel(item.ngay_dich), method + ' · lưới 0,1°') +
      '<div id="forecast-map">' + mapMarkup('compact') + '</div>' +
      '<div class="map-footer">' + legend() + '<span class="small muted"><span class="mark-key"></span> Ô dự báo vượt P95 ô–tháng</span></div></section>' +
      '<div class="stack"><section class="card">' + cardHead('Độ tin cậy theo tầm', 'Test cả năm 2025, RMSE mol/m², ô–ngày') +
      reliability(data.tests, horizon) +
      '<p class="card-foot">Lúc test, thời tiết là số đo; chạy thật dùng dự báo nên sai số thật có thể lớn hơn một chút.' +
      (test?.p95 ? ' Mô hình hay kéo về mức trung bình: trên test chỉ bắt được ' + number(test.p95.bat_duoc, 1) + '% ô–ngày thật sự vượt P95, nên xem bản đồ vượt ngưỡng như tín hiệu tham khảo.' : '') +
      '</p></section>' + why(data.choice) + '</div></div>' +
      '<section class="card spacer">' + cardHead('Theo vùng: đo thật rồi dự báo', 'Trung bình ô đất liền VN · mol/m²',
        '<label class="field"><span>Vùng</span><select id="forecast-region">' +
        regions.map(name => '<option' + (name === region ? ' selected' : '') + '>' + e(name) + '</option>').join('') + '</select></label>') +
      '<div id="du-bao-chart"></div><p class="card-foot">' + (stale ? 'Ngày mốc ' + dateLabel(run.ngay_moc) + ' chưa có lượt bay: dự báo dùng CO đo ' +
        dateLabel(stale) + '. ' : '') + 'Đo thật: Sentinel-5P NRTI, trung bình các ô có số đo. Dự báo: trung bình mọi ô đất liền của vùng.</p></section>' +
      '<section class="card spacer">' + cardHead('Dự báo so với thực tế', 'Chỉ tính ô có số đo của ngày đích') + checks(data, run) + '</section>' +
      '<p class="card-foot spacer">Nguồn: CO quỹ đạo ' + e((run.nguon.co.quy_dao || []).join(', ') || '—') +
      ' · FIRMS 24 giờ ' + number(run.nguon.chay.so_diem_vn) + ' điểm trong VN' +
      ' · thời tiết dự báo Open-Meteo lấy lúc ' + e(timeLabel(run.nguon.thoi_tiet.lay_luc)) + ' · đã chạy ' + number(data.runs) + ' lần, lưu cả các lần cũ.</p>';
    host.querySelector('#forecast-region').addEventListener('change', event => {
      region = event.target.value;
      history.replaceState(null, '', '#du-bao?tam=' + horizon + '&vung=' + encodeURIComponent(region));
      chart();
    });
    const skill = host.querySelector('#forecast-skill');
    if (skill) skillChart(skill, data.choice.by_h, data.choice.acc_threshold);
    map = attachMap(host.querySelector('#forecast-map'), boundary);
    window.addEventListener('co-theme', map.render, {signal});
    signal.addEventListener('abort', map.destroy, {once: true});
    loadMap();
    chart();
  }

  function chart() {
    // trục ngày liên tục từ ngày đo thật đầu tiên tới ngày dự báo cuối (ngày không có lượt bay để trống)
    const first = data.observed[0]?.day || run.ngay_moc;
    const last = run.horizons.at(-1).ngay_dich;
    const dates = [];
    for (let t = Date.parse(first + 'T00:00:00Z'); t <= Date.parse(last + 'T00:00:00Z'); t += 864e5) dates.push(new Date(t).toISOString().slice(0, 10));
    const measured = dates.map(day => data.observed.find(row => row.day === day)?.[region]?.co_tb ?? null);
    const predicted = dates.map(day => run.horizons.find(entry => entry.ngay_dich === day)?.vung[region]?.co_tb ?? null);
    // nối đường dự báo từ ngày đo gần nhất không muộn hơn ngày mốc
    let anchor = -1;
    dates.forEach((day, i) => { if (day <= run.ngay_moc && measured[i] != null) anchor = i; });
    if (anchor >= 0 && predicted[anchor] == null) predicted[anchor] = measured[anchor];
    lineChart(host.querySelector('#du-bao-chart'), dates, [
      {name: 'Đo thật', values: measured}, {name: 'Dự báo', values: predicted},
    ], {compact: true, digits: 4, dots: true, title: 'Cột CO ' + region + ': đo thật và dự báo'});
  }

  async function loadMap() {
    request?.abort();
    request = new AbortController();
    try {
      const slice = await get('forecast/map?h=' + horizon, request.signal);
      if (!request.signal.aborted) map.set(slice);
    } catch (error) {
      if (!request.signal.aborted) host.querySelector('#forecast-map').insertAdjacentHTML('beforeend', empty('Không đọc được bản đồ', error.message, 'error'));
    }
  }

  if (horizons.length > 1) wireSegment(main.querySelector('.page-head .segment'), value => {
    horizon = value;
    history.replaceState(null, '', '#du-bao?tam=' + horizon + '&vung=' + encodeURIComponent(region));
    paint();
  });
  paint();
}

function reliability(tests, current) {
  if (!tests.length) return empty('Chưa có số đánh giá', 'Chạy: py -3.13 pipeline/du_bao/huan_luyen.py');
  return table(['Tầm', 'Mô hình', 'Mốc tốt nhất', 'So với mốc'], tests.map(test => [
    (String(test.h) === current ? '<b>' : '') + e(horizonName(test.h)) + (String(test.h) === current ? '</b>' : ''),
    e(number(test.model.rmse, 5)) + '<br><small class="muted">R² ' + e(number(test.model.r2, 2)) + '</small>',
    e(number(test.baseline.rmse, 5)) + '<br><small class="muted">' + e(methods[test.best_baseline] || test.best_baseline) + '</small>',
    '<span class="badge ' + (test.improvement_pct > 0 ? 'done' : 'bad') + '">' + e(pct(test.improvement_pct)) + '</span>',
  ]));
}

function why(choice) {
  if (!choice) return '';
  const first = choice.by_h.find(row => !row.passed);
  const days = choice.N === 1 ? '1 ngày' : choice.N + ' ngày';
  return '<section class="card">' + cardHead('Vì sao ' + days, 'ACC độ lệch so với khí hậu, test 2025') + '<div id="forecast-skill"></div>' +
    '<p class="card-foot">Chỉ giữ tầm có ACC ≥ ' + number(choice.acc_threshold, 1) + ' và chắc chắn hơn mốc tốt nhất (cận dưới khoảng tin cậy 95% của SS > 0).' +
    (first ? ' Từ ' + e(horizonName(first.h).toLowerCase()) + ' ACC còn ' + number(first.acc, 2) + ', dưới ngưỡng.' : '') + '</p></section>';
}

function checks(data, run) {
  if (!data.checks.length) {
    const next = run.horizons[0];
    return empty('Chưa có ngày nào vừa được dự báo vừa có số đo',
      'Dự báo cho ' + dateLabel(next.ngay_dich) + ' so được sau lượt bay khoảng 14:00 ngày đó.');
  }
  return table(['Ngày đích', 'Tầm', 'Phát lúc', 'Số ô', 'RMSE dự báo', 'RMSE giữ CO gần nhất', 'Cả nước dự báo / đo'], data.checks.slice(0, 12).map(row => {
    const all = row.vung['Cả nước'];
    return [e(dateLabel(row.ngay_dich)), e(row.h + ' ngày'), e(timeLabel(row.chay_luc)), e(number(row.so_o)),
      '<b>' + e(number(row.rmse, 5)) + '</b>', e(number(row.rmse_giu_co_gan_nhat, 5)),
      all ? e(number(all.du_bao, 4) + ' / ' + number(all.thuc_te, 4)) : '—'];
  }));
}

