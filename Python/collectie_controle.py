"""Vergelijk per blad de CAD-gegevens met hun bron, SVG en laagverdeling."""
import argparse, gc, time, sys, hashlib
import xml.etree.ElementTree as ET
import orjson as js
from collectie import ROOT, CACHE, OUT, atomic
from collectie_cad import BASE, CAD, LAYERS, inventory
from collectie_export import GEOM


def svgfile(book,ident,source):
    if source.suffix=='.svg':return source
    if book.startswith('wattjes-'):return ROOT/'wattjes/reeks/svg'/book[8:]/(ident+'.svg')
    return OUT/'svg'/book/(ident+'.svg')


def check(item):
    book,ident,source,ocr=item
    key=book+'/'+ident
    target=CAD/(key+'.ifccad')
    meta=CACHE/'cad'/(key+'.json')
    stamp=CACHE/'controle'/(key+'.json')
    svg=svgfile(book,ident,source)
    if not meta.exists():return False
    version=[file.stat().st_mtime_ns for file in (target,meta,svg,source)]
    if stamp.exists() and js.loads(stamp.read_bytes())['version']==version:return True
    stats=js.loads(meta.read_bytes())
    raw=target.read_bytes()
    assert stats['source']==source.relative_to(ROOT).as_posix()
    assert len(raw)==stats['bytes']
    doc=js.loads(raw)
    assert doc['header']['id']=='open-books-'+book+'-'+ident
    drawing,pattern,model,*objects=doc['data']
    config=drawing['attributes']['ifccad::drawing']
    assert config['lengthUnit']=='mm' and config['profileVersion']=='0.15.0'
    assert drawing['children']['model']==model['path'] and pattern['path']==drawing['children']['linePattern0']
    layers={p['path']:i for i,p in enumerate(objects[:len(LAYERS)])}
    assert [p['attributes']['ifccad::layer']['name'] for p in objects[:len(LAYERS)]]==LAYERS
    paths=objects[len(LAYERS):]
    refs=model['children']
    assert len(paths)==len(refs)==config['nextEntityId']-1
    counts=[0]*len(LAYERS)
    width,height=stats['size']
    xmax,ymax=width/10,height/10
    total=0
    for i,p in enumerate(paths):
        assert p['path']==refs[str(i)]==f'{BASE}/e{i+1}'
        attrs=p['attributes']
        counts[layers[attrs['ifccad::entity']['layer']]]+=1
        g=attrs[GEOM]
        points=g['vertices']
        assert g['closed'] and len(points)>=3
        total+=len(points)
        for x,y in points:assert 0<=x<=xmax and 0<=y<=ymax
    assert total==stats['vertices'] and counts==stats['layers']
    root=ET.parse(svg).getroot()
    assert root.tag=='{http://www.w3.org/2000/svg}svg'
    factor=1 if book.startswith('wattjes-') else 2
    assert list(map(float,root.get('viewBox').split()))==[0,0,width*factor,height*factor]
    if factor==2:
        assert sum(p.get('d').count('M') for p in root.iter('{http://www.w3.org/2000/svg}path'))==len(paths)
    atomic(stamp,js.dumps(dict(version=version,sha256=hashlib.sha256(raw).hexdigest())))
    return True


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--volgen',action='store_true')
    a=parser.parse_args()
    gc.disable()
    items=list(inventory())
    todo=items
    errors=0
    while todo:
        remaining=[]
        for item in todo:
            try:
                if not check(item):remaining.append(item)
            except Exception as exc:
                print('FOUT',item[:2],repr(exc),flush=True)
                errors+=1
        todo=remaining
        print(len(items)-len(todo)-errors,'gecontroleerd,',len(todo),'open,',errors,'fouten',flush=True)
        if not todo or not a.volgen:break
        time.sleep(20)
    sys.exit(bool(todo or errors))
