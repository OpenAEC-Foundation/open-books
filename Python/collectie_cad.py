"""Vectoriseer het oorspronkelijke drukwerk en bewaar bewerkbare IFCCAD-polylijnen."""
import argparse
import concurrent.futures
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import itertools
from xml.sax.saxutils import escape

import cv2
import numpy as np
import orjson as js

from collectie import read_ocr, BOOKS, ROOT, OUT, CACHE, sources, atomic, rotation
from wattjes_vector import ink
from wattjes_scans import inventory as wattjes

CAD=ROOT/'ifc-cad'
LAYERS=['0','TEKENING','DETAIL','TEKSTCONTOUR','RAND']
BASE='/cad/d1'
cv2.setNumThreads(1)


def inventory():
    for path in sorted((ROOT/'wattjes/deel-01/svg').glob('*.svg')):
        yield 'wattjes-01-figuren',path.stem,path,None
    for path in sorted((ROOT/'wattjes/reeks/platen').glob('*.svg')):
        yield 'wattjes-10-platen',path.stem,path,None
    for book in BOOKS:
        for i,path in enumerate(sources(book),1):
            ident=f'{i:03}'
            yield book,ident,path,CACHE/'ocr'/book/(ident+'.json')
    for v,files in wattjes().items():
        for path in files:
            ident=path.stem[-3:]
            yield f'wattjes-{v:02}',ident,path,ROOT/f'output/wattjes/ocr/{v:02}/{ident}.json'


def cad_prefix(key,count):
    drawing={'lengthUnit':'mm','nextBlockId':1,'nextEntityId':count+1,'nextLayerId':len(LAYERS),
             'nextLayoutId':2,'nextLinePatternId':1,'nextAnnotationScaleId':1,
             'nextExternalSourceId':1,'nextUcsId':1,'nextModelWindowId':1,'profileVersion':'0.15.0'}
    refs={'model':BASE+'/layout/1','linePattern0':BASE+'/linePattern/0'}
    layers=[]
    for i,name in enumerate(LAYERS):
        path=BASE+'/layer/'+str(i)
        refs['layer'+str(i)]=path
        style=dict(color={'kind':'Foreground'},opacity=1.,linePattern=BASE+'/linePattern/0',lineWeight=.05)
        layers.append(dict(path=path,attributes={'ifccad::layer':dict(appearance=style,name=name)}))
    table=[dict(path=BASE,children=refs,attributes={'ifccad::drawing':drawing}),
           dict(path=refs['linePattern0'],attributes={'ifccad::linePattern':dict(name='Continuous',pattern=[])}),
           dict(path=refs['model'],children={str(i):f'{BASE}/e{i+1}' for i in range(count)},
                attributes={'ifccad::layout':dict(kind='Model',tabIndex=0)}),*layers]
    header=dict(id='open-books-'+key,ifcxVersion='ifcx_alpha',dataVersion='0.1.0',
                author='Open Books',timestamp=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
    doc=dict(header=header,imports=[dict(uri='urn:example:ifccad:0.15.0')],schemas={},data=table)
    return js.dumps(doc)[:-2]


def entity(layer):
    appearance={k:dict(mode='ByLayer') for k in ['color','opacity','linePattern','lineWeight']}
    return {'ifccad::entity':dict(appearance=appearance,layer=BASE+'/layer/'+str(layer)),
            'ifccad::geom::placement':dict(origin=[0,0,0],xAxis=[1,0,0],yAxis=[0,1,0])}


def trace_scan(book,ident,path,ocr):
    if path.suffix=='.svg':
        data=subprocess.check_output(['rsvg-convert','-z','2','-b','white',str(path)])
        img=cv2.imdecode(np.frombuffer(data,np.uint8),0)
        return (img<160).astype('uint8'),None
    img=cv2.imread(str(path),0)
    if img is None:raise ValueError(path)
    img=np.ascontiguousarray(np.rot90(img,-rotation(book,int(ident))//90))
    # De JPEG-randen in de Vandepitte-reeks worden bij lokaal oprekken
    # van het contrast als rechthoeken rond elk woord herkend.
    if book=='staal' and ident in ('001','179'):
        img=cv2.GaussianBlur(img,(7,7),1.25)
    if book.startswith('vandepitte-') or book=='bosboom':
        img=cv2.GaussianBlur(img,(3,3),.68)
    if book=='gugel-platen':
        img=cv2.GaussianBlur(img,(3,3),.87)
    if book=='gugel-platen':
        bg=cv2.dilate(img,np.ones((25,25),np.uint8))
        img=cv2.divide(img,bg,scale=255)
        img=cv2.convertScaleAbs(img,alpha=1.28,beta=-71)
    if book=='vandepitte-1' and int(ident) in (560,564,565,566,567):
        # Zeer fijne grafiekrasters. Eén extra halve pixel houdt de polylijn
        # bij de kruising van twee dunne lijnen open aan de binnenkant.
        enlarged=cv2.resize(img,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
        mask=cv2.adaptiveThreshold(enlarged,1,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY_INV,49,17)
        mask=cv2.dilate(mask,np.ones((2,2),np.uint8))
    else:
        mask=ink(img).astype('uint8')
    data=read_ocr(ocr)
    assert data['size']==[img.shape[1],img.shape[0]],(book,ident,data['size'],img.shape)
    area=np.zeros_like(img)
    for p in data['pages']:
        for block,para,line,x,y,w,h,conf,s in p['words']:
            if conf>=53 and len(s)>1 and h<75:
                area[max(y-2,0):y+h+2,max(x-1,0):x+w+1]=1
    return mask,area


def contours(mask,area,photo=False):
    H,W=mask.shape
    lines=[]
    for c in cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)[0]:
        x,y,w,h=cv2.boundingRect(c)
        if photo and w+h<15:continue
        if w*h<10 or cv2.contourArea(c)<3:continue
        if w>W*.95 and h>H*.95 and cv2.contourArea(c)>W*H*.89:continue
        curve=cv2.approxPolyDP(c,.94,True).reshape(-1,2)
        if len(curve)<3:
            curve=cv2.approxPolyDP(c,.34,True).reshape(-1,2)
            if len(curve)<3:continue
        if area is not None and (x+w<W*.023 or x>W*.977 or y+h<H*.02 or y>H*.98):
            layer=4
        elif area is not None and h<=134 and w<=200 and area[min((2*y+h)//4,H//2-1),min((2*x+w)//4,W//2-1)]:
            layer=3
        else:
            layer=1 if max(w,h)>50 else 2
        lines.append((layer,curve))
    return lines


def encode(key,lines,width,height,svg):
    chunks=[cad_prefix(key,len(lines))]
    svgparts=[]
    styles=[js.dumps(entity(k))[:-1]+b',"ifccad::geom::planarPolyline":{"closed":true,"vertices":' for k in range(len(LAYERS))]
    counts=[0]*len(LAYERS)
    for i,(layer,curve) in enumerate(lines,1):
        counts[layer]+=1
        if svg:
            nums=js.dumps(curve,option=js.OPT_SERIALIZE_NUMPY)
            svgparts.append(b'M'+nums[2:-2].replace(b'],[',b' ')+b'Z')
        curve[:,1]=height-curve[:,1]
        vertices=js.dumps((curve/20).tolist())
        chunks.extend([b',{"path":"/cad/d1/e'+str(i).encode()+b'","attributes":',styles[layer],vertices,b'}}}'])
    chunks.append(b']}')
    if svg:
        tag=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{width/2:g}" height="{height/2:g}" viewBox="0 0 {width} {height}">'
             f'<title>Open Books · {escape(key)}</title>')
        if svgparts:tag+='<path fill-rule="evenodd" d="'+b''.join(svgparts).decode()+'"/>'
        atomic(svg,tag+'</svg>\n')
    return b''.join(chunks),counts


def convert(item):
    book,ident,path,ocr=item
    key=book+'/'+ident
    target=CAD/(key+'.ifccad')
    meta=CACHE/'cad'/(key+'.json')
    svg=None if book.startswith('wattjes') else OUT/'svg'/(key+'.svg')
    if meta.exists() and target.exists() and (not svg or svg.exists()):return
    if ocr and not ocr.exists():return
    mask,area=trace_scan(book,ident,path,ocr)
    lines=contours(mask,area,book=="gugel-platen")
    height,width=mask.shape
    data,counts=encode(book+'-'+ident,lines,width,height,svg)
    atomic(target,data)
    record=dict(source=path.relative_to(ROOT).as_posix(),size=[width/2,height/2],layers=counts,
                vertices=sum(len(c) for _,c in lines),bytes=len(data))
    atomic(meta,js.dumps(record))
    print(key,len(lines),record['vertices'],len(data),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('boeken',nargs='*')
    opts=ap.parse_args()
    items=[item for item in inventory() if not opts.boeken or item[0] in opts.boeken]
    with concurrent.futures.ProcessPoolExecutor(opts.jobs) as pool:
        futures={pool.submit(convert,item):item for item in items}
        for f in concurrent.futures.as_completed(futures):
            if f.exception():print('FOUT',futures[f][:2],repr(f.exception()),flush=True)
