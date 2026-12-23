"""Maak een doorzoekbaar facsimile met bladwijzers per hoofdstuk en paragraaf."""
import argparse
from collections import defaultdict
from io import BytesIO
import json
from pathlib import Path
import textwrap
from urllib.parse import unquote

import cv2
from reportlab import rl_config
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from wattjes_reeks import ROOT, OUT, TITLES, contents, read_data

DEST=ROOT/'output/pdf/wattjes'
ROMAN='- I II III IV V VI VII VIII IX X'.split()
rl_config.useA85=0
cv2.setNumThreads(1)


def transcript(p,first):
    if p.get('edition'):
        return first[p['edition']]
    return p['text']


def rows(p,first):
    if p.get('checked') or p.get('edited') or p.get('edition') or p['kind'] in {'inhoud','titel','omslag','plaat'}:
        left,top,right,bottom=p['box']
        w=right-left
        h=bottom-top
        lines=[l for par in transcript(p,first).splitlines() for l in textwrap.wrap(par,95)]
        dy=min(24,h*.80/max(1,len(lines)))
        for i,line in enumerate(lines):
            yield left+w*.1,top+h*.10+i*dy,w*.80,dy*.78,100,line
    else:
        yield from p['rows']


def layer(canvas,p,h,first):
    # De onzichtbare zoeklaag houdt het origineel volledig zichtbaar.
    for x,y,width,height,_,line in rows(p,first):
        if not line.strip():continue
        point=max(3,min(24,height*.51))
        length=pdfmetrics.stringWidth(line,'Wattjes',point)
        if length<=0:continue
        vertical=height>width*2 and len(line)>5
        if vertical:
            point=min(11,width*.42)
            length=pdfmetrics.stringWidth(line,'Wattjes',point)
        text=canvas.beginText()
        text.setFont('Wattjes',point)
        text.setTextRenderMode(3)
        if vertical:
            text.setTextTransform(0,1,-1,0,(x+width*.8)/2,(h-y-height)/2)
        else:
            text.setTextOrigin(x/2,(h-y-height*.8)/2)
        text.setHorizScale(min(110,50*(height if vertical else width)/length))
        text.textOut(line)
        canvas.drawText(text)


def make(v):
    pages=read_data(v)['pages']
    first={}
    if v==1:
        raw=(ROOT/'wattjes/deel-01/boek.js').read_text()
        first={p['page']:p['text'] for p in json.loads(raw.partition('=')[2].strip().rstrip(';'))['pages']}
    groups=defaultdict(list)
    for p in pages:groups[p['scan']].append(p)
    bookmarks=defaultdict(list)
    outline=[]
    for i,(n,title,items) in enumerate(contents(v)):
        chapter=f'h{i}'
        bookmarks[n].append(chapter)
        outline.append((f'{title} · {n}',chapter,0))
        for j,(section,num,subtitle) in enumerate(items):
            key=f's{i}-{j}'
            bookmarks[num].append(key)
            outline.append(((f'§ {section}. ' if section else '')+subtitle+' · '+str(num),key,1))
    path=DEST/f'Wattjes-{v:02}.pdf'
    tmp=path.with_suffix('.tmp')
    doc=Canvas(str(tmp),pageCompression=1)
    doc.setTitle('Constructie van gebouwen · '+ROMAN[v]+' · '+TITLES[v-1])
    doc.setAuthor('Prof. J.G. Wattjes')
    doc.setSubject('Doorzoekbaar facsimile · automatische tekstherkenning'+
                   (' · blz. 64 en 65 ontbreken in de bron' if v==3 else ''))
    for i,(scan,panels) in enumerate(groups.items()):
        p=panels[0]
        w,h=p['size']
        doc.setPageSize((w*.5,h*.5))
        if i==0:doc.bookmarkPage('band')
        if any(q['kind']=='inhoud' for q in panels) and not any(q['kind']=='inhoud' for q in pages if q['scan']<scan):
            doc.bookmarkPage('inhoud')
        if any(q['kind']=='plaat' for q in panels):doc.bookmarkPage('plaat'+str(scan))
        image=cv2.imread(str(OUT/unquote(p['src'])))
        assert image.shape[:2]==(h,w)
        ok,encoded=cv2.imencode('.jpg',image,[cv2.IMWRITE_JPEG_QUALITY,92])
        assert ok
        buf=BytesIO(encoded.tobytes())
        doc.drawImage(ImageReader(buf),0,0,w/2,h/2)
        for q in panels:
            if q['n'] and not q.get('duplicate'):
                for key in bookmarks[q['n']]:
                    doc.bookmarkPage(key)
            layer(doc,q,h,first)
        doc.showPage()
    doc.addOutlineEntry('Omslag','band')
    doc.addOutlineEntry('Inhoud','inhoud')
    for title,key,depth in outline:
        doc.addOutlineEntry(title,key,depth,closed=not depth)
    for n,panels in groups.items():
        if any(q['kind']=='plaat' for q in panels):
            doc.addOutlineEntry('Plaat · scan '+str(n),'plaat'+str(n))
    doc.showOutline()
    doc.save()
    tmp.replace(path)
    print(path.name,len(groups),path.stat().st_size,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--font',default='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf')
    ap.add_argument('delen',nargs='*',type=int)
    args=ap.parse_args()
    pdfmetrics.registerFont(TTFont('Wattjes',args.font))
    DEST.mkdir(exist_ok=True,parents=True)
    for volume in args.delen or range(1,11):make(volume)
