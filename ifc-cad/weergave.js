'use strict';
const byId=id=>document.getElementById(id);
const fmt=n=>n.toLocaleString('nl-NL');
const band=byId('band'),filter=byId('filter');
let files=[],total=0,start=0;
const size=15;
for(const [slug,book] of Object.entries(banden)){
  band.add(new Option(book.title+' ('+book.files.length+')',slug));
  total+=book.count;
  for(const [id,name,svg,count,bytes,ok,caption=''] of book.files){
    files.push({slug,id,name,svg,count,bytes,ok,book,caption,search:[slug,id,name,book.title,caption].join(' ').toLowerCase()});
  }
}
byId('stand').textContent=fmt(files.length)+' van '+fmt(total)+' bestanden · '+fmt(files.filter(f=>f.ok).length)+' technisch gecontroleerd';
if(location.hash)band.value=location.hash.slice(1);
function link(parent,label,href,save){
  const a=document.createElement('a');
  a.textContent=label;a.href=href;
  if(save)a.download=save;
  parent.append(a);
}
function row(item){
  const {slug,id,name,svg,count,bytes,book,caption}=item;
  const li=document.createElement('li'),img=new Image(),info=document.createElement('div'),actions=document.createElement('span');
  img.alt='';img.loading='lazy';img.src='../'+svg;
  const b=document.createElement('b');
  b.textContent=(slug.endsWith('-figuren')?'Fig. ':slug==='wattjes-10-platen'?'Plaat ':'Scan ')+id+' · '+book.title;
  const source=document.createElement('small'),stats=document.createElement('small');
  source.textContent=caption?caption+' · '+name:name;
  stats.textContent=(count?fmt(count)+' polylijnen':'Geen contouren')+' · '+fmt(Math.round(bytes/1000))+' kB';
  info.append(b,source,stats);
  const path=slug+'/'+id+'.ifccad',stem=slug+'-'+id;
  if(location.protocol==='http:')link(actions,'CAD-lagen','blad.html?blad='+slug+'/'+id+'&boek='+book.id);
  link(actions,'IFCCAD ↓',path,stem+'.ifccad');
  if(location.protocol==='http:')link(actions,'DXF ↓',path+'?dxf=1',stem+'.dxf');
  link(actions,'SVG ↗','../'+svg);
  if(book.ready&&!slug.endsWith('-figuren')&&slug!=='wattjes-10-platen')link(actions,'In boek','../wattjes/reeks/index.html#'+book.id+'/'+id+'L');
  li.append(img,info,actions);
  return li;
}
function render(){
  const q=filter.value.toLowerCase().trim().split(/\s+/);
  const hits=files.filter(f=>(!band.value||f.slug===band.value)&&q.every(s=>f.search.includes(s)));
  const list=hits.slice(start,start+size);
  byId('rijen').replaceChildren(...list.map(row));
  byId('lijststand').textContent=hits.length?fmt(start+1)+'–'+fmt(start+list.length)+' van '+fmt(hits.length):'Geen bestanden';
  byId('vorige').disabled=!start;
  byId('volgende').disabled=start+size>=hits.length;
}
band.onchange=()=>{history.replaceState(null,'','#'+band.value);start=0;render()};
filter.oninput=()=>{start=0;render()};
document.querySelector('form').onsubmit=e=>e.preventDefault();
byId('vorige').onclick=()=>{start-=size;render()};
byId('volgende').onclick=()=>{start+=size;render()};
render();
