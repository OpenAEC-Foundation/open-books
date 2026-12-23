"""Kies per band een herkenbaar detail uit de scans."""
import cv2
import numpy as np
from collectie import BOOKS, sources, OUT, atomic, rotation

# Scannummer, middelpunt x/y en breedte in procenten.
DETAILS = [(4,75,47,38),(13,74,46,43),(241,50,45,91),(4,75,49,39),
           (76,48,48,77),(8,73,78,40),(22,74,53,43),(262,50,48,82),
           (174,23,26,38),(1,25,23,40),(8,72,41,52),(4,24,64,43),(4,27,34,48),(5,50,39,89)]

def render(book,detail):
    n,cx,cy,percent=detail
    img=cv2.imread(str(sources(book)[n-1]),0)
    img=np.rot90(img,-rotation(book,n)//90)
    h,w=img.shape
    a=round(w*percent/100)
    b=round(a*.6)
    x=max(0,min(w-a,round(cx*w/100-a/2)))
    y=max(0,min(h-b,round(cy*h/100-b/2)))
    roi=img[y:y+b,x:x+a]
    lo,hi=np.percentile(roi,[.4,88])
    ink=np.clip(255*(hi-roi.astype(float))/max(hi-lo,1),0,255).astype('uint8')
    ink=cv2.resize(ink,(640,384),interpolation=cv2.INTER_AREA)
    picture=np.full((384,640,4),(36,37,29,0),dtype='uint8')
    picture[:,:,3]=ink
    atomic(OUT/'vignet'/(book+'.png'),cv2.imencode('.png',picture)[1].tobytes())

if __name__=='__main__':
    for b,d in zip(BOOKS,DETAILS,strict=True):render(b,d)
