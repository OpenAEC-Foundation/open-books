"""Vergelijk gerenderde vectoren met het lijnwerk van de bron op kwartschaal."""
import argparse
import json
import subprocess
from xml.etree import ElementTree as ET
import cv2
import numpy as np
from wattjes_scans import CACHE, OUT, atomic, key, process

def check(item):
    v,f=item
    ident=key(v,f)
    svg=OUT/'svg'/(ident+'.svg')
    proof=CACHE/'beeldproef'/(ident+'.json')
    if proof.exists():return
    gray=cv2.imread(str(f),0)
    h,w=gray.shape
    tree=ET.parse(svg)
    assert tree.getroot().attrib['viewBox']==f'0 0 {w} {h}'
    assert set(el.tag.split('}')[-1] for el in tree.iter())=={'svg','title','g','path'}
    b=subprocess.check_output(['rsvg-convert','-b','white','-w',str(w//4),'-h',str(h//4),svg])
    im=cv2.imdecode(np.frombuffer(b,dtype=np.uint8),0)
    g=cv2.resize(gray,(w//4,h//4),interpolation=cv2.INTER_AREA)
    t,r=g.shape
    crop=np.s_[int(t*.138):int(t*.79),int(r*.13):int(r*.87)]
    a=g[crop].astype(float)
    a=cv2.blur(a,(13,13))-a
    mask=a>25
    ratio=(im[crop][mask]<240).mean() if mask.any() else 0
    data=[round(float(ratio),4),int(mask.sum()),round(float((im<230).mean()),4),len(tree.findall('.//{*}path'))]
    atomic(proof,json.dumps(data))
    print(ident,*data,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('delen',nargs='*',type=int)
    args=ap.parse_args()
    process(check,args.jobs,args.delen)
