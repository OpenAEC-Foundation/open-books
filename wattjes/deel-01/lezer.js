'use strict';
const byId = id => document.getElementById(id);
const {pages, toc} = boek;
const contents = byId('inhoud');
const query = byId('zoek');
const article = document.querySelector('article');
let current = 0, hits = [], term = '';

function option(parent, label, page) {
  parent.append(new Option(label, page));
}
option(contents, 'Voorwoord voor den eersten druk', 'V');
option(contents, 'Voorwoord voor den tweeden druk', 'X');
toc.forEach(([start, title, sections], i) => {
  const group = document.createElement('optgroup');
  group.label = (i + 1) + '. ' + title;
  for (const [section, page, label] of sections) {
    option(group, (section ? '§ ' + section + '. ' : '') + label + '  ·  ' + page, page);
  }
  contents.append(group);
});

const indexOf = number => pages.findIndex(p => String(p.page) === String(number).toUpperCase());
const normalized = text => text.toLowerCase().replaceAll('ĳ', 'ij');
function showText(node, text) {
  node.replaceChildren();
  if (!term) { node.textContent = text; return; }
  const escaped = term.replace(/[.*+?^$()|[\]\\]/g, '\\$&').replaceAll('ij', '(?:ij|ĳ)');
  text.split(new RegExp('(' + escaped + ')', 'gi')).forEach((part, i) => {
    if (i % 2 === 0) node.append(part);
    else {
      const mark = document.createElement('mark');
      mark.textContent = part;
      node.append(mark);
    }
  });
}

let turn = 0;
function rotate(quarterTurns) {
  turn = quarterTurns % 4;
  const frame = byId('foto');
  frame.style.transform = 'rotate(' + (90 * turn) + 'deg)';
  frame.classList.toggle('dwars', turn % 2 !== 0);
}
byId('zoom').onclick = () => {
  const zoom = byId('kader').classList.toggle('vergroot');
  byId('zoom').textContent = zoom ? 'Verklein' : 'Vergroot';
  byId('zoom').setAttribute('aria-pressed', String(zoom));
};
byId('draai').onclick = () => rotate(turn + 1);

function render(index) {
  if (busy || dirty()) {
    contents.selectedIndex = Array.from(contents.options).filter(opt => indexOf(opt.value) <= current).at(-1).index;
    byId('nummer').value = pages[current].page;
    statusText.textContent = 'Sla de tekst eerst op of kies Herstel.';
    return;
  }
  if (index >= 0 && index < pages.length && index !== current) { current = index; focusRange=null; rotate(0);
    byId('kader').scrollTo(0,0); }
  const p = pages[current];
  lineRanges(p);
  byId('editkop').textContent = 'Bladzijde ' + p.page;
  byId('opdracht').value = '';
  byId('foto').classList.toggle('plaat', [154,155].includes(p.page));
  if (!form.hidden) {
    source.value = p.text;
    source.setSelectionRange(0,0);
    source.scrollTop = 0;
    controls();
    if (editor) statusText.textContent = '';
  }
  const scan = byId('scan');
  byId('nummer').value = p.page;
  byId('vorige').disabled = !current;
  byId('volgende').disabled = current === pages.length - 1;
  byId('open').href = p.scan;
  scan.src = p.scan;
  scan.alt = 'Bladzijde ' + p.page + ' uit deel 1';
  scan.className = (p.side ? 'rechts ' : '') + ([154,155].includes(p.page) ? 'plaat' : '');
  byId('kop').textContent = (p.chapter ? 'Hoofdstuk ' + p.chapter : 'Voorwerk') + '  ·  Bladzijde ' + p.page;
  const active = Array.from(contents.options).filter(opt => indexOf(opt.value) <= current).at(-1);
  contents.selectedIndex = active.index;
  const blocks = p.text.split('\n\n');
  const firstLine = blocks[0].match(/^[A-Z]+ HOOFDSTUK\. (.+)[.,]$/);
  let title = p.title;
  if (firstLine && !term) {
    title = firstLine[1].slice(0, 1) + firstLine[1].slice(1).toLowerCase();
    blocks.shift();
  }
  showText(byId('titel'), title);
  const text = byId('tekst');
  text.replaceChildren();
  for (const block of blocks) {
    const para = document.createElement('p');
    showText(para, block || 'Zie de originele scan. Er is geen leesbare tekst herkend.');
    text.append(para);
  }
  article.scrollTop = 0;
  const first = article.querySelector('mark');
  if (first && article.clientHeight < article.scrollHeight) {
    article.scrollTop = Math.max(0, first.getBoundingClientRect().top - article.getBoundingClientRect().top - 100);
  }
  const rank = hits.indexOf(current);
  byId('aantal').textContent = !term ? '' : !hits.length ? 'Geen' : (rank < 0 ? '–' : rank + 1) + ' / ' + hits.length;
  byId('terug').disabled = byId('verder').disabled = !hits.length;
  history.replaceState(null, '', '#' + p.page);
  if (mode === 'zetwerk') bookView(p);
}

function search() {
  term = normalized(query.value.trim());
  hits = [];
  if (term) pages.forEach((p, i) => {
    if (normalized(p.text).includes(term) || ((!i || pages[i - 1].chapter !== p.chapter) && normalized(p.title).includes(term))) hits.push(i);
  });
  if (term && !dirty() && !busy && mode!=='lees') view('lees');
  render(hits[0] ?? current);
}
function moveHit(direction) {
  if (!hits.length) return;
  if (direction > 0) render(hits.find(i => i > current) ?? hits[0]);
  else render(hits.filter(i => i < current).at(-1) ?? hits.at(-1));
}
let timer;
query.oninput = () => { clearTimeout(timer); timer = setTimeout(search, 280); };
query.onkeydown = e => {
  if (e.key === 'Enter') {
    clearTimeout(timer);
    if (term !== normalized(query.value.trim())) search();
    else moveHit(e.shiftKey ? -1 : 1);
  }
};
byId('terug').onclick = () => moveHit(-1);
byId('verder').onclick = () => moveHit(1);
byId('volgende').onclick = () => render(current + 1);
byId('vorige').onclick = () => render(current - 1);
byId('nummer').onchange = e => render(indexOf(e.target.value.trim()));
byId('nummer').onkeydown = e => { if (e.key === 'Enter') e.target.blur(); };
contents.onchange = () => render(indexOf(contents.value));
document.onkeydown = e => {
  if (e.target.matches('input,select,textarea') || e.altKey || e.ctrlKey || e.metaKey) return;
  if (e.key === 'ArrowLeft') render(current - 1);
  if (e.key === 'ArrowRight') render(current + 1);
};
function openPage() {
  const index = indexOf(location.hash.slice(1));
  render(index < 0 ? indexOf(1) : index);
}
const main = document.querySelector('main');
const form = byId('edit');
const source = byId('bron');
const statusText = byId('melding');
const modes = ['zetwerk','boekbeeld', 'lees', 'wijzig'];
let mode = 'zetwerk', busy = false, editor = false;
const dirty = () => !form.hidden && source.value !== pages[current].text;

function controls() {
  byId('bewaar').disabled = busy || !editor || !dirty() || !source.value.trim();
  byId('ongedaan').disabled = busy || !dirty();
  byId('vraag').disabled = busy || !editor;
  source.readOnly = busy;
}

function view(next) {
  if (busy) return;
  if (next !== mode && dirty() && !confirm('Niet-opgeslagen tekst weggooien?')) return;
  const selection = mode === 'zetwerk' ? selectedPassage() : null;
  if (next==='wijzig' && selection?.multiple) {
    alert('Selecteer tekst binnen één bronbladzijde om die te bewerken.');
    return;
  }
  mode = next;
  main.hidden = next === 'zetwerk';
  canvas.hidden = !main.hidden;
  main.classList.toggle('boek', next === 'boekbeeld');
  form.hidden = next !== 'wijzig';
  article.hidden = !form.hidden;
  for (const id of modes) byId(id).setAttribute('aria-pressed', String(id === next));
  // De vorige tekst is al bewaard of door de gebruiker verworpen.
  source.value = pages[current].text;
  render(selection?.index ?? current);
  if (!form.hidden) {
    source.setSelectionRange(0,0);
    if (innerWidth <= 850) form.scrollIntoView({block:'start'});
    if (selection) {
      source.focus();
      source.setSelectionRange(selection.start, selection.end);
      source.scrollTop = Math.max(0,source.scrollHeight*selection.start/source.value.length - source.clientHeight/3);
    }
    statusText.textContent = editor ? '' : 'Open de lokale editor via python3 Python/wattjes_editor.py om te bewaren of Codex te gebruiken.';
    controls();
  }
}
for (const id of modes) byId(id).onclick = () => { if (id !== mode) view(id); };
if (location.protocol === 'http:' && location.hostname === '127.0.0.1') {
  fetch('/editor').then(r => r.json()).then(data => {
    editor = data.ready === true;
    if (editor && !form.hidden) statusText.textContent = '';
    controls();
  }).catch(() => {});
}
function lineRanges(p) {
  const box = byId('regels');
  box.replaceChildren();
  const plate = [154, 155].includes(p.page);
  const factor = 100 / (plate ? 1955 : 2382);
  const yFactor = 100 / (plate ? 1252 : 1684);
  const compact = s => s.toLowerCase().replace(/[^a-zà-ÿ0-9]/g, '');
  const plain = compact(p.text);
  const offsets = [];
  for (let i=0; i<p.text.length; i++) if (compact(p.text[i])) offsets.push(i);
  for (const [x,y,w,h,line] of regels[p.page] || []) {
    const key = compact(line);
    if (key.length < 4) continue;
    const pos = plain.indexOf(key);
    if (pos < 0 || plain.indexOf(key, pos+1) !== -1) continue;
    const node = document.createElement('span');
    node.style.cssText = 'left:'+x*factor+'%;top:'+y*yFactor+'%;width:'+w*factor+'%;height:'+h*yFactor+'%';
    node.title = 'Bewerk deze regel';
    if (term && normalized(line).includes(term)) node.className = 'raak';
    node.onclick = () => {
      if (busy || dirty()) return;
      view('wijzig');
      let start = offsets[pos], end = offsets[pos+key.length-1]+1;
      while (start && !/\s/.test(p.text[start-1])) start--;
      while (end < p.text.length && !/\s/.test(p.text[end])) end++;
      source.focus();
      source.setSelectionRange(start, end);
      source.scrollTop = Math.max(0, source.scrollHeight*start/source.value.length - source.clientHeight/3);
    };
    box.append(node);
  }
}
source.oninput = () => { controls(); statusText.textContent = ''; };
byId('ongedaan').onclick = () => view('wijzig');
window.addEventListener('beforeunload', e => {
  if (dirty() || busy) { e.preventDefault(); e.returnValue = ''; }
});
async function post(path, payload) {
  busy = true;
  controls();
  try {
    const response = await fetch('/'+path, {method:'POST', headers:{'Content-Type':'application/json'},
      body:JSON.stringify({page:pages[current].page, ...payload})});
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    return result;
  } catch (error) {
    statusText.textContent = error.message || 'De lokale editor is niet bereikbaar.';
  } finally { busy = false; controls(); }
}
byId('vraag').onclick = async () => {
  const instruction = byId('opdracht').value.trim();
  if (!instruction) { byId('opdracht').focus(); return; }
  const a = source.selectionStart, b = source.selectionEnd;
  const text = a === b ? source.value : source.value.slice(a,b);
  statusText.textContent = 'Codex maakt een voorstel…';
  const reply = await post('voorstel', {text, instruction});
  if (!reply) return;
  source.setRangeText(reply.text, a === b ? 0 : a, a === b ? source.value.length : b, 'select');
  source.focus();
  statusText.textContent = 'Voorstel ontvangen. Lees de wijziging na en kies Opslaan of Herstel.';
  controls();
};
form.onsubmit = async e => {
  e.preventDefault();
  if (busy || !editor || !dirty()) return;
  const text = source.value.trim();
  const result = await post('bewaar', {text, old:pages[current].text});
  if (result?.saved) {
    pages[current].text = source.value = text;
    stale = true;
    render(current);
    statusText.textContent = 'Opgeslagen in de tekst van dit hoofdstuk. De scan blijft intact.';
    controls();
  }
};

window.onhashchange = openPage;
