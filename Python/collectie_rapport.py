"""Controleer de volledige inventaris, lees een steekproef met IFCCAD en schrijf het verslag."""
import argparse, csv, json, subprocess
from collections import defaultdict
from pathlib import Path
from collectie import BOOKS, ROOT, CACHE, OUT, atomic, sources, volume
from collectie_cad import CAD, inventory
from wattjes_reeks import read_data, TITLES


def report(executable):
    expected={(book,key):path for book,key,path,_ in inventory()}
    with (CAD/'register.csv').open(newline='') as stream:
        rows=list(csv.DictReader(stream))
    actual={p.relative_to(ROOT).as_posix() for p in CAD.glob('*/*.ifccad')}
    assert {row['ifccad'] for row in rows}==actual
    assert len(rows)==len(actual)==len(expected)
    groups=defaultdict(list)
    for row in rows:
        book,num=row['uitgave'],row['nummer']
        key=book+'/'+num
        src=expected.pop((book,num))
        assert src.relative_to(ROOT).as_posix()==row['bron']
        target=ROOT/row['ifccad']
        assert target.stat().st_size==int(row['bytes'])
        stamp=json.loads((CACHE/'controle'/(key+'.json')).read_bytes())
        assert stamp['version']==[p.stat().st_mtime_ns for p in (
            target,CACHE/'cad'/(key+'.json'),ROOT/row['svg'],src)]
        assert row['sha256']==stamp['sha256']
        lines=sum(int(row[t]) for t in ('tekening','detail','tekstcontour','rand'))
        groups[book].append((target,lines,int(row['hoekpunten'])))
    assert not expected
    assert sum(len(sources(b)) for b in BOOKS)==len(set(f for b in BOOKS for f in sources(b)))
    n=0
    table=['| Map | Bestanden | Polylijnen | Proefbestand | Geopend |',
           '| --- | ---: | ---: | --- | ---: |']
    for book,items in groups.items():
        target,count,_=min(items,key=lambda item:abs(item[1]-3500))
        result=subprocess.run([executable,str(target)],capture_output=True,check=True,timeout=300)
        model_count=int(result.stdout.split()[-1])
        assert model_count==count and count>0
        lines=sum(item[1] for item in items)
        n+=lines
        print(book,target.name,model_count,flush=True)
        table.append(f'| {book} | {len(items)} | {lines} | [{target.name}]({book}/{target.name}) | {model_count} |')
    pages=sum(len(read_data(volume(b))['pages']) for b in BOOKS)
    scans=sum(len(sources(b)) for b in BOOKS)
    total_bytes=sum(int(row['bytes']) for row in rows)
    extras=sum(len(items) for book,items in groups.items() if book in ('wattjes-01-figuren','wattjes-10-platen'))
    output=f"""# Controle van het tekeningenregister

De tien Wattjes-delen en de {len(BOOKS)} andere uitgaven leveren {len(rows)-extras} bronbeelden. De andere uitgaven omvatten {scans} scans en {pages} leesbladen na het splitsen van dubbele pagina’s. Daarnaast zijn er {extras} afzonderlijke figuren en samengestelde platen van Wattjes.

Het [register](register.csv) bevat {len(rows)} IFCCAD-bestanden, samen {total_bytes/1e9:.2f} GB. De {n} polylijnen omvatten ook letters, details en bladranden. Eén bestand kan meerdere tekeningen bevatten.

Alle geregistreerde bestanden hebben een technische controle en een SHA-256-controlesom. De steekproef hieronder is met de officiële IFCCAD-bibliotheek gelezen. De laatste kolom geeft het aantal objecten dat de lezer in het proefbestand vond. Dat aantal komt per bestand overeen met het register.

De controles bewijzen geen volledige tekst- of maatrevisie. Vergelijk bij gebruik altijd de geometrie en maatvoering met de scan. Zie ook de [werkwijze](README.md).

"""
    atomic(CAD/'controle.md',output+'\n'.join(table)+'\n')
    print(output.splitlines()[4])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('lezer',type=Path,help='Uitvoerbaar bestand van Python/boeken-cad')
    report(parser.parse_args().lezer.resolve())
