"""Verpak IFCCAD en SVG per boek met bronpaden en gecontroleerde checksums."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]


def bundle(folder, name, rows):
    target = folder / (name + '.zip')
    tmp = target.with_suffix('.tmp')
    with ZipFile(tmp, 'w', compression=ZIP_DEFLATED, compresslevel=2) as archive:
        for row in rows:
            cad, svg = row['ifccad'], row['svg']
            data = (ROOT / cad).read_bytes()
            if sha256(data).hexdigest() != row['sha256']:
                raise ValueError(cad)
            archive.writestr(cad, data)
            archive.write(ROOT / svg, svg)
    tmp.replace(target)
    print(name, len(rows), target.stat().st_size, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('map', type=Path)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    args.map.mkdir(parents=True, exist_ok=True)
    names = defaultdict(list)
    with (ROOT / 'ifc-cad/register.csv').open() as stream:
        for row in csv.DictReader(stream):
            names[row['uitgave']].append(row)
    with ThreadPoolExecutor(args.jobs) as pool:
        tasks = [pool.submit(bundle, args.map, name, rows) for name,rows in names.items()]
        for task in tasks:
            task.result()


if __name__ == '__main__':
    main()
