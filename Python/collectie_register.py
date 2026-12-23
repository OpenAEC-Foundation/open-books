"""Publiceer het lokale, doorzoekbare tekeningenregister, met controlegetallen in CSV."""
import csv, io, time, argparse, collections
import orjson as js
from collectie import BOOKS, ROOT, CACHE, OUT, atomic, volume, natural
from collectie_cad import CAD, inventory
from collectie_controle import svgfile
from wattjes_reeks import TITLES, read_data, datafile


def register(items):
    captions={}
    for b in BOOKS:
        if datafile(volume(b)).exists():
            for page in read_data(volume(b))['pages']:
                if page.get('checked') and not page['side']:
                    captions[(b,page['id'][:-1])]=page['text'].splitlines()[0][:130]
    csvout=io.StringIO(newline='')
    writer=csv.writer(csvout)
    writer.writerow(['uitgave','nummer','bron','svg','ifccad','breedte_px','hoogte_px','tekening','detail','tekstcontour','rand','hoekpunten','bytes','sha256','bijschrift'])
    books={}
    for b in [f'wattjes-{i:02}' for i in range(1,11)]+['wattjes-01-figuren','wattjes-10-platen']+list(BOOKS):
        if b in BOOKS:
            v=volume(b)
            title=BOOKS[b][1]+' · '+BOOKS[b][2]
        else:
            v=int(b[8:10])
            title={'wattjes-01-figuren':'Wattjes I · Losse figuren', 'wattjes-10-platen':'Wattjes X · Uitvouwplaten'}.get(b,f'Wattjes {v} · '+TITLES[v-1])
        books[b]=dict(title=title,id=v,ready=datafile(v).exists(),count=0,files=[])
    total=0
    for b,num,path,_ in items:
        book=books[b]
        book['count']+=1
        key=b+'/'+num
        meta=CACHE/'cad'/(key+'.json')
        if not meta.exists():continue
        cad=CAD/(key+'.ifccad')
        svg=svgfile(b,num,path).relative_to(ROOT).as_posix()
        check=CACHE/'controle'/(key+'.json')
        m=js.loads(meta.read_bytes())
        if not cad.exists():continue
        sha=''
        if check.exists():
            result=js.loads(check.read_bytes())
            if result['version'][0]==cad.stat().st_mtime_ns:sha=result['sha256']
        writer.writerow([b,num,m['source'],svg,'ifc-cad/'+key+'.ifccad',*m['size'],*m['layers'][1:],m['vertices'],m['bytes'],sha,captions.get((b,num),'')])
        book['files'].append([num,path.name,svg,sum(m['layers']),m['bytes'],int(bool(sha)),captions.get((b,num),'')])
        total+=bool(sha)
    for book in books.values():
        book['files'].sort(key=lambda row:natural(ROOT/row[0]))
    atomic(CAD/'register.csv',csvout.getvalue())
    atomic(CAD/'register.js',b'window.banden='+js.dumps(books)+b';\n')
    print(sum(len(b['files']) for b in books.values()),'bestanden,',total,'gecontroleerd van',len(items),flush=True)
    return total==len(items)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--volgen',action='store_true')
    a=parser.parse_args()
    items=list(inventory())
    while not register(items) and a.volgen:time.sleep(45)
