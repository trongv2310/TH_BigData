import {escapeHtml as e, table} from './ui.js';

const safeDoc = /^[\w .-]+\.md$/;
const safeImage = /^[\w .-]+\.(?:png|jpe?g|webp|gif)$/i;

/** Render the Markdown used in project journals. Raw HTML is inert. */
export function markdown(source, group) {
  const lines = source.replace(/\r/g, '').split('\n');
  const output = [];
  let paragraph = [];
  let section = 0;
  function flush() {
    if (paragraph.length) { output.push('<p>' + inline(paragraph.join(' '), group) + '</p>'); paragraph = []; }
  }
  for (let i = 0; i < lines.length;) {
    const line = lines[i];
    const heading = /^(#{1,6})\s+(.+)$/.exec(line);
    const item = /^(\s*)([-*+]|\d+\.)\s+(.+)$/.exec(line);
    if (!line.trim() || line.trim().startsWith('<!--')) { flush(); i++; continue; }
    if (line.startsWith('~~~') || line.startsWith(String.fromCharCode(96).repeat(3))) {
      flush();
      const fence = line.slice(0, 3);
      const code = [];
      for (i++; i < lines.length && !lines[i].startsWith(fence); i++) code.push(lines[i]);
      if (i < lines.length) i++;
      output.push('<pre><code>' + e(code.join('\n')) + '</code></pre>');
      continue;
    }
    if (heading) {
      flush();
      const level = Math.min(4, heading[1].length);
      const id = level === 2 ? ' id="journal-section-' + section++ + '"' : '';
      output.push('<h' + level + id + '>' + inline(heading[2], group) + '</h' + level + '>');
      i++;
      continue;
    }
    if (line.trim().startsWith('|') && /^\s*\|?[\s:|-]*-{2}/.test(lines[i + 1] || '')) {
      flush();
      const headers = cells(line);
      const rows = [];
      for (i += 2; i < lines.length && lines[i].trim().startsWith('|'); i++) rows.push(cells(lines[i]).map(text => inline(text, group)));
      output.push(table(headers, rows));
      continue;
    }
    if (item) {
      flush();
      const kind = item[2].endsWith('.') ? 'ol' : 'ul';
      const items = [];
      for (; i < lines.length; i++) {
        const match = /^(\s*)([-*+]|\d+\.)\s+(.+)$/.exec(lines[i]);
        if (!match) {
          if (lines[i].trim() && /^\s{2,}/.test(lines[i]) && items.length) {
            items[items.length - 1] += ' ' + inline(lines[i].trim(), group);
            continue;
          }
          break;
        }
        if ((match[2].endsWith('.') ? 'ol' : 'ul') !== kind) break;
        items.push(inline(match[3], group));
      }
      output.push('<' + kind + '>' + items.map(text => '<li>' + text + '</li>').join('') + '</' + kind + '>');
      continue;
    }
    if (line.startsWith('> ')) {
      flush();
      output.push('<p class="note">' + inline(line.slice(2), group) + '</p>');
    } else paragraph.push(line.trim());
    i++;
  }
  flush();
  return output.join('');
}

function cells(line) {
  return line.trim().replace(/^\||\|$/g, '').split(/(?<!\\)\|/).map(cell => cell.trim().replaceAll('\\|', '|'));
}

function link(url, group) {
  if (/^https?:\/\//i.test(url)) {
    try {
      const target = new URL(url);
      if (!target.username && !target.password) return target.href;
    } catch { return ''; }
  }
  const relative = /^(?:(?:\.\.\/)?(nhat-ky|quyet-dinh)\/)?(.+)$/.exec(url);
  if (relative && safeDoc.test(relative[2])) {
    const target = relative[1] || group;
    return '#nhat-ky?doc=' + encodeURIComponent(target + '/' + relative[2]);
  }
  return '';
}

function inline(text, group) {
  const ticks = String.fromCharCode(96);
  const tokens = new RegExp('(' + ticks + '[^' + ticks + ']+' + ticks +
    '|!?\\[[^\\]]*\\]\\([^)]*\\)|\\*\\*[^*]+\\*\\*|\\*[^*]+\\*)', 'g');
  return text.split(tokens).map((part, i) => {
    if (i % 2 === 0) return e(part);
    if (part.startsWith(ticks)) return '<code>' + e(part.slice(1, -1)) + '</code>';
    if (part.startsWith('**')) return '<strong>' + e(part.slice(2, -2)) + '</strong>';
    if (part.startsWith('*')) return '<em>' + e(part.slice(1, -1)) + '</em>';
    const match = /^(!?)\[([^\]]*)\]\(([^)]*)\)$/.exec(part);
    if (!match) return e(part);
    const [, image, label, href] = match;
    if (image) {
      const path = /^(?:\.\.\/)?(hinh|screenshots)\/([^/]+)$/.exec(href);
      if (path && safeImage.test(path[2])) return '<button type="button" class="journal-image" aria-label="' +
        e(label ? 'Phóng to ảnh · ' + label : 'Phóng to ảnh') + '"><img loading="lazy" alt="' + e(label) +
        '" src="/media/' + path[1] + '/' + encodeURIComponent(path[2]) + '"></button>';
      return e(label);
    }
    const destination = link(href, group);
    return destination ? '<a href="' + e(destination) + '"' + (destination.startsWith('#') ? '' : ' target="_blank" rel="noopener"') + '>' + e(label) + '</a>' : e(label);
  }).join('');
}
