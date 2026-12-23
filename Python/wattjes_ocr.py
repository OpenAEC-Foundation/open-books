"""Herken de afzonderlijke bladzijden van Wattjes, deel 1, zonder de scans te wijzigen."""
import argparse
import io
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]


def regions(n):
    # De rug verschuift van rechts naar links naarmate het boek vordert.
    if n == 87:
        return [(0, 0, 955, 1252), (955, 0, 1955, 1252)]
    if n in (144, 146):
        return [(0, 0, 840, 1191)]
    if n == 145:
        return [(0, 0, 810, 1191), (810, 0, 1684, 1191)]
    split = round(1292 - 0.39 * n)
    return [(205 if n < 90 else 165, 72, split - 6, 1430),
            (split + 10, 72, 2310, 1430)]


def recognize(item):
    n, path, output, fmt = item
    with Image.open(path) as scan:
        for i, box in enumerate(regions(n)):
            dest = output / f'{n:03}-{i}.{fmt}'
            if dest.exists() or (n, i) in {(2, 0), (4, 0), (8, 0), (10, 0), (142, 1)}:
                continue
            page = scan.crop(box).convert('L')
            page = ImageOps.autocontrast(page, cutoff=0.1)
            buf = io.BytesIO()
            page.resize((2 * page.width, 2 * page.height), Image.Resampling.LANCZOS).save(buf, 'PPM')
            result = subprocess.run(
                ['tesseract', 'stdin', 'stdout', '-l', 'nld', '--dpi', '300', 'quiet', fmt],
                input=buf.getvalue(), stdout=subprocess.PIPE,
                env={**os.environ, 'OMP_THREAD_LIMIT': '1'}, check=True)
            dest.with_suffix('.tmp').write_bytes(result.stdout)
            dest.with_suffix('.tmp').replace(dest)
    print(path.name, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--format', choices=['txt', 'tsv'], default='txt')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    files = sorted(ROOT.glob('Prof. J.G. Wattjes Deel 1 */*.png'))
    if [int(p.stem[-3:]) for p in files] != list(range(148)):
        parser.error('Verwacht de 148 scans van deel 1, van 000 t/m 147.')
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(recognize, ((n, files[n], args.output, args.format)
                                  for n in range(2, 147) if n != 143)))
