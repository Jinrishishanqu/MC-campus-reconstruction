"""Recover the published GLB with a stock Python 3 installation."""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1]


def extract(assets,dest):
    info=json.loads((assets/'views.json').read_bytes())
    archive=assets/'campus.bin'
    size=info['rawBytes']
    if archive.stat().st_size!=info['size'] or not 12<=size<=1024**3:
        raise ValueError('Unexpected model size. Check views.json and campus.bin.')
    if dest.exists():
        if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest()==info['sha256']:
            print('Verified existing file',dest)
            return
        raise FileExistsError('Choose a new destination: '+str(dest))
    dest.parent.mkdir(exist_ok=True,parents=True)
    h=hashlib.sha256()
    with gzip.open(archive,'rb') as source:
        head=source.read(12)
        if head!=struct.pack('<4sII',b'glTF',2,size):
            raise ValueError('Invalid GLB 2 header')
        with dest.open('xb') as output:
            try:
                output.write(head)
                h.update(head)
                while block:=source.read(1024*1024):
                    if output.tell()+len(block)>size:raise ValueError('Excess data')
                    output.write(block)
                    h.update(block)
                if output.tell()!=size or h.hexdigest()!=info['sha256']:
                    raise ValueError('GLB length or SHA-256 differs from views.json')
                output.flush()
            except BaseException:
                output.close()
                dest.unlink()
                raise
    print(info['version'],h.hexdigest(),dest)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('dest',nargs='?',type=Path,default=ROOT/'build'/'published'/'CSU.glb')
    p.add_argument('--assets',type=Path,default=ROOT/'docs'/'assets')
    a=p.parse_args()
    extract(a.assets,a.dest)
