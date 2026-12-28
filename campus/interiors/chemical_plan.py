import json
from pathlib import Path
from math import radians
import shapely as sh
from shapely.geometry import shape,box
DATA=json.loads((Path(__file__).parents[1]/'data/chemical.json').read_bytes())
OWNER=DATA['owner']
ORIGIN=DATA['origin']
A=radians(DATA['angle'])
BASE=DATA['base']
REFS=' / '.join(DATA['sources'])
NOTE=DATA['note']
LEVELS=DATA['heights']
OUTLINE=shape(DATA['levels'][0]['outline'])
STAIRS=(-18.245,18.245)
R=2.125
WELL=sh.union_all([box(x-2.51,3.21,x+2.51,8.71)for x in STAIRS])

def footprint():
    from shapely.affinity import rotate,translate
    return translate(rotate(OUTLINE,DATA['angle'],origin=(0,0)),*ORIGIN)
