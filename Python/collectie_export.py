"""Lokale uitsneden en DXF-uitwisseling uit dezelfde opgeslagen IFCCAD-polylijnen."""
import json
import re
from urllib.parse import parse_qs

from collectie import BOOKS, ROOT

CAD=ROOT/'ifc-cad'
GEOM='ifccad::geom::planarPolyline'


def cad_file(name):
    if not re.fullmatch(r'[a-z0-9-]+/[0-9a-z-]+\.ifccad',name):
        return None
    book=name.split('/')[0]
    if book not in BOOKS and not re.fullmatch('wattjes-(?:0[1-9]|10)(?:-platen|-figuren)?',book):
        return None
    path=CAD/name
    return path if path.is_file() else None


def clip(poly,rect):
    x,y,r,b=rect
    for axis,limit,sign in [(0,x,1),(0,r,-1),(1,y,1),(1,b,-1)]:
        if not poly:return []
        prev=poly[-1]
        output=[]
        for point in poly:
            inside=(point[axis]-limit)*sign>=0
            if inside!=((prev[axis]-limit)*sign>=0):
                k=(limit-prev[axis])/(point[axis]-prev[axis])
                mid=[0.,0.]
                mid[axis]=limit
                mid[1-axis]=round(prev[1-axis]+k*(point[1-axis]-prev[1-axis]),6)
                if not output or mid!=output[-1]:output.append(mid)
            if inside and (not output or output[-1]!=point):output.append(point)
            prev=point
        if len(output)>1 and output[-1]==output[0]:output.pop()
        poly=output
    if len(poly)<3:return []
    return [[round(px-x,6),round(py-y,6)] for px,py in poly]


def select(doc,rect=None,layers=None,scale=1.):
    fixed=[]
    lines=[]
    for node in doc['data']:
        attrs=node['attributes']
        if GEOM not in attrs:
            fixed.append(node)
            continue
        layer=attrs['ifccad::entity']['layer'].rsplit('/',1)[1]
        if layers is not None and layer not in layers:continue
        coords=attrs[GEOM]['vertices']
        if rect:coords=clip(coords,rect)
        if scale!=1.:coords=[[x*scale,y*scale] for x,y in coords]
        if coords:
            node['path']=f'/cad/d1/e{len(lines)+1}'
            attrs[GEOM]['vertices']=coords
            lines.append(node)
    if not lines:raise ValueError('Geen lijnwerk in deze uitsnede.')
    for node in fixed:
        attrs=node['attributes']
        if 'ifccad::layout' in attrs:
            node['children']={str(i):p['path'] for i,p in enumerate(lines)}
        if 'ifccad::drawing' in attrs:attrs['ifccad::drawing']['nextEntityId']=len(lines)+1
    doc['data']=fixed+lines
    doc['header']['id']+='-uitsnede' if rect else '-selectie'
    return doc


def dxf(doc):
    layers={p['path']:p['attributes']['ifccad::layer']['name'] for p in doc['data'] if 'ifccad::layer' in p['attributes']}
    out=['0','SECTION','2','HEADER','9','$ACADVER','1','AC1015','9','$INSUNITS','70','4',
         '0','ENDSEC','0','SECTION','2','TABLES','0','TABLE','2','LAYER','70',str(len(layers))]
    for name in layers.values():
        out+=['0','LAYER','2',name,'70','0','62','7','6','CONTINUOUS']
    out+=['0','ENDTAB','0','ENDSEC','0','SECTION','2','ENTITIES']
    for node in doc['data']:
        attrs=node['attributes']
        if GEOM not in attrs:continue
        layer=layers[attrs['ifccad::entity']['layer']]
        poly=attrs[GEOM]['vertices']
        out+=['0','LWPOLYLINE','100','AcDbEntity','8',layer,'100','AcDbPolyline','90',str(len(poly)),'70','1']
        for x,y in poly:out+=['10',str(x),'20',str(y)]
    out+=['0','ENDSEC','0','EOF','']
    return '\r\n'.join(out).encode('ascii')


def export(path,query):
    params=parse_qs(query)
    doc=json.loads(path.read_bytes())
    name=path.parent.name+'-'+path.stem
    layers=None
    rect=None
    scale=1.
    if 'lagen' in params:
        chosen=params['lagen'][0]
        if not re.fullmatch(r'[1-4](?:,[1-4]){0,3}',chosen):
            raise ValueError('Ongeldige laagkeuze')
        layers=set(chosen.split(','))
    if 'schaal' in params:
        scale=float(params['schaal'][0])
        if not .000001<=scale<=1000000:raise ValueError('Ongeldige schaal')
    if 'kader' in params:
        val=params['kader'][0]
        if not re.fullmatch(r'\d{1,6}\.\d{5}(?:,\d{1,6}\.\d{5}){3}',val):
            raise ValueError('Ongeldig kader')
        rect=tuple(map(float,val.split(',')))
        if rect[2]<=rect[0] or rect[3]<=rect[1]:raise ValueError('Ongeldig kader')
    if 'box' in params:
        val=params['box'][0]
        if not re.fullmatch(r'[0-9]{1,6}(?:,[0-9]{1,6}){4}',val):raise ValueError('Ongeldige uitsnede')
        x,y,w,h,height=map(int,val.split(','))
        rect=(x/10,(height-y-h)/10,(x+w)/10,(height-y)/10)
        name+='-'+val.replace(',','-')
    if rect or layers is not None or scale!=1.:
        doc=select(doc,rect,layers,scale)
        if not rect:name+='-selectie'
    if params.get('dxf')==['1']:return name+'.dxf',dxf(doc)
    return name+'.ifccad',json.dumps(doc,separators=(',',':')).encode()
