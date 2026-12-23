"""Vectoriseer inkt op het volledige scanvlak en op afgebakende figuren van deel I."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np

from wattjes_scans import CACHE, OUT, ROOT, atomic, inventory, key, process


def ink(gray):
    """Scheid lijnen van de papierkleur, ook in de schaduw van de boekrug."""
    # De banden en de vergulde omslagletters hebben een tegengestelde polariteit.
    if np.mean(gray>165)<.12 and np.median(gray)<105:
        gray=255-gray
    # Lokale lichte achtergrond zonder fijne lijnen, plus een tweede schaal voor
    # volle vlakken. Gebruik een lage drempel om arceringen en maatlijnen te houden.
    background=cv2.morphologyEx(gray,cv2.MORPH_CLOSE,np.ones((13,13),np.uint8))
    soft=cv2.blur(background,(13,13))
    detail=cv2.subtract(soft,gray)
    broad=cv2.blur(gray,(61,61))
    strength=cv2.max(detail,cv2.subtract(cv2.subtract(broad,gray),18))
    peak=cv2.dilate(strength,np.ones((5,5),np.uint8))
    # Interpoleer vóór de drempel. Bij een zwakke lijn mag de lokale drempel
    # lager liggen dan naast een zware letter. Laat ook halve pixels meetellen.
    threshold=np.maximum(peak*.42,22).astype(np.uint8)
    return (cv2.resize(strength,None,fx=2,fy=2,interpolation=cv2.INTER_CUBIC)
            > cv2.resize(threshold,None,fx=2,fy=2))


def trace(mask, label, turn=0):
    h,w=mask.shape
    pbm=f'P4\n{w} {h}\n'.encode()+np.packbits(mask,axis=1).tobytes()
    run=subprocess.run(['potrace','-s','-t','6','-a','0.9','-O','0.35','-u','5','-o','-','-'],
                       input=pbm,stdout=subprocess.PIPE,check=True,timeout=120)
    source=run.stdout.decode('ascii')
    paths=source[source.index('<g '):source.rindex('</svg>')].strip()
    paths=f'<g transform="scale(.5)">{paths}</g>'
    w,h=w//2,h//2
    if turn==90:
        paths=f'<g transform="translate({h},0) rotate(90)">{paths}</g>'
        w,h=h,w
    markup=(f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<title>J.G. Wattjes · {label}</title>\n{paths}\n</svg>\n')
    ET.fromstring(markup)
    return markup


def scan_vector(item):
    volume,path=item
    ident=key(volume,path)
    dest=OUT/'svg'/(ident+'.svg')
    if dest.exists():
        return
    gray=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
    mask=ink(gray)
    svg=trace(mask,f'Deel {volume}, scan {ident[-3:]}')
    atomic(dest,svg)
    print(ident,round(mask.mean(),5),svg.count('<path'),len(svg),flush=True)


def figures():
    directory=ROOT/'wattjes'/'deel-01'
    collection=json.loads((directory/'tekeningen.json').read_text())
    photos={'168','169','178','179','183','184','185'}
    scans=inventory()[1]
    current=None
    for number,drawing in collection.items():
        if number in photos:
            continue
        scan=drawing['page']//2+10
        if current!=scan:
            gray=cv2.imread(str(scans[scan]),cv2.IMREAD_GRAYSCALE)
            current=scan
        parts=[]
        for img in drawing['images']:
            x,y,w,h=img['rect']
            crop=gray[y:y+h,x:x+w]
            mask=ink(crop)
            if 'clip' in img:
                region=np.zeros(mask.shape,np.uint8)
                cv2.fillPoly(region,[2*np.array(img['clip'],np.int32)],1)
                mask &= region.astype(bool)
            if img.get('rotate')==90:
                mask=np.rot90(mask,3)
            parts.append(mask)
        width=max(a.shape[1] for a in parts)
        merged=[]
        for a in parts:
            extra=width-a.shape[1]
            merged.append(np.pad(a,((0,0),(extra//2,extra-extra//2))))
        mask=np.vstack(merged)
        svg=trace(mask,f'Deel I, fig. {number}')
        if '<path' not in svg:
            raise ValueError(f'Lege figuur {number}')
        atomic(directory/'svg'/f'{number}.svg',svg)
    print(len(collection)-len(photos),'tekeningen als SVG,',len(photos),'foto’s op de scan.')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--figuren',action='store_true')
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('delen',nargs='*',type=int)
    args=ap.parse_args()
    if args.figuren:
        figures()
    else:
        process(scan_vector,args.jobs,args.delen)
