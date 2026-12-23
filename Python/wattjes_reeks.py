"""Catalogus en redactie van de tien delen van Constructie van gebouwen."""
import json
from pathlib import Path
import re
from urllib.parse import quote
import collectie

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'wattjes'/'reeks'
CACHE=ROOT/'output'/'wattjes'
TITLES=[
    'Muren en aangebouwde schoorsteenen',
    'Vrijstaande schoorsteenen, haarden en smidsen',
    'Fundeeringen en kelders, rioleeringen',
    'Ramen, deuren en kozijnen',
    'Binnen- en buitenbetimmeringen, leidingen',
    'Vloeren, binten, kolommen, plafonds en skeletbouw',
    'Gewelven van steen, hout, gewapend-beton en glas',
    'Trappen, roltrappen en liften',
    'Eenvoudige dakconstructies en dakbedekkingen',
    'Moderne kapconstructies, toren- en koepeldaken',
]
# Nr. van de scan met blz. 1 rechts en van de laatste gedrukte bladzijde.
LIMITS=[(10,263),(7,178),(9,443),(9,387),(9,210),(8,291),(6,154),(8,197),(10,335),(7,321)]
DUPLICATES={(5,62),(10,122)}
PLATES={(7,83,1):'Plaat · gewelven', (7,84,0):'Plaat · gewelven I',
        (7,85,0):'Plaat · gewelven II'}
SCANS={f.relative_to(ROOT).as_posix():f for f in ROOT.glob('Prof. J.G. Wattjes Deel * */*.png')}
GAPS={3:[64,65]}


def number(volume,scan,side):
    first,last=LIMITS[volume-1]
    result=(scan-first)*2+side
    if volume==3 and scan>=41:
        result+=2  # 040 eindigt op 63. 041 begint op 66.
    if (volume==5 and scan>=62) or (volume==10 and scan>=122):
        result-=2
    return result if 1<=result<=last else None


def contents(volume):
    if volume==1:
        return json.loads((ROOT/'wattjes/deel-01/inhoud.json').read_text())
    sections=[]
    serial=0
    for line in (OUT/f'inhoud/{volume:02}.txt').read_text().splitlines():
        chapter=line.startswith('# ')
        page,title=line.removeprefix('# ').split(' ',1)
        n=int(page.rstrip('*'))
        if chapter:
            sections.append([n,title,[]])
        else:
            serial+=1
            sections[-1][2].append([str(serial)+('*' if page.endswith('*') else ''),n,title])
    return sections


def save_atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(data,encoding='utf-8')
    temp.replace(path)


def javascript(path,name,data):
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    save_atomic(path,name+'='+raw+';\n')


def datafile(v):
    if v>10:
        return collectie.OUT/'data'/(collectie.slug(v)+'.js')
    return OUT/f'data/{v:02}.js'


def markdown(v):
    if v>10:
        return collectie.OUT/'tekst'/(collectie.slug(v)+'.md')
    return OUT/f'tekst/{v:02}.md'


def read_data(v):
    raw=datafile(v).read_text(encoding='utf-8')
    return json.loads(raw.partition('=')[2].strip().removesuffix(';'))


def write_data(v,book):
    javascript(datafile(v),f'window.wattjes[{v}]',book)


def catalogue():
    volumes=[]
    for v,title in enumerate(TITLES,1):
        files=sorted(f for f in SCANS.values() if f.parent.name.startswith(f'Prof. J.G. Wattjes Deel {v} '))
        volumes.append(dict(id=v,title=title,cover='../../'+quote(files[0].relative_to(ROOT).as_posix()),
                            scans=len(files),pages=LIMITS[v-1][1],toc=contents(v),gaps=GAPS.get(v,[]),
                            ready=datafile(v).exists()))
    javascript(OUT/'catalogus.js','window.catalogus',volumes)


def page_pattern(key):
    return re.compile(r'^## '+re.escape(key)+r' · [^\n]+\n\n\[Scan [^\n]+\n\n(.*?)(?=^## |\Z)',re.M|re.S)


def store_text(v,key,old,new):
    """Bewaar een bewuste wijziging, inclusief controle op gelijktijdige bewerking."""
    if not new.strip() or re.search(r'^## ',new,re.M):
        raise ValueError('Behoud de tekst en wijzig de bladkoppen buiten de editor.')
    book=read_data(v)
    page=next((p for p in book['pages'] if p['id']==key),None)
    if not page or page.get('edition'):
        raise ValueError('Onbekende bladzijde.')
    path=markdown(v)
    original=path.read_text()
    match=page_pattern(key).search(original)
    if not match or match[1].strip()!=old or page['text']!=old:
        raise ValueError('Deze bladzijde is gewijzigd. Herlaad het boek om de versies te vergelijken.')
    new=new.strip()
    page.update(text=new,edited=True)
    save_atomic(path,(original[:match.start(1)]+new+'\n\n'+original[match.end(1):]))
    try:
        write_data(v,book)
    except Exception:
        save_atomic(path,original)
        raise


def sync(v):
    book=read_data(v)
    source=markdown(v).read_text()
    parts=re.split(r'^## (\d{3}[LR]) · [^\n]+\n\n\[Scan [^\n]+\n\n',source,flags=re.M)
    if parts[1::2]!=[p['id'] for p in book['pages']]:
        raise ValueError(f'Controleer de bladvolgorde van deel {v}')
    for page,text in zip(book['pages'],parts[2::2]):
        if not page.get('edition') and page['text']!=text.strip():
            page.update(text=text.strip(),edited=True)
    write_data(v,book)


if __name__=='__main__':
    for v in range(1,11+len(collectie.BOOKS)):
        if datafile(v).exists():
            sync(v)
    catalogue()
