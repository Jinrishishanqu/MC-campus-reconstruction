"""Check locally saved school PDFs against the evidence index. Requires pypdf."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

from pypdf import PdfReader


HERE = Path(__file__).parent


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f))[1:]


def check(folder):
    sources = {r[0] for r in read(HERE.parent / 'data' / 'sources.csv')}
    records = read(HERE / 'planning.csv')
    found = set()
    count = manual = 0
    for key, ref, pages, anchors, digest, url in records:
        if ref not in sources or key in found or not url.startswith('https://'):
            raise ValueError(f'bad reference {key}')
        found.add(key)
        path = folder / (key + '.pdf')
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'{key} changed, check revision and page breaks')
        doc = PdfReader(path)
        if int(pages) != len(doc.pages):
            raise ValueError(f'{key} page count')
        for entry in anchors.split('|'):
            index, term = entry.split(' ', 1)
            if not 1 <= int(index) <= len(doc.pages):
                raise ValueError(f'{key} page {index}')
            page = doc.pages[int(index) - 1]
            if term.startswith('@'):
                print(f'{key} p.{index} manual inspection: {term[1:]}')
                manual += 1
                continue
            if term not in ''.join(page.extract_text().split()):
                raise ValueError(f'{key} p.{index} missing {term}')
            count += 1
    print(f'{len(found)} documents, {count} text matches, {manual} manual references')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    check(parser.parse_args().folder)
