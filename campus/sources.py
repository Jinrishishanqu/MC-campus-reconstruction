"""Make a searchable, link-only catalogue of evidence and exclusions."""
import argparse
import csv
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from layout import DATA,HERE,ROOT,OUT


def rows(path):
    with path.open('r',encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))[1:]


def js(obj):
    return json.dumps(obj,separators=(',',':'),ensure_ascii=False).replace('<','\\u003c')


def expand(k):
    r=re.fullmatch(r'(.*?)(\d+)–(\d+)',k)
    if not r:return [k]
    prefix,a,b=r.groups()
    return [prefix+str(j).zfill(len(a)) for j in range(int(a),int(b)+1)]


def alias(k):
    return re.sub(r'^xxp(\d)-',r'P\1-',k).replace('teaching-','T')


def link_key(token):
    return {'GYM':'GYM-PHOTO','LOWER':'B-MUSEUM','QSQUARE':'UPGRADE',
            'OSM · 游泳池范围':'OSM'}.get(token,token)


def catalogue():
    pages=rows(DATA/'sources.csv')
    photos=rows(DATA/'photos.csv')
    legacy=rows(ROOT/'xiaoxiang/data/references.csv')
    assert len({v[0] for v in pages})==len({v[-1] for v in pages})==len(pages)
    articles={}
    by_url={}
    links={}
    for key,group,name,notes,url in pages:
        group=group.replace('与','、')
        assert urlsplit(url).scheme in ('https','http') and urlsplit(url).hostname
        article=dict(key=key,group=group,name=name,notes=notes,url=url,host=urlsplit(url).hostname)
        articles[key]=by_url[url]=article
        links[key]=[url,name]
    records={}
    def add(key,note,page,url,w,h,sha,old=False):
        assert re.fullmatch(r'[0-9a-f]{64}',sha)
        assert all(urlsplit(p).scheme in ('https','http') for p in (page,url))
        group=by_url.get(page,{}).get('group','')
        for p,c in [('LN','麓南'),('YL','岳麓山')]:
            if re.match(p+r'\d-',key):group=c
        if old or not group:group='潇湘'
        name=by_url.get(page,{}).get('name','本科招生网 · 校园风采' if 'zhaosheng.' in page else '潇湘 v0.1 参考目录')
        label=alias(key)
        record=dict(key=key,code=label,group=group,notes=note,page=page,title=name,old=old)
        if sha not in records:
            records[sha]=dict(pixels=f'{w} × {h}',digest=sha,refs=[])
        assert records[sha]['pixels']==f'{w} × {h}'
        records[sha]['refs'].append(record)
        links[label]=[page,note]
        links[key]=[page,note]
    for entry in photos:add(*entry)
    for key,typ,pick,note,local,page,url,w,h,size,sha in legacy:
        add(key,typ+' · '+note,page,url,w,h,sha,True)
    # Public procurement portals navigate between different projects by
    # fragment. A PDF page anchor, in contrast, refers to the same document.
    def document(url):
        return url if urlsplit(url).fragment.startswith('/') else url.split('#')[0]
    all_pages={document(j[-1]) for j in pages}|{document(i[2]) for i in photos}|{document(i[5]) for i in legacy}
    counts=dict(pages=len(pages),pictures=len(records),new=len(photos),old=len(legacy),
                pages_total=len(all_pages),hosts=len({urlsplit(u).hostname for u in all_pages}))
    return dict(counts=counts,articles=list(articles.values()),images=list(records.values())),links


def references(nodes,links):
    result={}
    for n in nodes:
        for token in n['extras'].get('refs','').split(' / '):
            if not token:continue
            targets=[]
            for key in expand(token):
                if re.fullmatch(r'way/\d+',key):
                    pair=['https://www.openstreetmap.org/'+key,'OpenStreetMap 轮廓']
                else:
                    pair=links[link_key(key)]
                if pair[0] not in [p[0] for p in targets]:targets.append(pair)
            result[token]=targets
    return result


def write(folder):
    data,links=catalogue()
    print('Source index',data['counts'])
    html=(HERE/'sources.html').read_text('utf-8').replace('@@DATA@@',js(data))
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'Sources.html').write_text(html,'utf-8')
    return data['counts'],links


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUT)
    write(p.parse_args().out)
