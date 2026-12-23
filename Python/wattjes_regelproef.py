"""Herlees verdachte tekstregels met een tweede Nederlands herkenningsmodel."""
import argparse
import collections
import itertools
import json
import os
from pathlib import Path
import re
from statistics import median

import cv2
import numpy as np
from wattjes_scans import CACHE, atomic, key, ocr, process


def bounds(group):
    return min(w[3] for w in group),min(w[4] for w in group),max(w[3]+w[5] for w in group),max(w[4]+w[6] for w in group)


def lines(words):
    for line, tokens in itertools.groupby(words,lambda w:tuple(w[:3])):
        band=[]
        for token in tokens:
            # Tesseract voegt soms bijschrift en lopende tekst op dezelfde hoogte samen.
            if band and (token[3]-band[-1][3]-band[-1][5]>37 or abs((token[4]+token[6]/2)-
                         (band[-1][4]+band[-1][6]/2))>14):
                yield band
                band=[]
            band.append(token)
        if band:
            yield band


def quality(words):
    return sum(w[7]*len(w[8]) for w in words)/max(1,sum(len(w[8]) for w in words))


def candidates(page):
    for i,words in enumerate(lines(page['words'])):
        x,y,r,b=bounds(words)
        if not (9<=b-y<=34 and 70<r-x<=1100):
            continue
        text=' '.join(w[-1] for w in words)
        q=quality(words)
        if len(re.findall('[A-Za-z]',text))<7 or q<32:
            continue
        if q<79 or re.search(r'\b[a-z]{21,}\b|\b[Ff][iılj]?g[. ]+\d+|\d[!?]/|\d[¼½¾]|\b[ck]?m[?‘’]',text):
            yield i,(x,y,r,b),words


def proof(item):
    volume,path=item
    ident=key(volume,path)
    source=CACHE/'ocr'/(ident+'.json')
    result=CACHE/'controle'/(ident+'.json')
    if not source.exists() or result.exists():
        return
    record=json.loads(source.read_text())
    batch=[(s,i,box,words) for s,page in enumerate(record['pages']) for i,box,words in candidates(page)]
    fixes={}
    if batch:
        gray=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        for start in range(0,len(batch),24):
            rows=batch[start:start+24]
            sheet=np.full((48*len(rows),max(r-x for _,_,(x,y,r,b),_ in rows)+42),255,np.uint8)
            for k,(_,_,(x,y,r,b),_) in enumerate(rows):
                crop=gray[max(y-3,0):b+3,max(x-3,0):r+3]
                h,w=crop.shape
                z=k*48+(48-h)//2
                sheet[z:z+h,18:18+w]=crop
            found=collections.defaultdict(list)
            for word in ocr(sheet,scale=2,psm=6):
                found[int((word[4]+word[6]/2)//48)].append(word)
            for k,(side,i,box,orig) in enumerate(rows):
                if not found[k]:
                    continue
                new=' '.join(w[-1] for w in found[k])
                if new!=' '.join(w[-1] for w in orig):
                    fixes[f'{side}:{i}']=[round(quality(found[k])),new]
    atomic(result,json.dumps(fixes,ensure_ascii=False))
    print(ident,len(batch),len(fixes),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jobs',type=int,default=3)
    ap.add_argument('--model',type=Path,required=True)
    ap.add_argument('delen',nargs='*',type=int)
    args=ap.parse_args()
    os.environ['TESSDATA_PREFIX']=str(args.model.resolve())
    process(proof,args.jobs,args.delen)
