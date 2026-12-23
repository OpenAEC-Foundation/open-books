"""Maak herleidbare Markdown, een zoeklaag en de catalogus van de overige banden."""
import argparse
from collections import Counter
import itertools
from urllib.parse import quote
from statistics import median
import cv2
from collectie import BOOKS, ROOT, OUT, CACHE, sources, atomic, rotation, volume, read_ocr, re, json
from wattjes_reeks import javascript, read_data, write_data, datafile, markdown
from wattjes_uitgave import tidy
cv2.setNumThreads(1)

# Deze nummers verwijzen naar de volgorde van de scans, ook bij dubbelbladen.
STARTS={'paneeldeuren':1,'bosboom':3,'gugel-platen':2,'gugel':8,'zwiers':5,'staal':5,
        'gbv':2,'vb':'001R','bernoulli':'004R','statik':1,'nazari':3}
CONTENTS={name:list(entries.items()) for name,entries in json.loads((OUT/'inhoud.json').read_text()).items()}
STARTS.update({'bosboom':'003R','gugel':'008R','zwiers':'005R','staal':'006R','gbv':'002R','gugel-platen':'003L'})
CAPTION=re.compile(r'^(?:Fig\.|Figuur |Afb\.|Plaat |Tabel |Abb\.)',re.I)


CONTENTS['gugel-platen']=[(1,'I · De vormen der buiten-ordonnantiën'),(68,'II · Titelblad'),(69,'V · Poorten, deuren en details'),(89,'II · De vormen der binnen-ordonnantiën'),(125,'III · De beginselen van het projecteeren'),(171,'IV · Hout- en vakwerkbouw')]


def clean(page,lang):
    rows=[]
    changes=0
    for _,items in itertools.groupby(page['words'],key=lambda w:w[:3]):
        words=list(items)
        line=' '.join(w[-1] for w in words)
        q=sum(len(w[-1])*w[7] for w in words)/max(1,sum(len(w[-1]) for w in words))
        if q<24 or (q<46 and len(line)<10): continue
        if not re.search(r'[a-zA-ZÀ-ÿ0-9]{2}',line) and (len(line)<5 or q<72):continue
        text=line.replace('ﬁ','fi').replace('ﬂ','fl').replace('ĳ','ij')
        text=re.sub(r'^[|~_]+\s*|\s*[|~_]+$','',text)
        if lang=='nld':
            text=tidy(text)
        if not text:continue
        changes+=int(text!=line)
        x=min(w[3] for w in words)
        y=min(w[4] for w in words)
        h=int(median(w[6] for w in words))
        rows.append((x,y,h,words[0][:2],text))
    blocks=[]
    last=None
    for x,y,h,group,text in rows:
        new=last is None or group!=last[3] or CAPTION.match(text)
        if last and y-last[1]>max(h,last[2])*2.4:new=True
        if not new and blocks[-1].endswith('-') and text[0].islower() and not re.match('(?:en|of|und|oder) ',text):
            blocks[-1]=blocks[-1][:-1]+text
            changes+=1
        elif new:blocks.append(text)
        else:blocks[-1]+=' '+text
        last=(x,y,h,group)
    return '\n\n'.join(blocks),changes


def prepare(book):
    v=volume(book)
    files=sources(book)
    path=OUT/'correcties'/(book+'.json')
    corrections=json.loads(path.read_text()) if path.exists() else {}
    earlier={p['id']:p for p in read_data(v)['pages'] if p.get('edited')} if datafile(v).exists() else {}
    header=BOOKS[book][1:]
    parts=['# '+header[0],header[1],'> Werktekst op volgorde van de scans. Controleer maten en formules in het bronbeeld.']
    pages=[]
    count=0
    for n,f in enumerate(files,1):
        key=f'{n:03}'
        rec=read_ocr(CACHE/'ocr'/book/(key+'.json'))
        assert rec['file']==f.name
        w,h=rec['size']
        src='../../'+quote(f.relative_to(ROOT).as_posix())
        original=src
        if rec['turn']:
            view=OUT/'bron'/book/(key+'.png')
            if not view.exists():
                image=cv2.imread(str(f))
                image=cv2.rotate(image,{90:cv2.ROTATE_90_CLOCKWISE,180:cv2.ROTATE_180,270:cv2.ROTATE_90_COUNTERCLOCKWISE}[rec['turn']])
                atomic(view,cv2.imencode('.png',image)[1].tobytes())
            src='../../'+view.relative_to(ROOT).as_posix()
        for side,raw in enumerate(rec['pages']):
            code=key+'LR'[side]
            text,changes=clean(raw,'deu' if book=='statik' else 'nld')
            count+=changes
            if book=='nazari':
                embedded=(CACHE/'pdf'/f'{key}.txt').read_text()
                if len(embedded.strip())>65:
                    text='\n'.join(re.sub(' +',' ',t.strip()) for t in embedded.splitlines())
                    text=re.sub(r'\n{3,}','\n\n',text).strip()
            if book=='gugel-platen' and code not in corrections:
                raise ValueError(f'Plaatkop ontbreekt voor {code}')
            if code in corrections:text=corrections[code]
            if code in earlier:text=earlier[code]['text']
            double=len(rec['pages'])==2
            box=([w//2,0,w,h] if side else [0,0,w//2,h]) if double else [0,0,w,h]
            p=dict(id=code,n=n,scan=n,side=side,src=src,original=original,size=[w,h],box=box,
                   kind='tekst' if text else 'beeld',text=text,filename=f.name)
            if code in earlier:p['edited']=True
            if code in corrections:p['checked']=True
            pages.append(p)
            side_label=(' · rechts' if side else ' · links') if double else ''
            parts.extend([f'## {code} · {f.name}{side_label}',f'[Scan {key}](../{original})',text])
    atomic(markdown(v),'\n\n'.join(parts)+'\n')
    write_data(v,dict(pages=pages,corrections=count))
    print(book,len(files),len(pages),count,flush=True)


def catalogue():
    volumes=[]
    for book,(_,title,author) in BOOKS.items():
        v=volume(book)
        files=sources(book)
        toc=CONTENTS.get(book,[(1,'Begin van het boek')])
        volumes.append(dict(id=v,title=title,author=author,slug=book,scans=len(files),pages=len(files),
                            start=STARTS.get(book,1),gaps=[],toc=[[k,text,[]] for k,text in toc],
                            ready=datafile(v).exists()))
    javascript(OUT/'catalogus.js','window.overige',volumes)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('boeken',nargs='*')
    ap.add_argument('--gereed',action='store_true')
    a=ap.parse_args()
    for b in a.boeken or BOOKS:
        if a.gereed and (datafile(volume(b)).exists() or
               len(list((CACHE/'ocr'/b).glob('*.json')))!=len(sources(b))):continue
        prepare(b)
    catalogue()
