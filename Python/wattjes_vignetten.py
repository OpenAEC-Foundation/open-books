"""Maak de tien vignetten voor het overzicht uit de vectorplaten."""
import re
import subprocess
from wattjes_reeks import OUT

# Scan en uitsnede (x, y, breedte) per band, in het stelsel van de originele spread.
VIEWS=[(20,1485,214,566),(73,338,347,337),(52,480,493,348),
       (61,343,170,737),(34,1263,145,780),(61,358,733,375),
       (73,1318,156,847),(73,328,154,789),(52,586,337,415),(20,1475,376,643)]

if __name__=='__main__':
    (OUT/'vignet').mkdir(exist_ok=True)
    for v,(scan,x,y,w) in enumerate(VIEWS,1):
        text=(OUT/f'svg/{v:02}/{scan:03}.svg').read_text()
        text=re.sub(r'width="\d+" height="\d+" viewBox="[^"]+"',
                    f'width="640" height="384" viewBox="{x} {y} {w} {w*.6}"',text,count=1)
        subprocess.run(['rsvg-convert','-o',OUT/f'vignet/{v:02}.png'],input=text.encode(),check=True)
