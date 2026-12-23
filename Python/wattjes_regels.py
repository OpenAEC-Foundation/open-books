"""Koppel OCR-regels aan de ongewijzigde scan, in pixels op de bronscan."""
import argparse
import json
from pathlib import Path
from wattjes import BOOK, PARTS, source
from wattjes_ocr import regions


def lines(folder, page):
    n, side = source(page)
    x, y, _, _ = regions(n)[side]
    groups = {}
    for row in (folder / f'{n:03}-{side}.tsv').read_text(encoding='utf-8').splitlines()[1:]:
        fields = row.split('\t', 11)
        if len(fields) != 12 or fields[0] != '5' or not fields[11].strip():
            continue
        key = tuple(fields[2:5])
        left, top, width, height = map(int, fields[6:10])
        groups.setdefault(key, []).append((left, top, left+width, top+height, fields[11]))
    for words in groups.values():
        a = min(w[0] for w in words)
        b = min(w[1] for w in words)
        c = max(w[2] for w in words)
        d = max(w[3] for w in words)
        text = ' '.join(w[4] for w in words)
        if len(text) > 3 and 9 < d-b < 120:
            yield [x+a//2, y+b//2, (c-a)//2, (d-b)//2, text]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    folder = parser.parse_args().folder
    result = {str(page): list(lines(folder, page)) for _, _, _, pages in PARTS for page in pages}
    (BOOK / 'regels.js').write_text('const regels = ' + json.dumps(result, ensure_ascii=False) + ';\n', encoding='utf-8')
