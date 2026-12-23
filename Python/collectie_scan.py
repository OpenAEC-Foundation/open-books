"""Hervatbare tekstherkenning en bronweergave, per scan."""
import argparse, concurrent.futures, json, os, re, threading
import cv2,numpy as np
from collectie import BOOKS,ROOT,CACHE,OUT,atomic,rotation,sources
import tesserocr as tess

cv2.setNumThreads(1)
local=threading.local()
def prepare_pdf():
    import pymupdf
    with pymupdf.open(ROOT/BOOKS['nazari'][0]) as pdf:
        assert len(pdf)==len(sources('nazari'))
        for p,f in zip(pdf,sources('nazari')):
            if not f.exists():atomic(f,p.get_pixmap(matrix=pymupdf.Matrix(2.5,2.5)).tobytes('png'))
            atomic(CACHE/'pdf'/f'{p.number+1:03}.txt',p.get_text(sort=True))

def run_ocr(gray,lang):
    if not hasattr(local,'api') or local.lang!=lang:
        local.api=tess.PyTessBaseAPI(path=os.environ['TESSDATA_PREFIX'],lang=lang,psm=tess.PSM.AUTO)
        local.lang=lang
    api=local.api
    h,w=gray.shape
    api.SetImageBytes(gray.tobytes(),w,h,1,w)
    api.SetSourceResolution(205)
    api.Recognize()
    text=api.GetUTF8Text()
    confidence=api.MeanTextConf()
    words=[]
    for row in api.GetTSVText(0).splitlines():
        bits=row.split('\t',11)
        if len(bits)==12 and bits[0]=='5' and bits[-1].strip():
            words.append([*map(int,bits[2:5]),*map(int,bits[6:10]),round(float(bits[10])),bits[-1]])
    api.Clear()
    return dict(text=text,confidence=confidence,words=words)

def recognize(item):
    book,n,path=item
    dest=CACHE/'ocr'/book/f'{n:03}.json'
    if dest.exists():return
    gray=cv2.imread(str(path),0)
    if gray is None:raise ValueError(path)
    turn=rotation(book,n)
    gray=np.rot90(gray,-turn//90)
    h,w=gray.shape
    lang='deu' if book=='statik' else 'nld'
    split=w>h and book not in ('gugel-platen','nazari') and not book.startswith('vandepitte')
    boxes=[(0,w//2),(w//2,w)] if split else [(0,w)]
    pages=[]
    for left,right in boxes:
        im=gray[:,left:right]
        scale=min(1.55,1650/h)
        if book=='gugel-platen':scale=min(1.,2320/max(h,w))
        if book.startswith('vandepitte'):scale=1.1
        im=cv2.resize(im,None,fx=scale,fy=scale,interpolation=cv2.INTER_CUBIC if scale>1 else cv2.INTER_AREA)
        if book in ('gugel-platen','bosboom','bernoulli') or book.startswith('vandepitte'):
            bg=cv2.dilate(im,np.ones((25,25),np.uint8))
            im=cv2.divide(im,bg,scale=255)
            im=np.clip(255-(255-im.astype('float32'))*1.6,0,255).astype('uint8')
        rec=run_ocr(im,lang)
        for word in rec['words']:
            word[3:7]=[round(k/scale) for k in word[3:7]]
            word[3]+=left
        pages.append(rec)
    atomic(dest,json.dumps(dict(file=path.name,size=[w,h],turn=turn,pages=pages),ensure_ascii=False,separators=(',',':')))
    print(book,n,*(len(p['words']) for p in pages),flush=True)

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('boeken',nargs='*')
    ap.add_argument('--jobs',type=int,default=6)
    a=ap.parse_args()
    books=a.boeken or list(BOOKS)
    if 'nazari' in books:prepare_pdf()
    items=[(book,n,path) for book in books for n,path in enumerate(sources(book),1)]
    with concurrent.futures.ThreadPoolExecutor(a.jobs) as pool:
        futures={pool.submit(recognize,item):item for item in items}
        for f in concurrent.futures.as_completed(futures):
            if f.exception():print('FOUT',futures[f],f.exception(),flush=True)
    print('Verwerkt',len(items))
