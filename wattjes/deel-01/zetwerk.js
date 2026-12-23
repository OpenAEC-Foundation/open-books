'use strict';
// Uitsneden in de dubbele scans van hoofdstuk I, gemeten op 415 × 293.
const photos = {
  2:[[65,30,146,116]],3:[[237,29,145,131]],
  4:[[67,30,146,208,90]],5:[[238,30,145,200,90]],
  6:[[67,31,145,182,90]],7:[[239,30,145,181,90]],
  8:[[66,29,148,199,90]],
  10:[[63,30,145,46],[63,83,145,140]],11:[[237,29,145,92],[239,127,144,95]],
  12:[[63,30,145,107]],13:[[235,30,145,97]],
  14:[[57,31,150,197]],15:[[245,30,126,85],[236,121,145,107]],
  16:[[60,31,148,166]],17:[[235,30,146,168]],
  18:[[60,33,145,75],[60,117,145,72]],19:[[237,32,144,73],[237,117,144,72]],
  20:[[58,31,147,110]],21:[[242,33,134,99]],22:[[59,31,146,95]],
  23:[[239,29,145,109]],24:[[60,32,146,145]],25:[[239,31,145,131]],
  26:[[58,31,146,181,90]],27:[[238,30,143,175]],
  28:[[71,30,121,75],[59,113,146,112]],29:[[236,30,145,84],[236,125,148,94]],
  30:[[56,31,147,97]],31:[[235,29,146,110]],32:[[59,30,147,121]]
};
const sheets = byId('vellen');
const canvas = byId('doek');
const part = byId('deel');
const options = Array.from(byId('opmaak').querySelectorAll('input,select'));
const bookIndex = new Map();
let stale = true;
let focusRange = null;
let pendingLayout;

const chapterNames = ['Voorwoorden', ...toc.map(c => c[1])];
chapterNames.forEach((name, i) => option(part, i ? i + '. ' + name : name, i));
const settingsKey = 'wattjes-zetsel-1';
const defaults = {};
function readSetting(el) { return el.type === 'checkbox' ? el.checked : el.value; }
function setSetting(el, value) {
  if (el.type === 'checkbox') el.checked = value;
  else if (el.tagName !== 'SELECT' || Array.from(el.options).some(o => o.value === value)) el.value = value;
}
let savedSettings = {};
try { savedSettings = JSON.parse(localStorage.getItem(settingsKey)) || {}; } catch {}
for (const el of options) {
  defaults[el.id] = readSetting(el);
  if (el.id in savedSettings) setSetting(el, savedSettings[el.id]);
}
function settings() {
  const values = Object.fromEntries(options.map(el => [el.id, readSetting(el)]));
  for (const o of byId('opmaak').querySelectorAll('output')) {
    const id = o.getAttribute('for');
    o.value = values[id].replace('.', ',') + (id === 'korps' ? ' pt' : id === 'hoogte' ? '' : ' mm');
  }
  try { localStorage.setItem(settingsKey, JSON.stringify(values)); } catch {}
  return values;
}
function make(tag, cls, text) {
  const element = document.createElement(tag);
  element.className = cls;
  if (text !== undefined) element.textContent = text;
  return element;
}
function imageBlock(page, crop, maxWidth, maxHeight, plate) {
  const [x,y,w,h,rotation] = crop;
  const landscape = rotation === 90;
  const ratio = landscape ? h/w : w/h;
  const frame = make('div','prent');
  const width = Math.min(maxWidth, maxHeight*ratio);
  frame.style.width = width+'px';
  frame.style.height = width/ratio+'px';
  const picture = make('img','');
  picture.alt = (plate ? 'Bronplaat' : 'Afbeelding') + ' op bladzijde ' + page.page;
  picture.loading = 'lazy';
  picture.decoding = 'async';
  picture.src = page.scan;
  picture.style.width = (415/(landscape ? h : w)*100)+'%';
  picture.style.left = (landscape ? (y+h)/h : -x/w)*100+'%';
  picture.style.top = -100*(landscape ? x/w : y/h)+'%';
  if (landscape) {
    picture.style.transformOrigin = '0 0';
    picture.style.transform = 'rotate(90deg)';
  }
  frame.append(picture);
  return frame;
}
// De rechthoeken van hoofdstuk II zijn in pixels van de oorspronkelijke dubbele scan.
// De veelhoek ligt binnen de uitsnede en houdt omringende druktekst buiten beeld.
function drawingImage(p, image, width, height, alt) {
  const [x,y,w,h] = image.rect;
  const crop = [x,y,w,h].map(n=>n*415/2382);
  const frame = imageBlock(p,[...crop,image.rotate],width,height,false);
  if (image.clip) {
    const points = image.clip.map(([a,b])=>100*a/w+'% '+100*b/h+'%');
    frame.style.clipPath = 'polygon('+points.join(',')+')';
  }
  frame.firstChild.alt=alt;
  return frame;
}
function enlargeDrawing(p, drawing, text, key) {
  const dialog=make('dialog','detailprent');
  const close=make('button','','Sluiten');
  const title=make('div','',text);
  const pane=make('div','detailvlak');
  dialog.setAttribute('aria-label',text);
  close.onclick=()=>dialog.close();
  dialog.onclose=()=>dialog.remove();
  for (const image of drawing.images) {
    const frame=drawingImage(p,image,Math.max(740,image.rect[image.rotate ? 3 : 2]),1450,text);
    frame.firstChild.loading='eager';
    pane.append(frame);
  }
  if (parseInt(key)>=53 && parseInt(key)<=197 && ![168,169,178,179,183,184,185].includes(parseInt(key))) {
    const svg=make('a','',' · SVG downloaden');
    svg.href='svg/'+key+'.svg';
    svg.download='Wattjes-I-fig-'+key+'.svg';
    const cad=make('a','',' · IFCCAD downloaden');
    cad.href='../../ifc-cad/wattjes-01-figuren/'+key+'.ifccad';
    cad.download='Wattjes-I-fig-'+key+'.ifccad';
    title.append(svg,cad);
  }
  dialog.append(close,title,pane);
  document.body.append(dialog);
  dialog.showModal();
}
function configure(s) {
  const [w,h] = s.formaat === 'B5' ? [176,250] : [148,210];
  const type = {serif:'"Times New Roman",serif',georgia:'Georgia,"DejaVu Serif",serif',sans:'Arial,sans-serif'};
  const props = {breed:w+'mm',lang:h+'mm',letter:type[s.letter],korps:s.korps+'pt',
    hoogte:s.hoogte,uitlijnen:s.uitvullen?'justify':'left'};
  for (const m of ['binnen','buiten','boven','onder']) props[m]=s[m]+'mm';
  for (const [k,v] of Object.entries(props)) sheets.style.setProperty('--'+k,v);
  byId('papier').textContent = '@page {size:'+w+'mm '+h+'mm;margin:0}';
  sheets.classList.toggle('hulp',s.hulplijnen);
}
function sizeSheets() {
  if (canvas.hidden || !sheets.firstElementChild) return;
  const width = sheets.firstElementChild.firstElementChild.offsetWidth;
  const free = canvas.clientWidth - (innerWidth <= 850 ? 18 : 44);
  const factor = Math.min(1,free/width);
  sheets.style.setProperty('--schaal', factor);
  sheets.style.setProperty('--w',width*factor+'px');
  sheets.style.setProperty('--h',sheets.firstElementChild.firstElementChild.offsetHeight*factor+'px');
}
function jumpToOrigin(page, exact = false) {
  const target = bookIndex.get(String(page));
  if (!target) return;
  const sheet = target.closest('.vel');
  const point=exact && target !== sheet.querySelector('[data-bron]') ? target : sheet;
  const delta = point.getBoundingClientRect().top - canvas.getBoundingClientRect().top;
  canvas.scrollBy(0,delta-20);
  programScroll = canvas.scrollTop;
}
// Verbind zinnen over de oorspronkelijke bladspiegel heen. Bewaar per tekstdeel
// het blad en de positie in Markdown, ook wanneer er een losse plaat tussen staat.
function readingFlow(included) {
  const blocks=new Map();
  let pending=[];
  for (const p of included) {
    const lines=Array.from(p.text.matchAll(/[^\n]+/g));
    blocks.set(p,lines);
    if (p.chapter!==2) continue;
    const prose=lines.filter(m=>! /^(?:Fig\. \d+[ab]?\.(?: |$)|¹\)|§ |TWEEDE HOOFDSTUK)/.test(m[0]));
    if (!prose.length) continue;
    const first=prose[0], last=prose.at(-1);
    first.before=pending;
    pending=[];
    if (p.page===82 || /[.!?:]$/.test(last[0])) continue;
    // Laat reeds voltooide zinnen staan. Verplaats alleen het onafgemaakte deel.
    const cut=last[0].search(/(?<=[a-z]{3}\. )[A-Z][^.]*$/);
    const start=Math.max(cut,0);
    if (!start) pending=last.before || [];
    pending.push({page:p,offset:last.index+start,text:last[0].slice(start)});
    last[0]=last[0].slice(0,start).trimEnd();
  }
  return blocks;
}
function typeset(at, start = false) {
  clearTimeout(pendingLayout);
  focusRange=null;
  if (canvas.hidden) { stale=true; return; }
  const s = settings();
  configure(s);
  sheets.replaceChildren();
  bookIndex.clear();
  const measure = make('div','vel meet');
  const body = make('div','zetsel');
  measure.append(body);
  sheets.append(measure);
  const height = body.getBoundingClientRect().height-1;
  const width = body.getBoundingClientRect().width-1;
  const line = parseFloat(getComputedStyle(body).lineHeight);
  const fragment = document.createDocumentFragment();
  const included = pages.filter(p => s.deel==='alles' || p.chapter===Number(s.deel));
  let count = 0, chapter, lastPage, firstPage;
  const chapters = new Map();
  function addSheet(sheet) {
    const wrapper = make('div','blad');
    wrapper.append(sheet);
    fragment.append(wrapper);
    count++;
  }
  if (s.voorblad) {
    const cover = make('div','vel titelblad');
    cover.innerHTML = '<div class="zetsel"><div class="reeks">Constructie van gebouwen</div>'+
      '<div><small>Deel I</small><h2>Muren en aangebouwde schoorsteenen</h2><b>Prof. J. G. Wattjes</b></div>'+
      '<svg viewBox="0 0 160 92" aria-hidden="true"><path d="M5 87h150M11 87V45h138v42M11 45l69-37 69 37M20 45L80 14l60 31M11 51h138M11 63h138M11 75h138M28 51v12m26-12v12m26-12v12m26-12v12m26-12v12M15 63v12m26-12v12m26-12v12m26-12v12m26-12v12m26-12v12M28 75v12m26-12v12m26-12v12m26-12v12m26-12v12"/></svg>'+
      '<div class="huis">AMSTERDAM · KOSMOS<br>OPEN BOOKS · DIGITALE PROEF</div></div>';
    if (s.deel==='2') cover.querySelector('b').before(make('div','ondertitel','II · '+chapterNames[2]));
    addSheet(cover);
  }
  let tocBody;
  if (s.voorblad && s.deel === 'alles') {
    const tocSheet = make('div','vel');
    tocBody = make('div','zetsel');
    tocBody.append(make('h2','','Inhoud'));
    tocSheet.append(tocBody);
    addSheet(tocSheet);
  }
  function finish() {
    if (!body.childElementCount) return;
    const sheet = make('div','vel');
    const running = make('div','lopend');
    running.append(make('span','',chapter ? 'Deel I' : 'Voorwerk'), make('span','',chapterNames[chapter]));
    const footer = make('div','voet');
    const range = firstPage===lastPage ? firstPage : firstPage+'–'+lastPage;
    footer.append(make('span','','Bronblz. '+range),make('strong','',count+1));
    const content = make('div','zetsel');
    content.append(...body.childNodes);
    sheet.append(running,content,footer);
    if (!chapters.has(chapter)) chapters.set(chapter,count+1);
    addSheet(sheet);
  }
  function track(node,p) {
    node.dataset.bron=String(p.page);
    if (!bookIndex.has(String(p.page))) bookIndex.set(String(p.page),node);
    if (body.childElementCount===1) firstPage=lastPage=p.page;
    else if (p.chapter===2) {
      firstPage=Math.min(firstPage,p.page);
      lastPage=Math.max(lastPage,p.page);
    } else lastPage=p.page;
  }
  const bottom = node => node.getBoundingClientRect().bottom - body.getBoundingClientRect().top;
  function keep(node,p,reserve=0) {
    body.append(node);
    if (body.childElementCount>1 && bottom(node)+reserve>height) {
      node.remove();finish();body.append(node);
    }
    track(node,p);
  }
  function paragraph(str,p,offset,css,before=[]) {
    const parts=[...before,{page:p,offset,text:str}];
    if (before.length) {
      str=parts.map(part=>part.text).join(' ');
      offset=0;
    }
    function record(node) {
      if (!before.length) {track(node,p);return;}
      const end=offset+node.textContent.length;
      let pos=0;
      node.replaceChildren();
      node.removeAttribute('data-offset');
      for (const part of parts) {
        const a=Math.max(0,offset-pos), b=Math.min(part.text.length,end-pos);
        if (b>a) {
          const span=make('span','',part.text.slice(a,b));
          span.dataset.offset=part.offset+a;
          span.dataset.bron=part.page.page;
          if (!node.childNodes.length) track(node,part.page);
          else node.append(' ');
          node.append(span);
          if (!bookIndex.has(span.dataset.bron)) bookIndex.set(span.dataset.bron,span);
          firstPage=Math.min(firstPage,part.page.page);
          lastPage=Math.max(lastPage,part.page.page);
        }
        pos+=part.text.length+1;
      }
    }
    let tail=str;
    while (tail) {
      const node=make('p',css,tail);
      node.dataset.offset=offset;
      body.append(node);
      if (bottom(node)<=height) {record(node);return;}
      if (body.childElementCount>1 && (height-(bottom(node)-node.getBoundingClientRect().height)<line*2 ||
          node.getBoundingClientRect().height<=line*3 || css==='paragraaf')) {
        node.remove();finish();continue;
      }
      // Meet de laatste passende woordgrens met het gekozen lettertype.
      const bounds=Array.from(tail.matchAll(/\s+/g),m=>m.index);
      let lo=0, hi=bounds.length;
      while (lo<hi) {
        const mid=Math.floor((lo+hi)/2);
        node.textContent=tail.slice(0,bounds[mid]);
        if (bottom(node)<=height) lo=mid+1;
        else hi=mid;
      }
      if (!lo && body.childElementCount>1) {node.remove();finish();continue;}
      let cut=bounds[lo-1] || Math.max(1,Math.floor(tail.length/2));
      if (lo>2 && tail.length-cut<width/(line*.43)) {
        node.textContent=tail.slice(0,cut);
        const before=bottom(node);
        for (let k=lo-2;k>0;k--) {
          node.textContent=tail.slice(0,bounds[k]);
          if (bottom(node)<before-line*.5) {cut=bounds[k];break;}
        }
      }
      node.textContent=tail.slice(0,cut);
      node.classList.add('vervolg');
      record(node);finish();
      const rest=tail.slice(cut).trimStart();
      offset+=tail.length-rest.length;
      tail=rest;
    }
  }
  function placeDrawings(p, group) {
    const row=make('div','figuren');
    const space=(width-16*(group.length-1))/group.length;
    for (const {key,drawing,match} of group) {
      const fig=make('figure','tekening');
      fig.dataset.figuur=key;
      const panel=make('div','plaat');
      const scale=Math.min(space/Math.max(...drawing.images.map(im=>im.rect[im.rotate ? 3 : 2])),
        height*.78/drawing.images.reduce((h,im)=>h+im.rect[im.rotate ? 2 : 3],0),
        width/560);
      for (const im of drawing.images) {
        const image=drawingImage(p,im,scale*im.rect[im.rotate ? 3 : 2],height,match[0]);
        panel.append(image);
      }
      panel.tabIndex=0;
      panel.setAttribute('role','button');
      panel.setAttribute('aria-label','Vergroot '+match[0]);
      panel.onclick=()=>enlargeDrawing(p,drawing,match[0],key);
      panel.onkeydown=e=>{
        if (e.key==='Enter'||e.key===' ') { e.preventDefault(); panel.click(); }
      };
      const caption=make('p','bijschrift',match[0]);
      caption.dataset.offset=match.index;
      fig.append(panel,caption);
      row.append(fig);
    }
    body.append(row);
    // Benut het resterende zetvlak als een plaat er iets verkleind in past.
    const excess=bottom(row)-height;
    if (excess>0 && body.childElementCount>1 && group.length===1) {
      const frames=Array.from(row.querySelectorAll('.prent'));
      const original=frames.reduce((h,f)=>h+f.getBoundingClientRect().height,0);
      const factor=1-(excess+2)/original;
      if (factor>=.78) for (const f of frames) {
        f.style.width=parseFloat(f.style.width)*factor+'px';
        f.style.height=parseFloat(f.style.height)*factor+'px';
      }
    }
    const fits=row.getBoundingClientRect().height<=height-line;
    row.remove();
    if (fits) keep(row,p);
    else if (group.length>1) for (const item of group) placeDrawings(p,[item]);
    else {
      // Ook na een uitzonderlijk lange redactionele aanvulling blijft de tekst leesbaar.
      keep(row.querySelector('.plaat'),p);
      paragraph(group[0].match[0],p,group[0].match.index,'bijschrift');
    }
  }
  const flow=readingFlow(included);
  for (const p of included) {
    const chapterStart=chapter!==p.chapter;
    const heading=chapterStart && p.text.match(/^[A-Z]+ HOOFDSTUK\. (.+?)[.,](?:\n|$)/u);
    if (chapterStart) {
      finish();chapter=p.chapter;
      const title=make('h2','',heading ? heading[1].slice(0,1)+heading[1].slice(1).toLowerCase() : p.title);
      if (heading) title.dataset.offset=heading[0].indexOf(heading[1]);
      title.prepend(make('span','',chapter ? 'Hoofdstuk '+['','I','II','III','IV','V','VI','VII'][chapter] : 'Deel I'));
      keep(title,p,line*3);
    }
    const crops=s.platen==='uit'?[]:photos[p.page]||[];
    let cropIndex=0;
    let group=[];
    function flush() {
      if (group.length) placeDrawings(p,group);
      group=[];
    }
    for (const match of flow.get(p)) {
      if (!match[0]) continue;
      const text=match[0];
      const key=p.chapter===2 && text.match(/^Fig\. (\d+[ab]?)\.(?: |$)/)?.[1];
      const drawing=key && boek.drawings[key];
      if (!drawing || group[0]?.drawing.row!==drawing.row) flush();
      if (drawing && s.platen!=='uit') {
        group.push({key,drawing,match});
        continue;
      }
      if ((heading && !match.index) || /^Wattjes, Constr\. Geb\./.test(text)) continue;
      if (/^Fig\./.test(text) && crops[cropIndex]) {
        const fig=make('figure','');
        const image=imageBlock(p,crops[cropIndex++],width,height*(crops.length > 1 ? .41 : .57),false);
        const caption=make('p','bijschrift',text);
        caption.dataset.offset=match.index;
        fig.append(image,caption);
        body.append(fig);
        const fits=fig.getBoundingClientRect().height<=height;
        fig.remove();
        if (fits) {keep(fig,p);continue;}
        keep(image,p);
      }
      const css=(drawing || (p.chapter!==2 && /^Fig\./.test(text)))?'bijschrift':/^([¹1]\))/.test(text)?'noot':
        (/^(§|VOORWOORD)/.test(text) && text.length<120)?'paragraaf':'';
      if (css==='noot') {
        const note=make('p',css,text);
        note.dataset.offset=match.index;
        body.append(note);
        const fits=note.getBoundingClientRect().height<=height;
        note.remove();
        if (fits) {keep(note,p);continue;}
      }
      if (css==='paragraaf') {
        const title=make('p',css,text);
        title.dataset.offset=match.index;
        keep(title,p,line*2);
      } else paragraph(text,p,match.index,css,match.before);
    }
    flush();
    while (cropIndex<crops.length) keep(imageBlock(p,crops[cropIndex++],width,height*.54,false),p);
    if (s.platen==='bron' && p.chapter>2 && (/fig\.|sch\./i.test(p.text) || p.text.length<1300)) {
      const special=[154,155].includes(p.page);
      const crop=special?[p.side?203:0,0,212,265]:[p.side?218:34,10,184,239];
      const plate=imageBlock(p,crop,width,height*.82,true);
      const fig=make('figure','');
      fig.append(plate,make('p','bijschrift','Oorspronkelijke bladzijde '+p.page));
      keep(fig,p);
    }
  }
  finish();
  if (tocBody) for (const [key,num] of chapters) {
    const link=make('button','verwijzing',chapterNames[key]);
    link.append(make('span','',num));
    link.onclick=()=>render(pages.findIndex(p=>p.chapter===key));
    tocBody.append(link);
  }
  measure.remove();sheets.append(fragment);sizeSheets();
  byId('telling').textContent=count+' vellen · '+included.length+' bronbladzijden';
  stale=false;
  if (start) {
    canvas.scrollTop=0;
    programScroll=0;
    renderSourceFields();
  } else jumpToOrigin(at,true);
  pendingLayout=null;
}
function bookView(p) {
  if (canvas.hidden) return;
  clearTimeout(scrollTimer);
  if (part.value!=='alles' && Number(part.value)!==p.chapter) {
    part.value=p.chapter;
    stale=true;
  }
  if (stale) typeset(p.page);
  else jumpToOrigin(p.page,true);
}
function sourceAt(node) {
  const block=node?.parentElement?.closest('[data-bron]') || node?.closest?.('[data-bron]');
  if (!block) return null;
  const index=indexOf(block.dataset.bron);
  const el=node.parentElement.closest('[data-offset]');
  if (!el) return {index};
  return {index,offset:Number(el.dataset.offset)};
}
function capture() {
  const selection=window.getSelection();
  if (!selection.rangeCount || canvas.hidden) return;
  const range=selection.getRangeAt(0);
  const a=sourceAt(range.startContainer), b=sourceAt(range.endContainer);
  if (a && b && a.index!==b.index && !range.collapsed) {
    focusRange={multiple:true};
    return;
  }
  if (!a || !b || a.offset==null || b.offset==null || range.collapsed) {
    focusRange=null;return;
  }
  focusRange={index:a.index,start:a.offset+range.startOffset,end:b.offset+range.endOffset};
}
canvas.addEventListener('pointerup',()=>setTimeout(capture,0));
canvas.addEventListener('keyup',capture);
canvas.addEventListener('dblclick',e=>{
  const block=e.target.closest('[data-bron]');
  if (!block) return;
  capture();
  const index=indexOf(block.dataset.bron);
  if (!focusRange) focusRange={index,start:0,end:0};
  view('wijzig');
});
function selectedPassage() {
  const result=focusRange;
  focusRange=null;
  return result;
}
function updateLocation() {
  if (canvas.hidden) return;
  const rect=canvas.getBoundingClientRect();
  const visible=Array.from(sheets.children).find(el=>el.getBoundingClientRect().bottom>rect.top+55);
  const p=Array.from(visible?.querySelectorAll('[data-bron]') || []).find(e=>e.getBoundingClientRect().bottom > rect.top+36);
  if (!p) return;
  const i=indexOf(p.dataset.bron);
  if (i<0 || i===current || document.activeElement===byId('nummer')) return;
  current=i;
  renderSourceFields();
}
function renderSourceFields() {
  const i=current;
  byId('nummer').value=pages[i].page;
  byId('vorige').disabled=!i;
  byId('volgende').disabled=i===pages.length-1;
  contents.selectedIndex=Array.from(contents.options).filter(opt=>indexOf(opt.value)<=i).at(-1).index;
  history.replaceState(null,'','#'+pages[i].page);
}
let scrollTimer, programScroll;
canvas.onscroll=()=>{
  clearTimeout(scrollTimer);
  if (canvas.scrollTop===programScroll) return;
  programScroll=null;
  scrollTimer=setTimeout(updateLocation,150);
};
for (const el of options) el.oninput=()=>{
  settings();
  clearTimeout(pendingLayout);
  pendingLayout=setTimeout(()=>{
    const changingPart=el===part;
    if (changingPart) current=part.value==='alles'?0:pages.findIndex(p=>p.chapter===Number(part.value));
    typeset(pages[current].page,changingPart || canvas.scrollTop<30);
  },140);
};
byId('herstel').onclick=()=>{
  for (const el of options) setSetting(el,defaults[el.id]);
  typeset(pages[current].page,canvas.scrollTop<30);
};
byId('instellen').onclick=()=>{
  const open=byId('paneel').classList.toggle('open');
  byId('instellen').setAttribute('aria-expanded',String(open));
};
byId('afdrukken').onclick=async()=>{
  if (stale || pendingLayout) typeset(pages[current].page,canvas.scrollTop<30);
  const button=byId('afdrukken');
  button.disabled=true;
  button.textContent='Afbeeldingen laden…';
  const images=Array.from(sheets.querySelectorAll('img'));
  // Laad de grote scans in groepen voor het afdrukken.
  for (let i=0;i<images.length;i+=6) {
    const group=images.slice(i,i+6);
    group.forEach(img=>img.loading='eager');
    await Promise.all(group.map(img=>img.decode().catch(()=>{})));
  }
  button.disabled=false;
  button.textContent='Afdrukken / PDF';
  if (images.some(img=>!img.naturalWidth)) {
    byId('telling').textContent='Niet alle afbeeldingen zijn geladen. Probeer opnieuw.';
    return;
  }
  window.print();
};
window.addEventListener('resize',sizeSheets);
const requestedPart=new URLSearchParams(location.search).get('hoofdstuk');
if (requestedPart) setSetting(part,requestedPart);
const startAtTop=!location.hash;
if (startAtTop && part.value!=='alles') current=pages.findIndex(p=>p.chapter===Number(part.value));
if (startAtTop) {
  render(current);
  canvas.scrollTop=0;
} else openPage();
