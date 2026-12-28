"""Check the three public geotechnical tables without distributing point lists.

Optional research dependency: pdfplumber 0.11.9. Not needed to build the scene.
The local survey frame used here follows the *order* of the drawing axes.
It still needs horizontal registration before comparison with the scene.
"""
import argparse
import hashlib
from pathlib import Path
import re

import numpy as np


ROOT = Path(__file__).resolve().parents[2] / 'local/tri/trade'
# Hash, one-based page range, row count, lowest and highest valid readings.
SOURCES = {
    'interPoints': ('374c2010dc6c8544a1cbec3bf4a63139d10e28a1749a15fb713f857e67af6cc9',
                    (1, 2), 40, 41.38, 43.90),
    'smartGround': ('9aa4d5bd79bbdc7749a2901384a45e850afe7e67080d902e2a6a8b71f1a44554',
                    (20, 21), 61, 33.75, 38.97),
    'xdGround': ('e91681a679625e5b0546295ea0be2418ff09f01e508164f4815c4dd2369d02df',
                 (38, 42), 158, 34.60, 36.69),
}
HEAD = r'^\s*(\d+)\s+ZK(\d+)\s+([^\d]*?)\s*'
SPOT = r'(\d{2}(?:\.\d+)?)\s+'
NORTH = r'(9\d{4}(?:\.\d+)?)\s+'
EAST = r'(5?4\d{4}(?:\.\d+)?)\s+'
# The first two documents put drilling depth ahead of the ground height.
FIRST = re.compile(HEAD + r'[\d.]+\s+' + SPOT + NORTH + EAST)
DORMITORY = re.compile(HEAD + NORTH + EAST + SPOT)


def read(key, root=ROOT, local_table=False):
    import pdfplumber
    digest, (first, last), total, low, high = SOURCES[key]
    path = Path(root) / (key + '.pdf')
    with path.open('rb') as stream:
        assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest, key
    rows, skipped, count = {}, [], 0
    with pdfplumber.open(path) as doc:
        for page in doc.pages[first-1:last]:
            text = page.extract_text(x_tolerance=2, y_tolerance=3)
            for line in text.splitlines():
                if 'ZK' not in line:
                    continue
                count += 1
                match = (DORMITORY if key == 'xdGround' else FIRST).match(line)
                assert match is not None, (key, count)
                row, label, kind, *numbers = match.groups()
                label = int(label)
                assert int(row) == count and label not in rows and label not in skipped
                if key == 'xdGround':
                    north, east, z = map(float, numbers)
                    if '取消' in kind:
                        skipped.append(label)
                        continue
                else:
                    z, north, east = map(float, numbers)
                assert (east < 50000) == (key == 'interPoints')
                rows[label] = (east - (44000 if east < 50000 else 544000), north - 96000, z)
    assert count == total
    if key == 'xdGround':
        assert skipped == list(range(155, 160))
        assert list(rows) == [i for i in range(1, 155) if i != 85]
    else:
        assert not skipped and list(rows) == list(range(1, total+1))
    q = np.asarray(list(rows.values()))
    assert np.isfinite(q).all() and len(np.unique(q[:, :2], axis=0)) == len(q)
    assert q[:, 2].min() == low and q[:, 2].max() == high
    print(f'{key} pp. {first}–{last} | {len(q)} of {total} | {low:.2f} to {high:.2f} m')
    if local_table:
        table = root / (key + '.local.csv')
        lines = ''.join(f'{n},{x:.3f},{y:.3f},{h:.2f}\n' for n, (x, y, h) in rows.items())
        if table.exists():
            assert table.read_text('utf8') == lines, key
        else:
            with table.open('x', encoding='utf8', newline='') as stream:
                stream.write(lines)
    return q


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reports', nargs='*', help='interPoints, smartGround, xdGround')
    parser.add_argument('--folder', type=Path, default=ROOT)
    parser.add_argument('--local-table', action='store_true', help='Save or verify local comparison tables.')
    args = parser.parse_args()
    for key in args.reports or SOURCES:
        read(key, args.folder, args.local_table)
