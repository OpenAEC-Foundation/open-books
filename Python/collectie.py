"""Bronvolgorde en redactie van de overige banden van Open Books."""
from pathlib import Path
import re, json, os
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'collectie'
CACHE=ROOT/'output/collectie'
BOOKS={
'paneeldeuren':('Paneeldeuren','Paneeldeuren','Voorbeelden en details'),
'bosboom':('Stadssteenhouwer','Cort onderwys van de vyf colommen','Symon Bosboom'),
'gugel-platen':('Prof. E.H. Gugel Architectonische Vormenleer 1880','Architectonische vormleer · Platen','Prof. E.H. Gugel'),
'gugel':('Prof. E.H. Gugel Architectonische Vormenleer 1880 beschrijving','Architectonische vormleer · Beschrijving','Prof. E.H. Gugel'),
'zwiers':('L. Zwiers','Houtconstructies','L. Zwiers'),
'staal':('Ir A.P. Potma','Staalconstructies','A.P. Potma en J.E. de Vries'),
'gbv':('1950 G.B.V.', 'Gewapend Beton Voorschriften','G.B.V. 1950'),
'vb':('1974 VB','Voorschriften Beton','VB 1974/1984 · NEN 3880'),
'bernoulli':('Bernoullis','Bernoulli’s Vademecum','J.G. van Gendt jr. en I. Franco · 1902'),
'statik':('Entstehung','Entstehung, Folgen und Prüfung der statischen Berechnung','Duitstalige uitgave'),
'vandepitte-1':('Prof. D. Vandepitte Berekening van Constructies Boekdeel I','Berekening van constructies · I','Prof. D. Vandepitte'),
'vandepitte-2':('Prof. D. Vandepitte Berekening van Constructies Boekdeel II','Berekening van constructies · II','Prof. D. Vandepitte'),
'vandepitte-3':('Prof. D. Vandepitte Berekening van Constructies Boekdeel III','Berekening van constructies · III','Prof. D. Vandepitte'),
'nazari':('Nazari Dordtse Gevel.pdf','Dordtse gevel','Lara Nazari'),
}
def atomic(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+f'.{os.getpid()}.tmp')
    tmp.write_bytes(data if isinstance(data,bytes) else data.encode())
    tmp.replace(path)

def natural(path):
    return [int(s) if s.isdigit() else s for s in re.split('(\\d+)',path.name.lower())],path.name

def sources(book):
    prefix=BOOKS[book][0]
    if book=='nazari':
        return [OUT/'bron'/f'{i:03}.png' for i in range(1,17)]
    folder=ROOT/prefix if (ROOT/prefix).exists() else next(ROOT.glob(prefix+'*'))
    files=sorted([f for f in folder.iterdir() if f.suffix.lower() in {'.png','.jpg','.jpeg'}],key=natural)
    if book=='bosboom': files.sort(key=lambda f:(int(re.search(r'(\d+)[a-z]?$',f.stem)[1]),f.name))
    # Het laatste losse blad in de map van III vervolgt punt 4 op 1_583
    # met punt 5 en eindigt vóór § 3.2.3.2 op 1_585. Bewaar de bron op zijn plaats.
    if book=='vandepitte-3':
        files=[f for f in files if f.name!='].jpg']
    if book=='vandepitte-1' and not (folder/'1_584.jpg').exists():
        stray=ROOT/BOOKS['vandepitte-3'][0]/'].jpg'
        if stray.is_file():files.insert(files.index(folder/'1_585.jpg'),stray)
    return files

def rotation(book,n):
    if book=='gbv':
        if n==16:return 180
        if 10<=n<=40 or n in (42,43):return 90
    return 0


def read_ocr(path):
    record=json.loads(path.read_bytes())
    # De eerste TSV-export bevatte ook de woordindex en relatieve x-coördinaten.
    book=path.parent.name
    w,h=record['size']
    scale=min(1.55,1650/h)
    if book=='gugel-platen':scale=min(1.,2320/max(h,w))
    if book.startswith('vandepitte'):scale=1.1
    for side,page in enumerate(record['pages']):
        for word in page['words']:
            if len(word)==10:
                del word[3]
                word[3]+=side*(w//2)
                word[6]=round(word[6]/scale)
    return record


def volume(book):
    return 11+list(BOOKS).index(book)


def slug(v):
    if not 11<=v<11+len(BOOKS):
        raise ValueError('Onbekend boek')
    return list(BOOKS)[v-11]
