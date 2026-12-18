import {empty, heading, icon} from './ui.js';
import {overview, coMap, trends, fire, ml, stream} from './science.js';
import {metrics, journal} from './system.js';
import {forecast} from './forecast.js';
import {initAssistant} from './tro_ly.js';

const pages = [
  ['tong-quan', 'Tổng quan', 'grid', overview, 'Quan trắc'],
  ['ban-do', 'Bản đồ CO', 'map', coMap],
  ['xu-huong', 'TP.HCM & xu hướng', 'trend', trends],
  ['diem-chay', 'CO & điểm cháy', 'fire', fire],
  ['phan-tich', 'Phân tích & ML', 'nodes', ml],
  ['streaming', 'Gần thời gian thực', 'stream', stream, 'Vận hành'],
  ['du-bao', 'Dự báo', 'calendar', forecast],
  ['he-thong', 'Hệ thống Big Data', 'stack', metrics],
  ['nhat-ky', 'Nhật ký', 'book', journal],
];
const main = document.querySelector('main');
const themeButton = document.querySelector('#theme');
const menuButton = document.querySelector('#menu');
const sidebar = document.querySelector('#sidebar');
const shade = document.querySelector('#shade');
const nav = document.querySelector('#nav');
const mobile = window.matchMedia('(max-width: 720px)');
const systemTheme = window.matchMedia('(prefers-color-scheme: dark)');
const themeKey = 'co-theme-choice';
let themeChoice = localStorage.getItem(themeKey);

nav.innerHTML = pages.map(([route, label, symbol, , group]) => (group ? '<p class="nav-group">' + group + '</p>' : '') +
  '<a class="nav-link" href="#' + route + '">' + icon(symbol, 17) + '<span>' + label + '</span></a>').join('');

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const next = theme === 'dark' ? 'sáng' : 'tối';
  themeButton.title = 'Chuyển sang giao diện ' + next;
  themeButton.setAttribute('aria-label', themeButton.title);
  themeButton.innerHTML = icon(theme === 'dark' ? 'sun' : 'moon', 17);
  window.dispatchEvent(new Event('co-theme'));
}
if (themeChoice !== 'dark' && themeChoice !== 'light') themeChoice = null;
setTheme(themeChoice || (systemTheme.matches ? 'dark' : 'light'));
systemTheme.addEventListener('change', event => {
  if (!themeChoice) setTheme(event.matches ? 'dark' : 'light');
});
themeButton.addEventListener('click', () => {
  themeChoice = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  localStorage.setItem(themeKey, themeChoice);
  setTheme(themeChoice);
});

function menu(open) {
  open = open && mobile.matches;
  sidebar.classList.toggle('open', open);
  sidebar.inert = mobile.matches && !open;
  shade.hidden = !open;
  menuButton.setAttribute('aria-expanded', String(open));
  menuButton.setAttribute('aria-label', open ? 'Đóng điều hướng' : 'Mở điều hướng');
}
menuButton.innerHTML = icon('menu');
menuButton.addEventListener('click', () => menu(!sidebar.classList.contains('open')));
shade.addEventListener('click', () => { menu(false); menuButton.focus(); });
mobile.addEventListener('change', () => menu(false));
document.querySelector('.skip').addEventListener('click', event => {
  event.preventDefault();
  main.focus();
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && sidebar.classList.contains('open')) { menu(false); menuButton.focus(); }
});

let current;
async function render(focus = false) {
  current?.abort();
  current = new AbortController();
  const {signal} = current;
  const [route, query] = location.hash.slice(1).split('?');
  const page = pages.find(entry => entry[0] === route) || pages[0];
  const [, title, , show] = page;
  for (const item of nav.querySelectorAll('a')) {
    if (item.getAttribute('href') === '#' + page[0]) item.setAttribute('aria-current', 'page');
    else item.removeAttribute('aria-current');
  }
  document.querySelector('#crumb').textContent = title;
  document.title = title + ' · Cột CO Việt Nam';
  menu(false);
  window.scrollTo(0, 0);
  main.innerHTML = heading(title) + empty('Đang tải dữ liệu', '', 'loading');
  if (focus) main.focus({preventScroll: true});
  try {
    await show(main, new URLSearchParams(query), signal);
  } catch (error) {
    if (signal.aborted) return;
    main.innerHTML = heading(title) + empty('Không mở được dữ liệu', error.message, 'error') +
      '<button type="button" class="button spacer" id="retry">Thử lại</button>';
    main.querySelector('#retry').addEventListener('click', () => render(true));
  }
}

nav.addEventListener('click', event => {
  const link = event.target.closest('a');
  if (link && link.getAttribute('href') === location.hash) menu(false);
});
window.addEventListener('hashchange', () => render(true));
render();
initAssistant();
