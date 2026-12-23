"""Bouw de bewerkbare boeken uit scan, twee OCR-rondes en gecontroleerde inhoudsopgaven."""
import argparse
from collections import Counter
import difflib
from functools import lru_cache
import json
from pathlib import Path
import re
from statistics import median
from urllib.parse import quote

from wattjes_reeks import (CACHE, OUT, ROOT, DUPLICATES, TITLES, PLATES, catalogue, contents,
                            datafile, markdown, number, read_data, save_atomic, write_data)
from wattjes_regelproef import bounds, lines, quality
from wattjes_scans import inventory, key

CAPTION=re.compile(r'^(?:Fig\.|Afb\.|Plaat\b)',re.I)
HEADING=re.compile(r'^(?:§\s*\d|[A-Z]{3,} HOOFDSTUK|INHOUD\.|VOORWOORD)')
WORDS=re.compile(r'[a-zA-ZÀ-ÿ]+')
COMMON=set('de der den des het dat een van voor op in te bij en aan om er door met niet tot uit over is zijn als dan naar ook wordt zich dit deze die worden moet kan men zoo dus heeft of was van den'.split())


def vocabulary():
    freq=Counter()
    for path in (ROOT/'wattjes/deel-01').glob('0[12].md'):
        freq.update(WORDS.findall(path.read_text().lower()))
    for v in (2,3):
        for f in (CACHE/f'ocr/{v:02}').glob('*.json'):
            for page in json.loads(f.read_text())['pages']:
                freq.update(w[8].lower() for w in page['words'] if w[7]>=90 and w[8].isalpha())
    return freq


def separator(freq):
    @lru_cache(maxsize=50000)
    def split(word):
        low=word.lower()
        if len(low)<7 or freq[low]>=2 or word.isupper():
            return word
        options=[]
        for i in range(2,len(low)-1):
            a,b=low[:i],low[i:]
            if b in {'lijke','lijk','lijker','lijken','lingen','deelen','baar','heid','heden'}:
                continue
            if not (a in COMMON or b in COMMON):
                continue
            if min(freq[a],freq[b])>=5 and (min(len(a),len(b))>=3 or len(word)>9):
                if a in {'voor','over','uit','door','aan','op','in','bij','om','niet','zoo'} and b not in COMMON:
                    continue
                if b in {'en','er','te','der','den','de','des','is','aan'} and a not in COMMON:
                    continue
                options.append((min(freq[a],freq[b]),i))
        if not options:
            return word
        i=max(options)[1]
        return word[:i]+' '+word[i:]
    return split


def tidy(text):
    text=text.replace('ditechter','dit echter').replace('gem etselde','gemetselde')
    text=text.replace('denschoorsteen','den schoorsteen').replace('destabiliteit van den','de stabiliteit van den')
    text=text.replace('ĳ','ij').replace('Ĳ','IJ').replace('ﬁ','fi').replace('ﬂ','fl')
    text=re.sub(r'^[\s|_~»•*]+|[|_~«]+$','',text)
    text=re.sub(r'^[\$§S]\s*(\d{1,2})[.,]?\s+(?=[A-Z])',r'§ \1. ',text)
    text=re.sub(r'^Fig[ ,]+(?=\d)','Fig. ',text)
    text=re.sub(r'\b([Ff])(?:[ıil]?g|ig)[.,]\s*(?=\d)',r'\1ig. ',text)
    text=re.sub(r'\b([cmk]?m)\?(?=\s|[.,;]|$)',r'\1²',text)
    text=re.sub(r'\b(kg/[cm]?m)[’\'](?=\s|[.,;]|$)',r'\1²',text)
    text=re.sub(r'(?<=\d)\s+[xX]\s+(?=\d)',' × ',text)
    text=re.sub(r'(?<=\d)(?=cm\b|mm\b|kg\b)',' ',text)
    text=re.sub(r'\s+([,;.])',r'\1',text)
    text=re.sub(r'(?<=\w)\s*-\s*$','-',text)
    text=re.sub(r'\b([Vv]an|[Ii]n|[Bb]ij|[Aa]an)(het|een|den|der|de)\b',r'\1 \2',text)
    # Deze combinaties zijn in de druk afzonderlijke woorden.
    for a,b in [('heta anbeveling','het aanbeveling'),('hetaanbeveling','het aanbeveling'),
                ('tusschenhet','tusschen het'),('vanden','van den'),('vande','van de'),
                ('vanhet','van het'),('indeze','in deze'),('opdeze','op deze'),
                ('vanijzeren','van ijzeren'),('brengenvan','brengen van'),
                ('binnende','binnen de'),('daarvooris','daarvoor is'),
                ('wordtdoor','wordt door'),('moetmen','moet men')]:
        text=re.sub(r'\b'+a+r'\b',b,text)
    return ' '.join(text.split())


def clean_page(raw,side,fixes,split,num):
    result=[]
    header=next((w[4] for w in raw['words'] if w[-1]==str(num) and w[4]<260),None)
    altered=0
    withheld=[]
    for i,group in enumerate(lines(raw['words'])):
        if (len(group)>5 and group[-1][7]<65 and len(group[-1][-1])<=3
                and group[-1][3]-group[-2][3]-group[-2][5]>17
                and group[-1][3]-group[0][3]>380 and not group[-1][-1].isdecimal()):
            group=group[:-1]
        x,y,r,b=bounds(group)
        conf=round(quality(group))
        text=' '.join(w[-1] for w in group)
        proof=fixes.get(f'{side}:{i}')
        if proof:
            new_conf,new=proof
            similarity=difflib.SequenceMatcher(None,text.lower(),new.lower(),autojunk=False).ratio()
            if (new_conf>max(conf+4,79) and similarity>.80 and
                re.findall(r'\d+',text)==re.findall(r'\d+',new) and len(new)<len(text)*1.12+3):
                text=new
                conf=new_conf
                altered+=1
        old=text
        if conf<95:
            text=WORDS.sub(lambda m:split(m[0]),text)
        text=tidy(text)
        if not text:
            continue
        letters=sum(ch.isalpha() for ch in text)
        is_caption=bool(CAPTION.match(text))
        is_title=bool(HEADING.match(text))
        if (num and y<260 and not is_caption and not is_title and
             (text==str(num) or (text.isupper() and len(text)>9 and
                  (y<207 or (header and abs(header-y)<20))))):
            continue
        if not is_caption and not is_title and (b-y>68 or b-y<6 or
                (letters<3 and not (conf>=73 and len(text)>=3)) or
                conf<29 or (conf<50 and letters<12) or
                (conf<60 and letters<len(text)*.47) or
                (len(text)<4 and conf<82)):
            if len(text)>2:
                withheld.append(text)
            continue
        if text!=old:
            altered+=1
        result.append([x,y,r-x,b-y,conf,text])
    result.sort(key=lambda l:(l[1]+l[3]//2,l[0]))
    return result,altered,withheld


def paragraphs_of(lines):
    paragraphs=[]
    prev=None
    for x,y,w,h,conf,text in lines:
        if prev is None:
            paragraphs.append(text)
        else:
            a,b,width,height=prev
            gap=y-b
            previous=paragraphs[-1]
            new=(gap>44 or HEADING.match(text) or CAPTION.match(text) or
                 (previous.isupper() and len(previous)<120) or
                 (gap<9 and x>a+width-2) or
                 (abs(x-a)>65 and x>a+width-30) or
                 (re.search(r'[.!?]$',previous) and
                  (len(previous)>260 or text[:1].isupper() or CAPTION.match(previous))))
            if previous.endswith('-') and text[0].islower() and 8<gap<156 and not re.match('(?:en|of) ',text):
                paragraphs[-1]=previous[:-1]+text
            elif new:
                paragraphs.append(text)
            else:
                paragraphs[-1]+=' '+text
        prev=x,y,w,h
    return '\n\n'.join(paragraphs)


FIGURE=re.compile(r'^Fig[. ]+([0-9]+[a-zA-Z]?)\b')


def caption_rows(rows,extra,side):
    turns=[]
    for s,k,x,y,w,h,conf,candidate in extra:
        if s!=side or conf<60:
            continue
        line=tidy(candidate.lstrip('‚„“”_., «'))
        label=FIGURE.match(line)
        if not label:
            continue
        if k:
            turns.append(k)
            # Op een kwartslag gedraaide plaat kan het nummer los staan.
            for ss,kk,xx,yy,ww,hh,cc,tail in extra:
                if (ss==s and kk==k and cc>=76 and abs(xx-x)<12 and not FIGURE.match(tail)
                        and ((k==3 and abs(yy+hh-y)<28) or (k==1 and abs(y+h-yy)<28))):
                    line+=' '+tidy(tail)
                    h=max(y+h,yy+hh)-min(y,yy)
                    y=min(y,yy)
        if any((m:=FIGURE.match(r[-1])) and m[1].lower()==label[1].lower() for r in rows):
            continue
        if not k and any(abs(r[1]-y)<14 and min(x+w,r[0]+r[2])-max(x,r[0])>w*.65 and
                         (FIGURE.match(r[-1]) or r[4]>conf) for r in rows):
            continue
        rows.append([x,y,w,h,conf,line])
    rows.sort(key=lambda r:(r[1]+r[3]/2,r[0]))
    return (360-90*Counter(turns).most_common(1)[0][0]) if turns else 0


def combine(rows):
    # Bewaar doorloop van de hoofdtekst als bijschriften naast de kolom staan.
    used=set()
    captions=[]
    for i,(x,y,w,h,conf,text) in enumerate(rows):
        if not FIGURE.match(text) or not re.match(r'^Fig\. \d+[a-zA-Z]?([.,:)]|$)',text):
            continue
        used.add(i)
        group=[rows[i]]
        if h<38:
            for j in range(i+1,len(rows)):
                a,b,width,height,q,line=rows[j]
                dy=b-group[-1][1]
                if dy>28:break
                if dy<11 or abs(a+width/2-x-w/2)>max(28,min(74,w*.13)):continue
                if CAPTION.match(line) or HEADING.match(line) or height>25 or len(group)>=6:break
                if group[-1][-1].endswith('.') and (line[0].isupper() or width>w+45):break
                group.append(rows[j])
                used.add(j)
        captions.append(paragraphs_of(group))
    body=[r for i,r in enumerate(rows) if i not in used]
    if captions and len(body)<15:
        body=[r for r in body if r[4]>=74 or (r[4]>=54 and len(r[-1])>=27)]
    text=paragraphs_of(body)
    return '\n\n'.join(filter(None,[text,*captions]))


ROMAN='- I II III IV V VI VII VIII IX X'.split()
TITLE_SCAN=[3,4,5,5,5,3,3,4,3,3]
TOC_SCAN=[8,5,7,7,7,6,4,6,8,5]
TOC_CONTINUED={1:22,3:29,4:32,6:31,9:26,10:29}
ILLUSTRATIONS=[527,267,895,778,371,695,345,313,822,516]
PRINT_TITLE={
    2:'Vrijstaande schoorsteenen\nHaarden en smidsen\nUitvoeren en afwerken van muren',
    3:'Fundeeringen en kelders\nRioleeringen',
    5:'Binnen- en buitenbetimmeringen\nLeidingen',
    8:'Trappen\nVan hout, ijzer, steen en gewapend beton\nRoltrappen. Liften',
    10:'Moderne kapconstructies\nvan hout, ijzer en gew.-beton\nToren- en koepeldaken'
}


def toc_text(v,continued=False):
    text=['INHOUD.']
    for n,title,items in contents(v):
        text.append(f'{title} · {n}')
        for section,page,label in items:
            text.append((f'§ {section}. ' if section else '')+label+f' · {page}')
    if v==10:
        text.extend(['Platen I–III.', 'I. Engelsch kapspant.',
                     'II. IJzeren boogspant, Goederenbeurs, Amsterdam.',
                     'III. IJzeren overkapping, Station Keulen.'])
    if v in TOC_CONTINUED:
        boundary=next(i for i,t in enumerate(text) if t.startswith(f'§ {TOC_CONTINUED[v]}.'))
        text=text[boundary:] if continued else text[:boundary]
    return '\n\n'.join(text)


def front(v,scan,side):
    title=TITLE_SCAN[v-1]
    toc=TOC_SCAN[v-1]
    cover=1 if v in (2,3,4,5) else 0
    name=PRINT_TITLE.get(v,TITLES[v-1]).upper()
    if scan==cover and side==int(v in (2,3,4)):
        return 'omslag',f'CONSTRUCTIE VAN GEBOUWEN\n\nDOOR PROF. J.G. WATTJES\n\nDEEL {ROMAN[v]}\n\n{name}'
    if scan==title-1 and side:
        return 'titel','CONSTRUCTIE VAN GEBOUWEN'
    if scan==title:
        head=name if side else 'CONSTRUCTIE VAN GEBOUWEN'
        detail=(f'MET {ILLUSTRATIONS[v-1]} AFBEELDINGEN NAAR FOTO’S EN TEEKENINGEN' if side else
                f'TWEEDE, VERBETERDE EN VERMEERDERDE UITGAVE\nNIEUWE INDEELING IN 10 DEELEN\n\nDEEL {ROMAN[v]}')
        return 'titel','\n\n'.join([head,'DOOR J.G. WATTJES','BOUWKUNDIG INGENIEUR',
                        'HOOGLEERAAR AAN DE TECHNISCHE HOOGESCHOOL TE DELFT',detail,
                        'AMSTERDAM — N.V. UITGEVERS-MAATSCHAPPIJ „KOSMOS”'])
    if scan==toc and side:
        return 'inhoud',toc_text(v)
    if scan==toc+1 and not side and v in TOC_CONTINUED:
        return 'inhoud',toc_text(v,True)
    return None


def build(v,files,split):
    # De gecorrigeerde uitgave van deel I heeft voorrang. Bewaar eigen redactiewijzigingen.
    existing={p['id']:p for p in read_data(v)['pages'] if p.get('edited')} if datafile(v).exists() else {}
    pages=[]
    fragments=['# '+TITLES[v-1],'> Werktekst bij de oorspronkelijke scans. Controleer maten en formules in de bron.']
    excluded={}
    checked={}
    path=OUT/f'correcties/{v:02}.txt'
    if path.exists():
        for entry in path.read_text().splitlines():
            folio,turn,text=entry.split('|',2)
            checked[int(folio)]=(int(turn),text.replace('\\n','\n'))
    updates=0

    for f in files:
        ident=key(v,f)
        record=json.loads((CACHE/'ocr'/(ident+'.json')).read_text())
        checks=json.loads((CACHE/'controle'/(ident+'.json')).read_text())
        extra_file=CACHE/'bijschriften'/(ident+'.json')
        extra=json.loads(extra_file.read_text()) if extra_file.exists() else []
        scan=int(f.stem[-3:])
        uri='../../'+quote(f.relative_to(ROOT).as_posix())
        for s,raw in enumerate(record['pages']):
            code=f'{scan:03}'+('R' if s else 'L')
            label=number(v,scan,s)
            rows,count,left=clean_page(raw,s,checks,split,label)
            updates+=count
            if left:
                excluded[code]=left
            turn=caption_rows(rows,extra,s)
            text=combine(rows)
            duplicate=(v,scan) in DUPLICATES
            status='tekst' if text else 'beeld'
            if (v,scan,s) in PLATES or (v==10 and scan>=171):
                status='plaat'
            plate=None
            if v==10 and scan>=171:
                plate=1 if scan<=173 else 2 if scan<=175 else 3
                text=['Plaat I. Engelsch kapspant.',
                      'Plaat II. IJzeren boogspant. Goederenbeurs, Amsterdam.',
                      'Plaat III. Overkapping hoofdstation te Keulen a/d Rijn.'][plate-1] if not s else ''
                turn=90 if plate==2 else 0
            if v==7 and (scan in (84,85) or scan==83 and s):
                status='plaat'
                text=('Behoort bij fig. 299. Glasgewelf tusschen gemetselde gordelbogen. '
                      'Postkantoor te Utrecht. Schaal 1 à 100. Arch. J. Crouwel.') if not s or scan==83 else ''
            if special:=front(v,scan,s):
                status,text=special
            page=dict(id=code,n=label,scan=scan,side=s,src=uri,size=record['size'],box=raw['box'],
                      rows=rows,kind=status,text=text)
            if plate:
                page['plate']=plate
            if label in checked:
                turn,text=checked[label]
                page.update(text=text,checked=True,kind='tekst')
            if turn and not (v==9 and label in {59,192,238,271,283}):
                page['turn']=turn
            if duplicate:
                page['duplicate']=True
            if v==1 and 9<=2*scan+s<=15:
                roman=['V','VI','VII','VIII','IX','X','XI'][2*scan+s-9]
                page.update(edition=roman,text='')
                text=f'[Voorwoord {roman}](../../deel-01/00.md#bladzijde-{roman.lower()})'
            elif v==1 and label:
                page.update(edition=label,text='')
                chapter=sum(1 for n,_,_ in contents(1) if n<=label)
                text=f'[Bewerkte tekst van bladzijde {label}](../../deel-01/{chapter:02}.md#bladzijde-{label})'
            elif code in existing:
                text=existing[code]['text']
                page.update(edited=True,text=text)
            pages.append(page)
            name=f'Bladzijde {label}' if label else ('Rechts' if s else 'Links')
            fragments.extend([f'## {code} · {name}',f'[Scan {scan:03}](../{uri})',text])
    save_atomic(CACHE/f'controlelijst/{v:02}.json',json.dumps(excluded,ensure_ascii=False,indent=2))
    save_atomic(markdown(v),'\n\n'.join(fragments)+'\n')
    write_data(v,dict(pages=pages,corrections=updates))
    print(v,len(pages),sum(len(p['text']) for p in pages),updates,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('delen',nargs='*',type=int)
    args=ap.parse_args()
    books=inventory()
    split=separator(vocabulary())
    for v in args.delen or books:
        build(v,books[v],split)
    catalogue()
