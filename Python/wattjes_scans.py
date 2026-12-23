"""Herken de scans van de tien delen. De ruwe uitvoer per scan is hervatbaar."""
import argparse
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import time

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'wattjes' / 'reeks'
CACHE = ROOT / 'output' / 'wattjes'
cv2.setNumThreads(1)
os.environ['OMP_THREAD_LIMIT'] = '1'


def inventory():
    books = {}
    for volume in range(1, 11):
        files = sorted(ROOT.glob(f'Prof. J.G. Wattjes Deel {volume} */*.png'))
        first = 1 if volume in (2, 3, 4, 5) else 0
        count = [148,98,232,205,118,157,90,112,181,178][volume-1]
        if [int(f.stem[-3:]) for f in files] != list(range(first, first+count)):
            raise ValueError(f'Controleer de bronreeks van deel {volume}.')
        books[volume] = files
    return books


def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_bytes(content if isinstance(content, bytes) else content.encode())
    temp.replace(path)


def key(volume, path):
    return f'{volume:02}/{path.stem[-3:]}'


def ranges(gray):
    h,w = gray.shape
    if w < h:
        return [[0,0,w,h]]
    # Vind het papier boven de donkere ondergrond, daarna de schaduw van de boekrug.
    small = cv2.resize(gray,(w//4,h//4),interpolation=cv2.INTER_AREA)
    bright = small > 167
    ys = np.where(bright.mean(axis=1)>.48)[0]
    xs = np.where(bright.mean(axis=0)>.44)[0]
    if len(ys) < h*.13 or len(xs) < w*.13:
        return [[0,0,w//2,h],[w//2,0,w,h]]
    top,bottom = int(ys[0])*4, int(ys[-1]+1)*4
    left,right = int(xs[0])*4,int(xs[-1]+1)*4
    center = (left+right)//2
    band = round(w*.044)
    middle = gray[top+80:bottom-80,center-band:center+band]
    # Tekst en dunne lijnen hebben weinig invloed op het lichte percentiel.
    score = np.percentile(middle[::5],78,axis=0)
    score = np.convolve(score,[.2]*5,mode='valid')
    fold = center-band+int(score.argmin())+2 if np.median(score)-score.min()>13 else center
    return [[max(0,left-12),max(0,top-12),fold,min(h,bottom+12)],
            [fold,max(0,top-12),min(w,right+12),min(h,bottom+12)]]


def ocr(gray, scale=1.75, psm=3, lang='nld'):
    # Normaliseer het papier, maar behoud kleine letters en dunne maatstrepen.
    gray = cv2.resize(gray,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC)
    gray = cv2.convertScaleAbs(np.maximum(gray,38),alpha=1.45,beta=-55)
    data = cv2.imencode('.pgm',gray)[1].tobytes()
    run = subprocess.run(['tesseract','stdin','stdout','-l',lang,'--dpi','300','--psm',str(psm),
                          'quiet','tsv'],input=data,stdout=subprocess.PIPE,check=True,timeout=240)
    words = []
    for line in run.stdout.decode().splitlines()[1:]:
        fields = line.split('\t',11)
        if len(fields)!=12 or fields[0]!='5' or not fields[-1].strip():
            continue
        coords = [round(int(a)/scale) for a in fields[6:10]]
        words.append([*map(int,fields[2:5]),*coords,round(float(fields[10])),fields[11]])
    return words


def recognize(item):
    volume,path = item
    ident = key(volume,path)
    target = CACHE/'ocr'/(ident+'.json')
    if target.exists():
        return
    gray = cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
    if gray is None:
        raise ValueError(path)
    pages=[]
    for box in ranges(gray):
        x,y,r,b=box
        sub=gray[y:b,x:r]
        # Negeer uitsluitend de donkere buitenrand rond het papier.
        for axis in (0,1):
            good=np.where((sub>158).mean(axis=axis)>.45)[0]
            if len(good)<sub.shape[1-axis]*.5:
                continue
            lo,hi=int(good[0]),int(good[-1])+1
            if axis==0:
                x+=lo
                sub=sub[:,lo:hi]
            else:
                y+=lo
                sub=sub[lo:hi,:]
        words=ocr(sub)
        for word in words:
            word[3]+=x
            word[4]+=y
        pages.append(dict(box=box,words=words))
    atomic(target,json.dumps(dict(size=gray.shape[::-1],pages=pages),ensure_ascii=False,separators=(',',':')))
    print(ident,*(len(p['words']) for p in pages),flush=True)


def process(fn, jobs=5, volumes=None):
    books=inventory()
    items=[(v,f) for v in (volumes or books) for f in books[v]]
    start=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        futures={pool.submit(fn,item):item for item in items}
        errors=[]
        for future in concurrent.futures.as_completed(futures):
            try:
                future.result()
            except Exception as exc:
                errors.append(futures[future])
                print('FOUT',futures[future],repr(exc),flush=True)
    print(f'{len(items)} scans in {time.monotonic()-start:.1f} seconden, {len(errors)} fouten.',flush=True)
    if errors:
        raise SystemExit(1)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs',type=int,default=5)
    parser.add_argument('delen',nargs='*',type=int,choices=range(1,11))
    args=parser.parse_args()
    process(recognize,args.jobs,args.delen)
