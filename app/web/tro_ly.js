import {markdown} from './markdown.js';
import {escapeHtml as e, icon, number} from './ui.js';

// vài câu gợi ý theo màn (khoá là route trong app.js)
const hints = {
  'tong-quan': ['Cột CO là gì, khác nồng độ mặt đất thế nào?', 'Dữ liệu đi qua hệ thống ra sao?'],
  'ban-do': ['Ô 0,1° là gì?', 'Vì sao có ô trống trên bản đồ?'],
  'xu-huong': ['Vì sao CO tăng vào mùa khô?', 'Cột CO trung bình được tính thế nào?'],
  'diem-chay': ['Tương quan có trễ là gì?', 'FRP là gì?'],
  'phan-tich': ['P95 ô–tháng là gì?', 'K-Means ở đây dùng làm gì?', 'RMSE là gì?'],
  'streaming': ['Kafka làm gì trong hệ thống này?', 'Vì sao gọi là gần thực?', 'Trễ NASA và trễ hệ thống khác gì?'],
  'du-bao': ['ACC là gì?', 'Vì sao chỉ dự báo 1 ngày?', 'Mốc "giữ CO gần nhất" là gì?'],
  'he-thong': ['HDFS là gì?', 'Vì sao lưu Parquet mà không lưu CSV?', 'YARN và Spark khác gì?'],
  'nhat-ky': ['Đồ án đã làm tới đâu?', 'QD là gì?'],
};
const models = [['haiku', 'Haiku'], ['sonnet', 'Sonnet']];
const modelKey = 'co-tro-ly-model';
const store = {
  get: key => { try { return localStorage.getItem(key); } catch { return null; } },
  set: (key, value) => { try { localStorage.setItem(key, value); } catch { /* chế độ riêng tư */ } },
};

let model = models.some(([key]) => key === store.get(modelKey)) ? store.get(modelKey) : 'haiku';
let messages = [];
let item = null;
let running = null;
let status = null;
let root;
let fab;

const route = () => location.hash.slice(1).split('?')[0] || 'tong-quan';
const screenTitle = () => document.querySelector('#crumb')?.textContent || '';
const clip = (text, limit) => {
  const tidy = String(text || '').replace(/[ \t]+/g, ' ').replace(/\n\s*\n+/g, '\n').trim();
  return tidy.length > limit ? tidy.slice(0, limit) + ' …' : tidy;
};

// innerText giữ xuống dòng giữa các ô bảng; bỏ chữ của nút (?, chọn tầm…) bằng cách tạm ẩn chúng
function textOf(node) {
  const hidden = [...node.querySelectorAll('button, select')].filter(child => !child.hidden);
  hidden.forEach(child => { child.hidden = true; });
  const text = node.innerText;
  hidden.forEach(child => { child.hidden = false; });
  return text;
}

/** Chữ và số của một thẻ hoặc ô KPI, bỏ nút và canvas. */
export function itemOf(node) {
  const copy = node.cloneNode(true);
  copy.querySelectorAll('button, canvas, svg, select, script').forEach(child => child.remove());
  const title = clip(copy.querySelector('h2, .kpi-name')?.textContent, 160) || 'Mục đang xem';
  return {title, text: clip(node.innerText ? textOf(node) : copy.textContent, 1500)};
}

// khi không chọn thẻ: gửi đầu trang và các ô KPI của màn để câu trả lời gắn với số đang hiện
function screenContext() {
  const main = document.querySelector('main');
  if (!main) return null;
  const parts = [main.querySelector('.page-head'), ...main.querySelectorAll('.kpi')].filter(Boolean)
    .map(node => itemOf(node).text);
  return parts.length ? {title: 'Toàn màn ' + screenTitle(), text: clip(parts.join('\n'), 1200)} : null;
}

function build() {
  fab = document.createElement('button');
  fab.type = 'button';
  fab.className = 'ask-fab';
  fab.innerHTML = icon('chat', 18) + '<span>Hỏi</span>';
  fab.setAttribute('aria-controls', 'assistant');
  fab.setAttribute('aria-expanded', 'false');
  root = document.createElement('aside');
  root.className = 'assistant';
  root.id = 'assistant';
  root.hidden = true;
  root.setAttribute('aria-label', 'Trợ lý hỏi đáp');
  root.innerHTML = '<header class="assistant-head"><div><h2>Trợ lý</h2><p id="assistant-screen"></p></div>' +
    '<div class="segment" role="group" aria-label="Model">' + models.map(([key, label]) =>
      '<button type="button" data-model="' + key + '" aria-pressed="' + String(key === model) + '">' + label + '</button>').join('') + '</div>' +
    '<button type="button" class="icon-button" data-act="clear" title="Xoá cuộc trò chuyện" aria-label="Xoá cuộc trò chuyện">' + icon('trash', 16) + '</button>' +
    '<button type="button" class="icon-button" data-act="close" title="Đóng" aria-label="Đóng trợ lý">' + icon('close', 16) + '</button></header>' +
    '<div class="assistant-log" aria-live="polite"></div>' +
    '<form class="assistant-form"><div class="assistant-chip" hidden><span></span>' +
    '<button type="button" data-act="unpin" aria-label="Bỏ mục đang hỏi">' + icon('close', 13) + '</button></div>' +
    '<div class="assistant-input"><textarea rows="2" maxlength="1000" placeholder="Hỏi về số liệu hay thuật ngữ trên màn này…" aria-label="Câu hỏi"></textarea>' +
    '<button type="submit" class="ask-send" aria-label="Gửi">' + icon('send', 17) + '</button></div></form>';
  document.body.append(fab, root);
  fab.addEventListener('click', () => open());
  root.addEventListener('click', event => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.dataset.model && button.dataset.model !== model) {
      model = button.dataset.model;
      store.set(modelKey, model);
      root.querySelectorAll('[data-model]').forEach(node => node.setAttribute('aria-pressed', String(node === button)));
    }
    if (button.dataset.act === 'close') close();
    if (button.dataset.act === 'clear') { running?.abort(); messages = []; paint(); }
    if (button.dataset.act === 'unpin') { item = null; paintChip(); }
    if (button.dataset.hint) send(button.dataset.hint);
    if (button.classList.contains('ask-send') && running) { event.preventDefault(); running.abort(); }
  });
  const form = root.querySelector('form');
  const input = root.querySelector('textarea');
  form.addEventListener('submit', event => {
    event.preventDefault();
    if (!running) send(input.value);
  });
  input.addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); form.requestSubmit(); }
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && !root.hidden) close();
  });
  window.addEventListener('hashchange', () => { item = null; if (!root.hidden) paint(); });
}

export async function open(question = '', target = null) {
  if (!root) build();
  if (target) item = target;
  root.hidden = false;
  fab.hidden = true;
  fab.setAttribute('aria-expanded', 'true');
  paint();
  const input = root.querySelector('textarea');
  if (question) input.value = question;
  input.focus();
  if (!status) {
    status = await fetch('/api/tro-ly', {cache: 'no-store'}).then(response => response.json())
      .catch(() => ({bat: false, ly_do: 'Không hỏi được máy chủ của dashboard.'}));
    paint();
  }
}

function close() {
  root.hidden = true;
  fab.hidden = false;
  fab.setAttribute('aria-expanded', 'false');
  fab.focus();
}

function paintChip() {
  const chip = root.querySelector('.assistant-chip');
  chip.hidden = !item;
  chip.querySelector('span').textContent = item ? 'Đang hỏi về: ' + item.title : '';
}

function bubble(message) {
  if (message.role === 'user') return '<div class="chat-msg user">' + e(message.text) + '</div>';
  const body = message.text ? markdown(message.text, 'nhat-ky') : (message.error ? '' : '<p class="chat-wait">Đang nghĩ…</p>');
  const meta = message.meta ? '<small class="chat-meta">' + e(message.meta) + '</small>' : '';
  return '<div class="chat-msg bot">' + body + (message.error ? '<p class="chat-error">' + e(message.error) + '</p>' : '') + meta + '</div>';
}

function paint() {
  root.querySelector('#assistant-screen').textContent = 'Đang xem: ' + screenTitle();
  const log = root.querySelector('.assistant-log');
  const off = status && !status.bat;
  log.innerHTML = off ? '<div class="empty"><b>' + e(status.ly_do || 'Trợ lý chưa bật trên máy này.') + '</b>' +
      '<span>Dashboard vẫn dùng bình thường. Cách bật: docs/quyet-dinh/QD-013-tro-ly.md</span></div>'
    : messages.length ? messages.map(bubble).join('')
    : '<div class="assistant-intro"><p>Hỏi về một con số, một biểu đồ hay một thuật ngữ trên màn này. Bấm <b>?</b> ở góc một thẻ để hỏi riêng thẻ đó.</p>' +
      '<div class="assistant-hints">' + (hints[route()] || []).map(text => '<button type="button" class="badge" data-hint="' + e(text) + '">' + e(text) + '</button>').join('') + '</div></div>';
  log.scrollTop = log.scrollHeight;
  root.querySelector('textarea').disabled = Boolean(off);
  const sendButton = root.querySelector('.ask-send');
  sendButton.disabled = Boolean(off);
  sendButton.innerHTML = icon(running ? 'stop' : 'send', 17);
  sendButton.setAttribute('aria-label', running ? 'Dừng' : 'Gửi');
  sendButton.classList.toggle('stop', Boolean(running));
  paintChip();
}

function paintLast() {
  const log = root.querySelector('.assistant-log');
  const last = log.lastElementChild;
  const near = log.scrollHeight - log.scrollTop - log.clientHeight < 60;
  if (last) last.outerHTML = bubble(messages.at(-1));
  if (near) log.scrollTop = log.scrollHeight;
}

async function send(text) {
  const question = text.trim().slice(0, 1000);
  if (!question || running || (status && !status.bat)) return;
  const history = messages.filter(message => message.text && !message.error).slice(-6)
    .map(message => ({role: message.role, text: message.text.slice(0, 700)}));
  const answer = {role: 'bot', text: '', error: '', meta: ''};
  messages.push({role: 'user', text: question}, answer);
  root.querySelector('textarea').value = '';
  running = new AbortController();
  paint();
  const name = models.find(([key]) => key === model)[1];
  const started = performance.now();
  let first = 0;
  try {
    const response = await fetch('/api/tro-ly/hoi', {
      method: 'POST', signal: running.signal, headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question, model, screen: route(), screen_title: screenTitle(), item: item || screenContext(), history}),
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Trợ lý không trả lời.');
    }
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';
    for (;;) {
      const {value, done} = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, {stream: true});
      const chunks = buffer.split('\n\n');
      buffer = chunks.pop();
      for (const chunk of chunks) {
        if (!chunk.startsWith('data: ')) continue;
        const event = JSON.parse(chunk.slice(6));
        if (event.t === 'delta') {
          first = first || performance.now();
          answer.text += event.text;
        } else if (event.t === 'error') answer.error = event.message;
        paintLast();
      }
    }
  } catch (error) {
    answer.error = running.signal.aborted ? 'Đã dừng.' : error.message;
  }
  const seconds = value => number(value / 1000, 1) + ' s';
  answer.meta = name + (first ? ' · chữ đầu ' + seconds(first - started) : '') + ' · ' + seconds(performance.now() - started);
  running = null;
  paint();
}

export function initAssistant() {
  build();
  // nút "?" trên thẻ và ô KPI (ui.js) mở trợ lý với ngữ cảnh của đúng mục đó
  document.addEventListener('click', event => {
    const button = event.target.closest('.ask-item');
    if (!button) return;
    event.preventDefault();
    event.stopPropagation();
    const node = button.closest('.card, .kpi');
    if (node) open('Mục này nói gì?', itemOf(node));
  }, true);
}
