"""Toets paginavolgorde, tekstkoppelingen, beeldbestanden, redactie en PDF-bladwijzers."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import unquote
from xml.etree import ElementTree as ET

import wattjes_reeks as series
from wattjes_reeks import (ROOT, OUT, CACHE, TITLES, LIMITS, DUPLICATES, GAPS, SCANS, contents,
                           read_data, markdown, save_atomic)


def exercise_editor(v,book):
    directory=series.OUT
    try:
        with tempfile.TemporaryDirectory() as test:
            series.OUT=Path(test)
            series.write_data(v,book)
            save_atomic(markdown(v),(directory/f'tekst/{v:02}.md').read_text())
            series.sync(v)
            assert read_data(v)==book, f'Afwijkende werktekst in deel {v}'
            page=next(p for p in book['pages'] if (p['n'] or v==1) and p['text'] and not p.get('edition'))
            new=page['text']+'\n\nCorrectieproef.'
            series.store_text(v,page['id'],page['text'],new)
            series.sync(v)
            assert next(p for p in read_data(v)['pages'] if p['id']==page['id'])['text']==new
            try:
                series.store_text(v,page['id'],page['text'],'Verouderd')
            except ValueError:
                pass
            else:
                raise ValueError('Een verouderde versie is ten onrechte opgeslagen.')
    finally:
        series.OUT=directory


def validate_pdf(v,scans,idx,panels):
    import pymupdf
    file=ROOT/f'output/pdf/wattjes/Wattjes-{v:02}.pdf'
    with pymupdf.open(file) as pdf:
        assert len(pdf)==len(scans)
        outline=pdf.get_toc()
        headings=outline[2:]
        expected=[]
        for n,title,items in contents(v):
            expected.append([1,title+' · '+str(n),idx[n]])
            for section,k,text in items:
                expected.append([2,(f'§ {section}. ' if section else '')+text+' · '+str(k),idx[k]])
        assert headings[:len(expected)]==expected,('Bladwijzers',v)
        assert all(1<=n<=len(scans) for depth,title,n in outline)
        for i,p in enumerate(pdf):
            assert p.get_images(),(i,'ontbrekend beeld')
            if any(q['text'].strip() for q in panels[scans[i]]):
                assert p.get_text().strip(),(v,i,'ontbrekende zoeklaag')


def check(v,images=False,pdf=False):
    book=read_data(v)
    pages=book['pages']
    exercise_editor(v,book)
    printed=[p['n'] for p in pages if p['n'] and not p.get('duplicate')]
    assert printed==[i for i in range(1,LIMITS[v-1][1]+1) if i not in GAPS.get(v,[])],v
    files=sorted(f for f in SCANS.values() if f.parent.name.startswith(f'Prof. J.G. Wattjes Deel {v} '))
    scans=[int(f.stem[-3:]) for f in files]
    assert list(dict.fromkeys(p['scan'] for p in pages))==scans
    assert len(set(p['id'] for p in pages))==len(pages)
    assert {(v,p['scan']) for p in pages if p.get('duplicate')}=={k for k in DUPLICATES if k[0]==v}
    assert (OUT/f'vignet/{v:02}.png').is_file()
    idx={p['n']:scans.index(p['scan'])+1 for p in pages if p['n'] and not p.get('duplicate')}
    toc=contents(v)
    for n,title,items in toc:
        assert n in idx,(v,n)
        for section,k,text in items:assert k in idx,(v,k)
    for url in re.findall(r'^\[Scan [^\n]+?\]\((.+)\)$',markdown(v).read_text(),re.M):
        assert (markdown(v).parent/unquote(url)).is_file(),url
    if v==1:
        raw=(ROOT/'wattjes/deel-01/boek.js').read_text()
        first=json.loads(raw.partition('=')[2].strip().rstrip(';'))
        mapping={p['page']:p for p in first['pages']}
        for p in pages:
            if p.get('edition'):
                original=mapping[p['edition']]
                assert original['scan']==p['src'] and original['side']==p['side']
                p['text']=original['text']
        for k in first['drawings']:
            if k not in ('168','169','178','179','183','184','185'):
                assert ET.parse(ROOT/f'wattjes/deel-01/svg/{k}.svg').find('.//{*}path') is not None
    if v==10:
        for i in [1,2,3]:
            assert ET.parse(OUT/f'platen/10-{i}.svg').find('.//{*}path') is not None
    panels={}
    paths=0
    for i,scan in enumerate(scans):
        group=[p for p in pages if p['scan']==scan]
        panels[scan]=group
        assert [p['side'] for p in group]==([0,1] if group[0]['size'][0]>group[0]['size'][1] else [0])
        for p in group:
            assert (OUT/unquote(p['src'])).resolve()==files[i]
            x,y,r,b=p['box']
            w,h=p['size']
            assert 0<=x<r<=w and 0<=y<b<=h
            if p['n'] and not p['text']:print('Beeld zonder tekst',v,p['id'],p['n'])
        ident=f'{v:02}/{scan:03}'
        svg=OUT/f'svg/{ident}.svg'
        assert svg.is_file() and svg.stat().st_size>100
        if images:
            proof=CACHE/f'beeldproef/{ident}.json'
            assert proof.stat().st_mtime>=svg.stat().st_mtime
            ratio,marks,ink,count=json.loads(proof.read_text())
            assert count>0 and ink>0,(v,scan)
            paths+=count
            if any(q['n'] for q in group) and marks>800 and ratio<.9:
                print('Controleer lijnwerk',ident,ratio)
    if pdf:validate_pdf(v,scans,idx,panels)
    text='\n'.join(p['text'] for p in pages if not p.get('duplicate'))
    return [v,len(scans),len(printed),len(toc),sum(1 for t in toc for item in t[2] if item[0]),
            len(text.split()),book['corrections'],paths]


def report(rows,pdf):
    table=['# Controle van de Wattjes-reeks','',
           '| Deel | Scans en SVG’s | Genummerde bladzijden | Hoofdstukken | Paragrafen | Woorden | OCR-bewerkingen | SVG-paden |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for row in rows+[['Totaal']+[sum(r[i] for r in rows) for i in range(1,8)]]:
        table.append('| '+' | '.join(str(x) for x in row)+' |')
    table.extend(['','Alle beschikbare scans zijn gekoppeld. De paginavolgorde, inhoudsopgaven, lokale bewerking en het renderen van de SVG’s zijn getest.'+
                  (' Ook de beelden, zoeklagen en bladwijzers van de tien PDF’s zijn gecontroleerd.' if pdf else ''),
                  '', '## Afwijkingen in de bron','',
                  '- In deel III volgt na [scan 040](index.html#3/040R) met bladzijde 63 direct [scan 041](index.html#3/041L) met bladzijde 66. Bladzijde 64 en 65 ontbreken.',
                  '- [Deel V, scan 062](index.html#5/062L) en [deel X, scan 122](index.html#10/122L) herhalen de voorgaande spread. Beide scans zijn bewaard. De tekst telt eenmaal mee.',
                  '', '## Betekenis van de tellingen','',
                  'De bladzijdenkolom telt de beschikbare Arabisch genummerde bladzijden. Omslagen, voorwerk, advertenties en uitklapplaten blijven als scans toegankelijk. De woordtelling omvat ook het voor- en nawerk.',
                  '', 'Een OCR-bewerking is een overgenomen alternatieve lezing of een regel waarop automatische correcties zijn toegepast. Eén regel kan beide ondergaan. De telling meet geen nauwkeurigheid. Getallen, formules, kleine bijschriften en tekst tussen tekeningen kunnen nog herkenningsfouten bevatten.',
                  '', 'De SVG-paden omvatten de hele scan, inclusief letters en fotocontouren. De paden tellen geen afzonderlijke figuren. De foto’s blijven beschikbaar op de originele PNG’s.'])
    save_atomic(OUT/'controle.md','\n'.join(table)+'\n')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--beelden',action='store_true')
    ap.add_argument('--pdf',action='store_true')
    ap.add_argument('delen',type=int,nargs='*')
    args=ap.parse_args()
    rows=[]
    for v in args.delen or range(1,11):
        row=check(v,args.beelden,args.pdf)
        rows.append(row)
        print(*row,flush=True)
    if not args.delen and args.beelden:report(rows,args.pdf)
