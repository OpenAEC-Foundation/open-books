"""Herken kleine bijschriften naast en onder tekeningen, ook op gedraaide platen."""
import argparse
from collections import defaultdict
import json
import re
import cv2
import numpy as np
from wattjes_regelproef import quality,lines,bounds
from wattjes_scans import CACHE, atomic, process, ocr, key, inventory
from wattjes_reeks import number


def bands(crop):
    # De onderste regel van een plaat en de bijschriften worden niet altijd
    # als tekst herkend. Zoek groepen kleine, onderling uitgelijnde tekens.
    binary=cv2.adaptiveThreshold(crop,255,cv2.ADAPTIVE_THRESH_MEAN_C,cv2.THRESH_BINARY_INV,31,16)
    _,_,stats,_=cv2.connectedComponentsWithStats(binary)
    x,y,w,h,area=stats.T
    valid=(h>=6)&(h<=18)&(w<=28)&(w>=2)&(area>=9)&(area<234)
    letters=stats[valid]
    if len(letters)<3:return
    mask=np.zeros_like(crop)
    for x,y,w,h,a in letters.tolist():
        mask[y+h//2-2:y+h//2+2,x:x+w]=255
    mask=cv2.dilate(mask,np.ones((3,15),np.uint8))
    _,_,groups,_=cv2.connectedComponentsWithStats(mask)
    for x,y,w,h,a in groups[1:].tolist():
        if w<37 or not 6<=h<=18 or a<w*4:continue
        chars=letters[(letters[:,0]>=x)&(letters[:,0]<x+w)&(letters[:,1]+letters[:,3]//2>=y)&(letters[:,1]+letters[:,3]//2<y+h)]
        if len(chars)<4 or len(chars)<w*.052:continue
        if np.median(chars[:,3])>14 or np.std(chars[:,1]+chars[:,3]*.5)>3:continue
        top=int(chars[:,1].min());bottom=int((chars[:,1]+chars[:,3]).max())
        yield max(0,x-3),max(0,top-4),min(crop.shape[1],x+w+5),min(crop.shape[0],bottom+4)


def get_candidates(gray,record,v,n):
    for side,page in enumerate(record['pages']):
        no=number(v,n,side)
        if no is None or v==1 and no<=82:continue
        orig=[bounds(g) for g in lines(page['words']) if quality(g)>61 and len(g)>=3]
        if len(orig)>44:continue
        left,top,right,bottom=page['box']
        left+=38;top+=75;right-=36;bottom-=62
        sub=gray[top:bottom,left:right]
        for k in ([0,3,1] if len(orig)<13 else [0]):
            view=np.rot90(sub,k)
            for x,y,r,b in bands(view):
                if k==0:
                    xx,yy,rr,bb=left+x,top+y,left+r,top+b
                    if any(abs(yy+bb-a-c)<15 and min(rr,d)-max(xx,z)>(rr-xx)*.62 for z,a,d,c in orig):continue
                elif k==1:
                    xx,yy,rr,bb=right-b,top+x,right-y,top+r
                else:
                    xx,yy,rr,bb=left+y,bottom-r,left+b,bottom-x
                yield side,k,(xx,yy,rr-xx,bb-yy),view[y:b,x:r]


def find(item):
    v,path=item
    ident=key(v,path)
    source=CACHE/'ocr'/(ident+'.json')
    result=CACHE/'bijschriften'/(ident+'.json')
    if not source.exists() or result.exists():return
    record=json.loads(source.read_text())
    gray=cv2.imread(str(path),0)
    candidates=list(get_candidates(gray,record,v,int(path.stem[-3:])))
    found=[]
    for start in range(0,len(candidates),28):
        batch=candidates[start:start+28]
        sheet=np.full((44*len(batch),max(row.shape[1] for _,_,_,row in batch)+40),248,np.uint8)
        for i,(_,_,_,row) in enumerate(batch):
            h,w=row.shape
            y=i*44+(44-h)//2
            sheet[y:y+h,20:20+w]=row
        reading=defaultdict(list)
        for word in ocr(sheet,scale=2.15,psm=6):
            reading[int((word[4]+word[6]/2)//44)].append(word)
        for i,(side,k,box,_) in enumerate(batch):
            group=reading[i]
            text=' '.join(word[-1] for word in group)
            conf=round(quality(group))
            if re.search(r'\b[Ff][iılj]?g[. ,:]*(?:\d|[IVX])',text) or (conf>=74 and len(text)>12):
                found.append([side,k,*box,conf,text])
    atomic(result,json.dumps(found,ensure_ascii=False))
    print(ident,len(candidates),len(found),flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--jobs',type=int,default=2)
    ap.add_argument('delen',nargs='*',type=int)
    args=ap.parse_args()
    process(find,args.jobs,args.delen)
