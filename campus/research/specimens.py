"""Compare GSAM's 32 line items with GRESULT. Only dimensions reach the model."""
import argparse
import csv
from html import unescape
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'data'/'specimens.csv'


def text(s):
    return re.sub(r'\s+','',unescape(re.sub(r'<[^>]*>','',s)))


def rows(d):
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',d,re.S|re.I):
        yield [text(k) for k in re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S|re.I)]


def parse(folder):
    intent=text((folder/'GSTART.html').read_text('utf-8'))
    assert 'CGYX202300097' in intent
    count=int(re.search(r'本次购买地质标本(\d+)件',intent)[1])
    bid,award=[(folder/(key+'.html')).read_text('utf-8') for key in ('GSAM','GRESULT')]
    for raw in (bid,award):
        assert 'HD20230207-0106' in text(raw)
    # Do not claim that GRESULT restates the dimensions. All four
    # item descriptions refer the reader to a separate response.
    packs={int(r[0]) for r in rows(award) if len(r)==7 and r[0].isdigit() and r.count('详见响应文件')==5}
    assert packs=={1,2,3,4}
    items=list(rows(bid))[2:2+count]
    assert len(items)==count==32
    assert items[0][1]=='1'
    items[0]=items[0][1:]
    result=[['序号','采购包','标本','图上顺序','原值一cm','原值二cm','原值三cm','标称总高cm','模型宽cm','模型深cm','模型高cm']]
    for j,r in enumerate(items,1):
        if r[0].isdigit():
            pack=int(r[0])
            r=r[1:]
        name,summary=r[:2]
        v=[int(n) for n in re.findall(r'\d+',summary.split('（')[0])]
        cap=0
        if pack==1:cap,v=v[0],v[1:]
        a,b,c=v[:3]
        if pack==1:
            axis,model='净高在前',[b,c,a]
        elif pack==2:
            # Keep the raw values. Neither an axis order nor a mounting
            # orientation is stated. Needles and crystals stand on their bases.
            axis='轴序推定'
            model=[a,b,c] if j in (15,16,17) else [b,c,a]
        else:
            assert all(s in summary for s in ['长','宽','高'])
            axis='长宽高' if 'cm' in summary else '长宽高，单位推定'
            model=[a,b,c]
        result.append([j,pack,name,axis,a,b,c,cap,*model])
    assert [sum(row[1]==k for row in result[1:]) for k in sorted(packs)]==[3,15,10,4]
    assert sorted(set(v[2] for v in result[1:]))==sorted(v[2] for v in result[1:])
    return [[str(x) for x in row] for row in result]


if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('folder',nargs='?',type=Path,default=Path('local/tri'))
    a.add_argument('--save',action='store_true')
    options=a.parse_args()
    data=parse(options.folder)
    if options.save:
        with OUT.open('w',encoding='utf8',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows(data)
    with OUT.open(encoding='utf8') as f:
        assert list(csv.reader(f))==data
    print('GSTART quantity, GSAM dimensions, four GRESULT award rows,',len(data)-1,'specimens')
