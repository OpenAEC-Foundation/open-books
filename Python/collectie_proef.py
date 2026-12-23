"""Controleer leesvolgorde, bestanden, navigatie en redactie op tijdelijke kopieën."""
import json,re,shutil,tempfile
from pathlib import Path
from urllib.parse import unquote
import collectie
import wattjes_reeks as r
from collectie import BOOKS, ROOT, OUT, sources, volume


def check(book,work):
    n=volume(book)
    data=r.read_data(n)
    pages=data['pages']
    ids={p['id'] for p in pages}
    scans=sources(book)
    assert len(pages)==len(ids)
    assert {p['scan'] for p in pages}==set(range(1,len(scans)+1))
    md=r.markdown(n).read_text()
    bars=re.split(r'^## (\d{3}[LR]) · [^\n]+\n\n\[Scan [^\n]+\n\n',md,flags=re.M)
    assert bars[1::2]==[p['id'] for p in pages]
    meta=json.loads((OUT/'catalogus.js').read_text().partition('=')[2].strip().rstrip(';'))[n-11]
    assert meta['id']==n and meta['slug']==book and meta['ready']
    def valid(t):
        return t in ids if isinstance(t,str) else 1<=t<=len(scans)
    assert valid(meta['start'])
    for k,title,_ in meta['toc']:assert valid(k),(book,k,title)
    for p,text in zip(pages,bars[2::2],strict=True):
        assert text.strip()==p['text'],(p['id'],'Markdown')
        assert p['filename']==scans[p['scan']-1].name
        for src in (p['src'],p['original']):
            assert (ROOT/'wattjes/reeks'/unquote(src)).resolve().is_file(),src
        left,top,right,bottom=p['box']
        assert 0<=left<right<=p['size'][0] and 0<=top<bottom<=p['size'][1]
    for path in (r.datafile(n),r.markdown(n)):
        dest=work/path.relative_to(OUT)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest)
    collectie.OUT=work
    try:
        r.sync(n)
        assert r.read_data(n)==data
        page=next(p for p in pages if p['text'])
        old=page['text']
        new=old+'\n\nRedactieproef.'
        r.store_text(n,page['id'],old,new)
        r.sync(n)
        assert next(p for p in r.read_data(n)['pages'] if p['id']==page['id'])['text']==new
        try:r.store_text(n,page['id'],old,'Eerdere versie')
        except ValueError:pass
        else:raise AssertionError('Verouderde versie geaccepteerd')
    finally:collectie.OUT=OUT
    print(book,len(pages),len(scans),'OK',flush=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as work:
        for b in BOOKS:
            if r.datafile(volume(b)).is_file():check(b,Path(work))
            else:print(b,'nog niet opgebouwd')
