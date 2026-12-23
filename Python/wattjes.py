"""Maak een bewerkbare eerste transcriptie, of bouw de lezer uit de gecorrigeerde tekst."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT / 'wattjes' / 'deel-01'
TOC = json.loads((BOOK / 'inhoud.json').read_text(encoding='utf-8'))
SCANS = sorted(ROOT.glob('Prof. J.G. Wattjes Deel 1 */*.png'))
CHAPTERS = [(i, f'{i:02}.md', title, list(range(start, end)))
            for i, ((start, title, _), end) in enumerate(
                zip(TOC, [c[0] for c in TOC[1:]] + [264]), 1)]
FRONT = ['V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']
PARTS = [(0, '00.md', 'Voorwoorden', FRONT)] + CHAPTERS


def source(page):
    # De eerste genummerde bladzijde is de rechterhelft van bestand 010.
    return divmod(page + 20 if isinstance(page, int) else 9 + FRONT.index(page), 2)


def scan_url(scan):
    return '../../' + quote(SCANS[scan].relative_to(ROOT).as_posix())


def clean(raw, page):
    """Verwijder losse tekens uit tekeningen. Bewaar de ruwe OCR buiten de editie."""
    blocks = []
    for block in raw.strip().replace('ĳ', 'ij').replace('Ĳ', 'IJ').split('\n\n'):
        lines = []
        for line in block.splitlines():
            line = line.strip()
            if not line or line == str(page):
                continue
            if (not blocks and not lines and isinstance(page, int)
                    and line.isupper() and 'HOOFDSTUK' not in line):
                continue
            if not re.search(r'[a-zA-ZÀ-ÿ]{3}', line) and not re.search(r'Fig\.|Sch\.', line):
                continue
            if page in range(2, 34) and not re.search(r'[a-zA-ZÀ-ÿ]{5}|Fig\.|Arch\.', line):
                continue
            if len(line) > 16 and len(re.findall(r'[a-zA-ZÀ-ÿ]{3,}', line)) == 1 and not re.search(r'Fig\.|Sch\.', line):
                continue
            lines.append(re.sub(r'^\$\s*(\d+)\.', r'§ \1.', line))
        if lines:
            value = re.sub(r'(?<=\w)-\n(?=[a-z])', '', '\n'.join(lines))
            blocks.append(value.replace('\n', ' '))
    return '\n\n'.join(blocks)


def transcribe(raw, output):
    output.mkdir(exist_ok=True, parents=True)
    if any((output / name).exists() for _, name, _, _ in PARTS):
        raise SystemExit('Kies een lege map voor de proefversie. Bestaande tekst blijft behouden.')
    for _, name, title, pages in PARTS:
        parts = ['# ' + title, '> Ongecorrigeerde OCR. Controleer citaten, maten en bijschriften op de scan.']
        for page in pages:
            n, side = source(page)
            label = 'rechts' if side else 'links'
            text = clean((raw / f'{n:03}-{side}.txt').read_text(encoding='utf-8'), page)
            parts.extend([f'## Bladzijde {page}', f'[Scan {n:03} · {label}]({scan_url(n)})', text])
        (output / name).write_text('\n\n'.join(parts) + '\n', encoding='utf-8')


def build():
    drawings = json.loads((BOOK / 'tekeningen.json').read_text(encoding='utf-8'))
    records = []
    for chapter, name, title, pages in PARTS:
        parts = re.split(r'^## Bladzijde (\w+)\n\n', (BOOK / name).read_text(encoding='utf-8'), flags=re.M)
        if parts[1::2] != list(map(str, pages)):
            raise ValueError(f'Controleer de paginavolgorde in {name}')
        for page, block in zip(pages, parts[2::2]):
            n, side = source(page)
            if scan_url(n) not in block.split('\n')[0] or not SCANS[n].is_file():
                raise ValueError(f'Onjuiste scan op bladzijde {page}')
            records.append(dict(page=page, scan=scan_url(n), side=side, chapter=chapter,
                                title=title, text=block.partition('\n')[2].strip()))
            if chapter == 2:
                expected = [key for key, figure in drawings.items() if figure['page'] == page]
                found = re.findall(r'^Fig\. (\d+[ab]?)\.(?= |$)', records[-1]['text'], re.M)
                if found != expected:
                    raise ValueError(f'Behoud de figuurnummers op bladzijde {page} in deze volgorde '
                                     + ', '.join(expected))
    data = json.dumps(dict(toc=TOC, pages=records, drawings=drawings), ensure_ascii=False).replace('<', r'\u003c')
    draft = BOOK / 'boek.js.tmp'
    draft.write_text('const boek = ' + data + ';\n', encoding='utf-8')
    draft.replace(BOOK / 'boek.js')
    print(f'{len(records)} bladzijden, {sum(bool(r["text"]) for r in records)} met tekst.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--proef', nargs=2, type=Path, metavar=('OCR', 'UITVOER'))
    args = parser.parse_args()
    if [int(p.stem[-3:]) for p in SCANS] != list(range(148)):
        parser.error('Verwacht de 148 scans van Wattjes, deel 1.')
    if args.proef:
        transcribe(*args.proef)
    else:
        build()
