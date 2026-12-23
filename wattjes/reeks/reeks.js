'use strict';
window.wattjes={};
const $=id=>document.getElementById(id);
const rom=['','I','II','III','IV','V','VI','VII','VIII','IX','X'];
const pad=(n,w=2)=>String(n).padStart(w,'0');
const fmt=n=>n.toLocaleString('nl-NL');
const extra=window.overige||[];
const boeken=[...catalogus,...extra];
const short=v=>v.slug?v.title:'Deel '+rom[v.id];
const label=v=>v.slug?v.title+' · '+v.author:short(v)+' · '+v.title;
const base=v=>v.slug||'wattjes-'+pad(v.id);
const ref=(v,id)=>'#'+v.id+'/'+id;
const pagina=(pages,n)=>pages.find(p=>p.n===Number(n));
function maak(tag,text,cls){
  const el=document.createElement(tag);
  if(text!==undefined) el.textContent=text;
  if(cls) el.className=cls;
  return el;
}
function link(text,url,cls){
  const a=maak('a',text,cls);
  a.href=url;
  return a;
}
function info(text=''){
  $('melding').hidden=!text;
  $('melding').textContent=text;
}
const requests=new Map();
function load(v){
  if(!requests.has(v.id)){
    requests.set(v.id,new Promise((resolve,reject)=>{
      const script=maak('script');
      script.src=v.slug?'../../collectie/data/'+v.slug+'.js':'data/'+pad(v.id)+'.js';
      script.onload=()=>{
        const pages=wattjes[v.id].pages;
        if(v.id===1) for(const p of pages){
          if(p.edition) p.text=boek.pages.find(q=>q.page===p.edition).text;
        }
        resolve(pages);
      };
      script.onerror=()=>{requests.delete(v.id);reject(new Error(short(v)+' kon niet worden geladen.'));};
      document.head.append(script);
    }));
  }
  return requests.get(v.id);
}
function gallery(){
  $('aantal').textContent='Tien delen  ·  '+fmt(catalogus.reduce((a,v)=>a+v.scans,0))+' scans met vectorversie  ·  Doorzoekbare werkuitgave';
  $('aantalextra').textContent=extra.length+' uitgaven · '+fmt(extra.reduce((n,v)=>n+v.scans,0))+' bronbeelden · Tekst, scan en IFCCAD';
  for(const v of boeken){
    const card=v.ready?link('',ref(v,v.start||1),'kaart'):maak('div','','kaart');
    const img=maak('img');
    img.src=v.slug?'../../collectie/vignet/'+v.slug+'.png':'vignet/'+pad(v.id)+'.png';
    img.alt='';
    const details=maak('span',fmt(v.scans)+' scans');
    details.append(maak('b',v.ready?'Lezen →':'In bewerking'));
    card.append(img,maak('strong',v.author||short(v)),maak('h2',v.title),details);
    $(v.slug?'meer':'delen').append(card);
    const opt=new Option(label(v),v.id);
    opt.disabled=!v.ready;
    $('boekkeuze').append(opt);
  }
}
let volume,pages=[],page,currentHash='',routeId=0;
let mode=matchMedia('(max-width:850px)').matches?'lees':'samen';
let zoom=1,rotation=0,spread=false,vector=false,cut=false,font=19;
let query='',editing=false,editId=0;
let cadFiles;
const available=location.protocol==='http:'?fetch('/editor').then(r=>r.json()).then(data=>{if(data.cad)cadFiles=new Set(data.cad);return data.pdf||[]}).catch(()=>[]):Promise.resolve([]);
const dirty=()=>editing&&($('klad').value!==page.text||!$('proef').hidden);
window.addEventListener('beforeunload',event=>{
  if(dirty()){event.preventDefault();event.returnValue=true;}
});
function highlight(el,str){
  const low=str.toLowerCase();
  let i=0,at;
  if(query) while((at=low.indexOf(query,i))!==-1){
    el.append(str.slice(i,at),maak('mark',str.slice(at,at+query.length)));
    i=at+query.length;
  }
  el.append(str.slice(i));
}
async function search(term,id){
  query=term.toLowerCase().trim();
  $('term').value=term;
  $('gevonden').textContent='Zoeken…';
  $('hits').replaceChildren();
  if(query.length<2){$('gevonden').textContent='Typ minstens twee tekens.';return;}
  const ready=boeken.filter(v=>v.ready);
  const books=await Promise.all(ready.map(load));
  if(routeId!==id) return;
  let count=0;
  books.forEach((items,i)=>{
    const v=ready[i];
    for(const p of items){
      if(p.duplicate) continue;
      const str=p.text.replace(/\s+/g,' '),at=str.toLowerCase().indexOf(query);
      if(at<0) continue;
      count++;
      const a=link('',ref(v,p.id)+'/'+encodeURIComponent(term));
      const context=maak('p');
      highlight(context,(at>75?'…':'')+str.slice(Math.max(at-75,0),at+query.length+108)+(at+query.length+108<str.length?'…':''));
      a.append(maak('small',short(v)+' · '+(v.slug?'scan '+p.id:p.n?'blz. '+p.n:'scan '+p.id)),context);
      $('hits').append(a);
    }
  });
  $('gevonden').textContent=fmt(count)+' '+(count===1?'bladzijde':'bladzijden')+' met ‘'+term+'’';
}
$('zoek').onsubmit=e=>{
  e.preventDefault();
  location.hash='zoek/'+encodeURIComponent($('term').value.trim());
};
function contents(){
  $('boektitel').textContent=label(volume);
  const toc=$('toc');
  toc.replaceChildren();
  function add(text,p,cls){
    if(!p) return;
    const a=link(text,ref(volume,p.id),cls);
    a.append(maak('span',volume.slug?p.id:p.n||p.id));
    toc.append(a);
  }
  if(volume.slug){
    if(volume.slug==='gugel-platen'){
      for(const p of pages){
        const title=volume.toc.find(t=>t[0]===p.scan);
        if(title)add(title[1],p,'hfd');
        if(p.text.startsWith('Plaat '))add(p.text,p,'sect');
      }
      toc.onclick=()=>$('lijst').close();
      return;
    }
    for(const [n,title] of volume.toc)add(title,pages.find(p=>p.id===n)||pagina(pages,n),'hfd');
    const step=volume.scans>400?40:volume.scans>100?20:5;
    for(const p of pages){
      if(!p.side && (p.scan===1 || p.scan%step===0 || p.scan===volume.scans)){
        add('Scan '+p.scan+' · '+p.filename.slice(-36),p,'sect');
      }
    }
    toc.onclick=()=>$('lijst').close();
    return;
  }
  add('Omslag',pages.find(p=>p.scan===pages[0].scan&&p.side)||pages[0]);
  add('Inhoudsopgave',pages.find(p=>p.kind==='inhoud'));
  for(const [n,title,items] of volume.toc){
    add(title,pagina(pages,n),'hfd');
    for(const [s,k,t] of items) add((s?'§ '+s+'  ':'')+t,pagina(pages,k),'sect');
  }
  for(const p of pages.filter(p=>p.kind==='plaat'&&(!p.side||p.scan===83))) add('Plaat · scan '+p.scan,p,'sect');
  if(volume.id===10){
    for(const [i,t] of ['Engelsch kapspant','Goederenbeurs in Amsterdam','Station Keulen'].entries()){
      const a=link('Plaat '+rom[i+1]+' · '+t+' ↗','platen/10-'+(i+1)+'.svg','hfd');
      a.target='_blank';a.rel='noopener';
      toc.append(a);
      const drawing=link('↓ IFCCAD · Plaat '+rom[i+1],'../../ifc-cad/wattjes-10-platen/10-'+(i+1)+'.ifccad','sect');
      drawing.download='Wattjes-X-plaat-'+(i+1)+'.ifccad';toc.append(drawing);
    }
  }
  if(volume.id===1) toc.append(link('Hoofdstuk II · afzonderlijke tekeningen ↗','../deel-01/?hoofdstuk=2#34','hfd'));
  if(volume.gaps.length) toc.append(maak('p','Bladzijden '+volume.gaps.join(' en ')+' ontbreken in de scans.'));
  toc.onclick=()=> $('lijst').close();
}
$('inhoud').onclick=()=>$('lijst').showModal();
$('boekkeuze').onchange=e=>{location.hash=e.target.value+'/1';};
$('ga').onsubmit=e=>{
  e.preventDefault();
  const key=$('nummer').value.trim().toUpperCase();
  const p=pagina(pages,key)||pages.find(p=>p.id===key);
  if(!p){info('Bladzijde '+key+' is niet beschikbaar.');return;}
  location.hash=ref(volume,p.id);
};
function neighbor(dir){
  let i=pages.indexOf(page)+dir;
  if(spread&&mode!=='lees'){
    while(pages[i]?.scan===page.scan) i+=dir;
    if(dir<0&&pages[i]?.side) i--;
  }
  return pages[i];
}
function move(dir){
  const next=neighbor(dir);
  if(next) location.hash=ref(volume,next.id);
}
function buttons(){
  $('terug').disabled=!neighbor(-1);
  $('verder').disabled=!neighbor(1);
}
$('terug').onclick=()=>move(-1);
$('verder').onclick=()=>move(1);
window.addEventListener('keydown',e=>{
  if($('lezer').hidden||$('lijst').open||e.altKey||e.ctrlKey||e.metaKey||e.target.matches('input,textarea,select'))return;
  if(e.key==='ArrowRight')move(1);
  if(e.key==='ArrowLeft')move(-1);
});
function textView(){
  const target=$('kopij');
  target.replaceChildren();
  if(!page.text)target.append(maak('p','Geen lopende tekst herkend. Bekijk het bronbeeld of voeg een bijschrift toe via Bewerk.','leeg'));
  for(const str of page.text.split(/\n+/).filter(Boolean)){
    const cls=/^(Fig\.|Afb\.|Plaat\b)/i.test(str)?'fig':/^§/.test(str)?'kop':
      str.length<110&&str.toUpperCase()===str?'titel':'';
    const p=maak('p','',cls);
    highlight(p,str);
    if(cls==='fig'){
      p.title='Dubbelklik om dit bijschrift te bewerken';
      p.ondblclick=()=>{
        const offset=page.text.indexOf(str);
        edit(true);
        $('klad').setSelectionRange(offset,offset+str.length);
        $('opdracht').focus();
      };
    }
    target.append(p);
  }
  $('kwaliteit').textContent=page.checked&&!page.edited?(volume.slug==='gugel-platen'?'Plaatkop nagezien':'Tekst nagezien'):page.edited?'Bewerkt':page.edition?'Boektekst · deel I':['inhoud','titel','omslag'].includes(page.kind)?'Redactionele transcriptie':'Automatische transcriptie · vergelijk met scan';
  target.scrollTop=0;
  const hit=target.querySelector('mark');
  if(hit) target.scrollTop=hit.getBoundingClientRect().top-target.getBoundingClientRect().top-50;
}
function adjust(by){
  font=Math.max(14,Math.min(34,font+by));
  document.documentElement.style.setProperty('--size',font+'px');
}
$('klein').onclick=()=>adjust(-1);
$('groot').onclick=()=>adjust(1);
const box=()=>spread?[0,0,...page.size]:page.box;
function fit(){
  if(!page||!$('vlak').clientWidth)return;
  const [x,y,r,b]=box(),w=r-x,h=b-y;
  const turn=rotation%180!==0;
  const W=turn?h:w,H=turn?w:h;
  const ratio=zoom*Math.min(($('vlak').clientWidth-26)/W,($('vlak').clientHeight-26)/H);
  const px=n=>n*ratio+'px';
  Object.assign($('houder').style,{width:px(W),height:px(H)});
  Object.assign($('kader').style,{width:px(w),height:px(h),left:px((W-w)/2),top:px((H-h)/2),transform:'rotate('+rotation+'deg)'});
  Object.assign($('prent').style,{width:px(page.size[0]),height:px(page.size[1]),left:px(-x),top:px(-y)});
  $('pas').textContent=Math.round(zoom*100)+'%';
}
new ResizeObserver(fit).observe($('vlak'));
function pressed(el,value){el.setAttribute('aria-pressed',String(value));}
function showMode(m){
  mode=m;
  $('werk').dataset.mode=mode;
  for(const el of $('modi').children)pressed(el,el.dataset.mode===mode);
  buttons();fit();
}
for(const button of $('modi').children) button.onclick=()=>showMode(button.dataset.mode);
function imageView(){
  const stem=base(volume)+'/'+pad(page.scan,3);
  const svg=volume.slug?'../../collectie/svg/'+stem+'.svg':'svg/'+pad(volume.id)+'/'+pad(page.scan,3)+'.svg';
  $('cad').href='../../ifc-cad/'+stem+'.ifccad';
  $('cad').download=stem.replace('/','-')+'.ifccad';
  $('dxf').href=$('cad').href+'?dxf=1';
  $('dxf').download=stem.replace('/','-')+'.dxf';
  const pending=cadFiles&&!cadFiles.has(stem);
  $('cad').hidden=!!pending;
  $('lagen').href='../../ifc-cad/blad.html?blad='+stem+'&boek='+volume.id;
  $('lagen').hidden=$('dxf').hidden=$('cadknip').hidden=pending||location.protocol==='file:';
  $('vector').disabled=$('snij').disabled=$('download').hidden=!!(volume.slug&&pending);
  if(volume.slug&&pending)vector=false;
  $('origineel').textContent=(page.filename?.toLowerCase().endsWith('.jpg')?'JPG':'PNG')+' ↗';
  $('compleet').hidden=!page.plate;
  if(page.plate)$('compleet').href='platen/10-'+page.plate+'.svg';
  $('download').href=svg;
  $('download').download=stem.replace('/','-')+'.svg';
  $('origineel').href=page.original||page.src;
  $('prent').src=vector?svg:page.src;
  $('prent').alt=label(volume)+' · scan '+page.id;
  $('broninfo').textContent='Scan '+(spread?pad(page.scan,3):page.id)+' · '+(vector?'SVG':'origineel');
  pressed($('scan'),!vector);pressed($('vector'),vector);pressed($('dubbel'),spread);
  buttons();fit();
}
$('prent').onerror=()=>info('Afbeelding ontbreekt. Controleer het bronbestand.');
$('scan').onclick=()=>{vector=false;cutMode(false);imageView();};
$('vector').onclick=()=>{vector=true;imageView();};
$('dubbel').onclick=()=>{spread=!spread;rotation=spread&&!page.plate?0:page.turn||0;zoom=1;imageView();};
$('draai').onclick=()=>{rotation=(rotation+90)%360;fit();};
function scale(f){
  const el=$('vlak');
  const x=(el.scrollLeft+el.clientWidth/2)/el.scrollWidth,y=(el.scrollTop+el.clientHeight/2)/el.scrollHeight;
  zoom=Math.min(8,Math.max(1,f));fit();
  el.scrollLeft=x*el.scrollWidth-el.clientWidth/2;
  el.scrollTop=y*el.scrollHeight-el.clientHeight/2;
}
$('min').onclick=()=>scale(zoom/1.5);
$('plus').onclick=()=>scale(zoom*1.5);
$('pas').onclick=()=>scale(1);

// Bewaar paden binnen de gekozen rechthoek. De clip begrenst doorsneden lijnen.
let cadCut=false;
function cutMode(active){
  cut=active;
  $('kader').classList.toggle('snijden',active);
  $('selectie').hidden=true;
  $('hint').textContent=active?'Sleep een kader voor '+(cadCut?'IFCCAD':'SVG')+'.':'';
  pressed($('snij'),active&&!cadCut);pressed($('cadknip'),active&&cadCut);
}
function chooseCut(asCad){
  const on=!cut||asCad!==cadCut;
  cadCut=asCad;
  if(on){vector=true;imageView();}
  cutMode(on);
}
$('snij').onclick=()=>chooseCut(false);
$('cadknip').onclick=()=>chooseCut(true);
async function exportSVG(rect){
  const filename=$('download').download;
  const response=await fetch($('download').href);
  if(!response.ok)throw Error();
  const doc=new DOMParser().parseFromString(await response.text(),'image/svg+xml');
  const svg=doc.documentElement;
  if(svg.localName!=='svg'||svg.querySelector(':not(svg,g,path,title)'))throw Error();
  const factor=svg.viewBox.baseVal.width/page.size[0];
  const [x,y,w,h]=rect.map(v=>v*factor);
  const group=svg.querySelector('path')?.parentNode;
  if(group){
    const height=svg.viewBox.baseVal.height;
    // Potrace schrijft tienden van pixels en meet vanaf de onderzijde.
    if(group.getAttribute('transform')==='translate(0.000000,'+(height*2)+'.000000) scale(0.200000,-0.200000)'){
      const measure=document.createElementNS(svg.namespaceURI,'svg');
      measure.style.cssText='position:fixed;left:-100px;top:-100px;width:1px;height:1px;visibility:hidden';
      const paths=[...group.querySelectorAll('path')];
      const nodes=paths.map(path=>{
        const node=document.createElementNS(svg.namespaceURI,'path');
        node.setAttribute('d',path.getAttribute('d'));
        measure.append(node);
        return node;
      });
      document.body.append(measure);
      try{
        nodes.forEach((node,i)=>{
          const b=node.getBBox();
          if(b.x>(x+w)*10||b.x+b.width<x*10||b.y>(height-y)*10||b.y+b.height<(height-y-h)*10) paths[i].remove();
        });
      }finally{measure.remove();}
    }
  }
  const ns=svg.namespaceURI;
  const clip=doc.createElementNS(ns,'clipPath'),area=doc.createElementNS(ns,'rect');
  clip.id='uitsnede';
  for(const [key,value] of Object.entries({x,y,width:w,height:h}))area.setAttribute(key,value);
  clip.append(area);svg.prepend(clip);
  const wrapper=doc.createElementNS(ns,'g');wrapper.setAttribute('clip-path','url(#uitsnede)');wrapper.append(svg.querySelector('g')||svg.querySelector('path'));svg.append(wrapper);
  svg.setAttribute('viewBox',[x,y,w,h].join(' '));
  svg.setAttribute('width',w);svg.setAttribute('height',h);
  const url=URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(doc)],{type:'image/svg+xml'}));
  const a=link('',url);
  a.download=filename.replace('.svg','-'+rect.join('-')+'.svg');
  document.body.append(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),20000);
}
let start;
function point(e){
  const bounds=$('kader').getBoundingClientRect();
  const x=Math.min(1,Math.max(0,(e.clientX-bounds.left)/bounds.width));
  const y=Math.min(1,Math.max(0,(e.clientY-bounds.top)/bounds.height));
  return [[x,y],[y,1-x],[1-x,1-y],[1-y,x]][rotation/90];
}
$('kader').onpointerdown=e=>{
  if(!cut||e.button!==0)return;
  start=point(e);
  $('kader').setPointerCapture(e.pointerId);
};
$('kader').onpointermove=e=>{
  if(!start||!cut)return;
  const [u,v]=point(e),[x,y]=start;
  $('selectie').hidden=false;
  const pct=a=>100*a+'%';
  Object.assign($('selectie').style,{left:pct(Math.min(x,u)),top:pct(Math.min(y,v)),width:pct(Math.abs(x-u)),height:pct(Math.abs(y-v))});
};
$('kader').onpointercancel=()=>{start=null;cutMode(false);};
$('kader').onpointerup=async e=>{
  if(!start||!cut)return;
  const [u,v]=point(e),[x,y]=start,[l,t,r,b]=box();
  start=null;
  const rect=[l+Math.min(x,u)*(r-l),t+Math.min(y,v)*(b-t),Math.abs(u-x)*(r-l),Math.abs(v-y)*(b-t)].map(Math.round);
  if(Math.min(...rect.slice(2))<5){$('selectie').hidden=true;return;}
  cutMode(false);
  if(cadCut){
    const href=$('cad').href+'?box='+[...rect,page.size[1]].join(',');
    try{
      const response=await fetch(href);
      if(!response.ok)throw Error('Geen lijnen gevonden of geen CAD-bestand beschikbaar.');
      const url=URL.createObjectURL(await response.blob());
      const a=link('',url);
      a.download=$('cad').download.replace('.ifccad','-'+rect.join('-')+'.ifccad');
      a.click();setTimeout(()=>URL.revokeObjectURL(url),20000);
      $('hint').textContent='IFCCAD-uitsnede opgeslagen.';
    }catch(error){info(error.message);}
    return;
  }
  try{await exportSVG(rect);}
  catch{info('Open de lokale boekserver voor SVG-uitsneden. De volledige SVG kun je direct downloaden.');}
};

function edit(on){
  const selection=window.getSelection();
  const part=on&&$('kopij').contains(selection.anchorNode)?selection.toString():'';
  editing=on;
  editId++;
  $('redactie').hidden=!on;
  $('kopij').hidden=on;
  $('bewerk').hidden=on;
  $('proef').hidden=true;
  $('status').textContent='';
  $('opdracht').value='';
  $('vraag').disabled=$('bewaar').disabled=false;
  if(on){
    const offset=page.text.indexOf(part);
    $('klad').value=page.text;
    $('klad').focus();
    if(part&&offset>=0)$('klad').setSelectionRange(offset,offset+part.length);
    if(location.protocol==='file:')$('status').textContent='Start de lokale boekserver om te bewaren of Codex te gebruiken.';
  }
}
$('bewerk').onclick=()=>edit(true);
$('annuleer').onclick=()=>{if(!dirty()||confirm('Wijzigingen verwerpen?')) edit(false);};
async function post(action,body){
  const route=page.edition?'/':'/reeks/';
  const response=await fetch(route+action,{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({volume:volume.id,page:page.edition||page.id,...body})});
  if(!response.headers.get('Content-Type')?.includes('application/json'))throw Error('Start de lokale boekserver op 127.0.0.1:8765.');
  const result=await response.json();
  if(!response.ok)throw Error(result.error);
  return result;
}
$('vraag').onclick=async()=>{
  const area=$('klad'),original=area.value,token=editId;
  let a=area.selectionStart,b=area.selectionEnd;
  if(a===b){a=0;b=original.length;}
  const instruction=$('opdracht').value.trim();
  if(!instruction){$('status').textContent='Vul een opdracht in.';return;}
  $('vraag').disabled=true;
  $('status').textContent='Codex maakt een voorstel voor '+(b-a===original.length?'de bladzijde…':'de selectie…');
  try{
    const proposal=await post('voorstel',{instruction,text:original.slice(a,b)});
    if(token!==editId)return;
    $('status').textContent='Controleer de vervanging en sla daarna de bladzijde op.';
    $('voorstel').value=proposal.text;
    $('proef').hidden=false;
    $('neem').onclick=()=>{
      if(area.value!==original){$('status').textContent='De tekst is intussen gewijzigd. Vraag een nieuw voorstel.';return;}
      area.setRangeText($('voorstel').value,a,b,'select');
      $('proef').hidden=true;
      $('status').textContent='Overgenomen in het concept.';
    };
  }catch(e){if(token===editId)$('status').textContent=e.message;}
  finally{if(token===editId)$('vraag').disabled=false;}
};
$('wijs').onclick=()=>{$('proef').hidden=true;$('status').textContent='';};
$('redactie').onsubmit=async e=>{
  e.preventDefault();
  if(!$('proef').hidden){$('status').textContent='Neem het voorstel eerst over of verwerp het.';return;}
  const token=editId,p=page,text=$('klad').value.trim();
  if(!text){$('status').textContent='Voeg eerst tekst toe.';return;}
  $('bewaar').disabled=true;
  try{
    await post('bewaar',{old:p.text,text});
    p.text=text;p.edited=true;
    if(token===editId){edit(false);textView();info('Opgeslagen in de lokale boektekst.');}
  }catch(e){if(token===editId)$('status').textContent=e.message;}
  finally{if(token===editId)$('bewaar').disabled=false;}
};
async function route(){
  if(dirty()&&!confirm('Onopgeslagen wijzigingen verwerpen?')){
    history.replaceState(null,'',currentHash);
    $('boekkeuze').value=volume.id;
    return;
  }
  if(editing)edit(false);
  const id=++routeId;
  currentHash=location.hash||'#boeken';
  const [v,key,term]=currentHash.slice(1).split('/');
  const vol=boeken.find(t=>t.id===Number(v)&&t.ready);
  $('kast').hidden=!!vol||v==='zoek';
  $('resultaten').hidden=v!=='zoek';
  $('lezer').hidden=!vol;
  $('lijst').close();
  window.scrollTo(0,0);
  document.title='Constructie van gebouwen · Prof. J.G. Wattjes';
  if(v==='zoek')return search(decodeURIComponent(key||''),id);
  if(!vol){
    const more=v==='collectie';
    for(const key of ['wattjeskop','delen','wattjesvoet'])$(key).hidden=more;
    $('overig').hidden=!more;
    for(const el of $('reekskeuze').children)el.setAttribute('aria-current',el.hash===(more?'#collectie':'#boeken')?'page':'false');
    if(more)document.title='Boeken en platen · Open Books';
    return;
  }
  const [items]=await Promise.all([load(vol),available]);
  if(id!==routeId)return;
  const changed=volume!==vol;
  pages=items;volume=vol;
  const next=pages.find(p=>p.id===key)||pagina(pages,key||1);
  page=next||pagina(pages,1);
  $('boekkeuze').value=volume.id;
  if(changed){spread=false;rotation=0;contents();}
  if(page.kind==='plaat')spread=true;
  if(page.plate && page.side)page=pages.find(q=>q.scan===page.scan&&!q.side);
  rotation=spread&&!page.plate?0:page.turn||0;
  if(page.kind==='beeld'||page.kind==='plaat'){
    if(mode==='lees')mode='prent';
  }
  let note=page.duplicate?'Tweede scan van dezelfde bladzijden.':'';
  if(volume.slug==='vandepitte-1'&&page.filename==='].jpg')note='Blad 584 is teruggevonden in de map van boekdeel III. De bronfoto heet ].jpg.';
  if(volume.id===3&&[63,66].includes(page.n))note='Bladzijden 64 en 65 ontbreken tussen scan 040 en 041 van deel III.';
  info(next?note:'Deze bladzijde is niet beschikbaar. Het boek opent op bladzijde 1.');
  const chapter=volume.slug?null:volume.toc.filter(t=>t[0]<=page.n).pop();
  $('titel').textContent=(page.n?'Blz. '+page.n:'Scan '+page.id)+' · '+(chapter?.[1]||volume.title);
  $('eenheid').textContent=volume.slug?'Scan':'Blz.';
  if(volume.slug)$('titel').textContent=page.id+' · '+page.filename;
  document.title=short(volume)+' · '+$('titel').textContent+' · Open Books';
  $('nummer').value=page.n||page.id;
  $('zet').hidden=volume.id!==1;
  $('zet').href='../deel-01/'+(page.n?'#'+page.n:'');
  $('pdf').hidden=true;
  available.then(list=>{
    if(id!==routeId)return;
    $('pdf').hidden=!list.includes(volume.id);
    $('pdf').href='../../output/pdf/wattjes/Wattjes-'+pad(volume.id)+'.pdf';
  });
  $('md').href=volume.slug?'../../collectie/tekst/'+volume.slug+'.md':'tekst/'+pad(volume.id)+'.md';
  $('md').onclick=volume.id===1?()=>{
    const full=['# '+label(volume)];
    for(const p of pages){
      full.push('## '+p.id+(p.n?' · Bladzijde '+p.n:''),'[Scan '+pad(p.scan,3)+'](../'+p.src+')',p.text);
    }
    const url=URL.createObjectURL(new Blob([full.join('\n\n')],{type:'text/markdown;charset=utf-8'}));
    $('md').href=url;
    setTimeout(()=>URL.revokeObjectURL(url),20000);
  }:null;
  $('md').download=base(volume)+'.md';
  query=decodeURIComponent(term||'').trim().toLowerCase();
  zoom=1;cutMode(false);
  showMode(mode);imageView();textView();
}
function navigate(){
  route().catch(error=>{
    $('lezer').hidden=$('kast').hidden=true;$('resultaten').hidden=false;
    $('gevonden').textContent=error.message;$('hits').replaceChildren();
  });
}
gallery();
window.addEventListener('hashchange',navigate);
navigate();
