'use strict';
const el=id=>document.getElementById(id);
const canvas=document.querySelector('canvas'),ctx=canvas.getContext('2d');
const format=n=>n.toLocaleString('nl-NL',{maximumFractionDigits:3});
const params=new URLSearchParams(location.search);
const file=params.get('blad')||'';
let layers=[],width=0,height=0,zoom=1,tx=0,ty=0,factor=1,drag=null,measuring=false,marks=[],length=0;
let clipping=false,box=null;
const tip=msg=>el('hint').textContent=msg;
const active=()=>layers.filter(l=>l.on.checked);
const world=(x,y)=>[(x-tx)/zoom,(ty-y)/zoom];
const screen=([x,y])=>[tx+x*zoom,ty-y*zoom];
function draw(){
  const pixel=devicePixelRatio||1;
  ctx.setTransform(pixel,0,0,pixel,0,0);
  ctx.clearRect(0,0,canvas.clientWidth,canvas.clientHeight);
  ctx.save();
  ctx.translate(tx,ty);ctx.scale(zoom,-zoom);
  ctx.fillStyle='#fffef9';ctx.fillRect(0,0,width,height);
  ctx.lineWidth=.85/zoom;ctx.lineJoin='round';
  let count=0;
  for(const l of active()){
    ctx.strokeStyle=l.color;
    ctx.stroke(l.path);
    count+=l.count;
  }
  ctx.restore();
  if(box){
    const [x,y]=screen(box[0]),[x2,y2]=screen(box[1]);
    ctx.save();ctx.fillStyle='#15383032';ctx.strokeStyle='#23755e';ctx.lineWidth=2;
    ctx.beginPath();ctx.rect(0,0,canvas.clientWidth,canvas.clientHeight);
    ctx.rect(x,y,x2-x,y2-y);ctx.fill('evenodd');ctx.strokeRect(x,y,x2-x,y2-y);ctx.restore();
  }
  if(marks.length){
    ctx.strokeStyle=ctx.fillStyle='#cf451a';ctx.lineWidth=2;
    ctx.beginPath();
    for(const p of marks)ctx.lineTo(...screen(p));
    ctx.stroke();
    for(const p of marks){ctx.beginPath();ctx.arc(...screen(p),4,0,Math.PI*2);ctx.fill()}
  }
  el('save').disabled=el('dxf').disabled=!count||measuring||clipping;
  el('status').textContent=format(count)+' lijnen op blad · '+(factor===1?'Scanschaal':'Schaalfactor × '+format(factor));
}
function fit(){
  if(!width||!height)return;
  zoom=Math.min((canvas.clientWidth-24)/width,(canvas.clientHeight-24)/height);
  tx=(canvas.clientWidth-width*zoom)/2;ty=(canvas.clientHeight+height*zoom)/2;
  draw();
}
new ResizeObserver(()=>{
  canvas.width=Math.round(canvas.clientWidth*devicePixelRatio);
  canvas.height=Math.round(canvas.clientHeight*devicePixelRatio);
  fit();
}).observe(canvas);
function scale(k,x=canvas.clientWidth/2,y=canvas.clientHeight/2){
  if(zoom*k<.05||zoom*k>4000)return;
  tx=x+(tx-x)*k;ty=y+(ty-y)*k;zoom*=k;draw();
}
el('pas').onclick=fit;
el('min').onclick=()=>scale(1/1.35);
el('plus').onclick=()=>scale(1.35);
canvas.onwheel=e=>{e.preventDefault();scale(Math.exp(-Math.max(-1,Math.min(1,e.deltaY*.002))),e.offsetX,e.offsetY)};
function measure(on){
  if(on)choose(false);
  measuring=on;marks=[];el('lengte').hidden=true;
  el('meet').setAttribute('aria-pressed',String(on));
  el('meet').textContent=on?'Annuleer':'Kalibreer';
  canvas.classList.toggle('measure',on);
  tip(on?'Klik het begin van een bekende maat.':'Sleep en scrol om te navigeren. De download bevat de aangevinkte lagen.');
  draw();
}
function choose(on){
  if(on){measure(false);box=null}
  clipping=on;marks=[];
  el('kies').textContent=on?'Annuleer':'Uitsnede';
  el('kies').setAttribute('aria-pressed',String(on));
  el('alles').hidden=!box;
  canvas.classList.toggle('measure',on);
  tip(on?'Klik twee tegenoverliggende hoeken van de uitsnede.':box?'De download bevat het gekozen kader en de aangevinkte lagen.':'De download bevat het volledige blad met de aangevinkte lagen.');
  draw();
}
el('kies').onclick=()=>choose(!clipping);
el('alles').onclick=()=>{box=null;measure(false);choose(false)};
canvas.onpointerdown=e=>{
  if(clipping){
    const p=world(e.offsetX,e.offsetY);
    p[0]=Math.max(0,Math.min(width,p[0]));p[1]=Math.max(0,Math.min(height,p[1]));
    if(!marks.length){marks.push(p);tip('Klik op de tegenoverliggende hoek.');draw();return}
    const q=marks[0];
    if(Math.min(Math.abs(p[0]-q[0]),Math.abs(p[1]-q[1]))<.1)return;
    box=[[Math.min(p[0],q[0]),Math.min(p[1],q[1])],[Math.max(p[0],q[0]),Math.max(p[1],q[1])]];
    choose(false);return;
  }
  if(measuring){
    if(marks.length===2)return;
    const p=world(e.offsetX,e.offsetY);
    if(p[0]<0||p[0]>width||p[1]<0||p[1]>height)return;
    if(marks.length){
      length=Math.hypot(marks[0][0]-p[0],marks[0][1]-p[1]);
      if(length*zoom<5)return;
      el('lengte').hidden=false;el('maat').value='';el('maat').focus();
      tip('Geef de werkelijke afstand op. Controleer ook een tweede maat op de scan.');
    }else tip('Klik het eindpunt van de maat.');
    marks.push(p);draw();
  }else{
    canvas.setPointerCapture(e.pointerId);
    drag=[e.clientX-tx,e.clientY-ty];
  }
};
canvas.onpointermove=e=>{if(drag){tx=e.clientX-drag[0];ty=e.clientY-drag[1];draw()}};
canvas.onpointerup=canvas.onlostpointercapture=canvas.onpointercancel=()=>{drag=null};
el('meet').onclick=()=>measure(!measuring);
el('lengte').onsubmit=e=>{
  e.preventDefault();
  const k=el('maat').valueAsNumber/length;
  if(!(k>=.000001&&k<=1000000)){tip('Controleer de afstand en de eenheid.');return}
  factor=k;measure(false);el('reset').hidden=false;
  tip('Kalibratie toegepast op de download. Controleer een tweede maat.');
};
el('reset').onclick=()=>{factor=1;choose(false);measure(false);el('reset').hidden=true};
window.addEventListener('keydown',e=>{if(e.key==='Escape'){measure(false);choose(false)}});
async function download(dxf){
  const q=new URLSearchParams({lagen:active().map(l=>l.id).join(','),schaal:String(factor)});
  if(box)q.set('kader',box.flat().map(n=>n.toFixed(5)).join(','));
  if(dxf)q.set('dxf','1');
  tip('Zichtbare lagen exporteren…');
  try{
    const response=await fetch(file+'.ifccad?'+q);
    if(!response.ok)throw Error();
    const a=document.createElement('a');
    a.href=URL.createObjectURL(await response.blob());
    a.download=file.replace('/','-')+'-selectie.'+(dxf?'dxf':'ifccad');
    a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);
    tip('Download gemaakt met de gekozen lagen en schaal.');
  }catch{tip('Geen lijnen in de selectie of de boekserver is niet bereikbaar.')}
}
el('save').onclick=()=>download(false);
el('dxf').onclick=()=>download(true);
async function load(){
  if(!/^[a-z0-9-]+\/[a-z0-9-]+$/.test(file))throw Error();
  const [book,id]=file.split('/');
  el('index').href='index.html#'+book;
  document.title=el('titel').textContent=file+' · IFCCAD';
  const volume=Number(params.get('boek'));
  if(volume>=1&&volume<=24&&/^\d{3}$/.test(id)){
    el('bron').href='../wattjes/reeks/index.html#'+volume+'/'+id+'L';
    el('bron').hidden=false;
  }
  const response=await fetch(file+'.ifccad');
  if(!response.ok)throw Error();
  const doc=await response.json();
  const names=['','Tekening','Details','Tekstcontouren','Rand'];
  const colors=['','#132629','#275367','#845732','#87596a'];
  for(const node of doc.data){
    const attrs=node.attributes;
    if(attrs['ifccad::layer']){
      const id=Number(node.path.split('/').pop());
      if(!id)continue;
      const label=document.createElement('label'),on=document.createElement('input');
      on.type='checkbox';on.checked=true;on.onchange=draw;
      label.style.color=colors[id];
      label.append(on,names[id]);
      el('layers').append(label);
      layers.push({id,on,path:new Path2D(),key:node.path,color:colors[id],count:0,label});
    }
    const poly=attrs['ifccad::geom::planarPolyline'];
    if(!poly)continue;
    const layer=layers.find(l=>l.key===attrs['ifccad::entity'].layer);
    layer.count++;
    const path=layer.path;
    path.moveTo(...poly.vertices[0]);
    for(const [x,y] of poly.vertices){
      path.lineTo(x,y);
      width=Math.max(width,x);height=Math.max(height,y);
    }
    path.closePath();
  }
  for(const l of layers){
    l.label.append(' ('+format(l.count)+')');
    l.on.disabled=!l.count;
    l.on.checked=!!l.count;
  }
  if(!width||!height){tip('Geen lijnwerk op dit blad.');return}
  fit();tip('Klik op een laag om deze te verbergen. Controleer de schaal vóór gebruik.');
}
load().catch(()=>tip('Open dit CAD-blad via het lokale tekeningenregister.'));
