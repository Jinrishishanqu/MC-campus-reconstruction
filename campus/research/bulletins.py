"""Read the public index of CSU announcements. Cache only listings, no credentials.

Use 'engineering' for construction calls and 'results' for results. List
pages change as new articles are published. To take a fresh snapshot give
a new cache directory or --refresh. Stop on non-public pages.
"""
import argparse
import html
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import time
from urllib.parse import urljoin
import requests

ROOT='https://czzx.csu.edu.cn/csustatic/'
TABS={'engineering':'zbgggcl','results':'zbgsgcl','intent':'zfcgyx',
      'purchases':'zbggghwfwl','awards':'zbgshwfwl'}


class Listing(HTMLParser):
    def __init__(self,tab):
        super().__init__()
        self.prefix=ROOT+tab+'/'
        self.items={}

    def handle_starttag(self,tag,attrs):
        if tag!='a':return
        props=dict(attrs)
        link=urljoin(self.prefix,props.get('href') or '')
        title=(props.get('title') or '').strip()
        match=re.fullmatch(re.escape(self.prefix)+r'(\d{8})/(\d+)\.html',link)
        if match and title:self.items[match[2]]=[title,link]


def read(client,folder,tab,n,refresh):
    fn=folder/(tab+'-'+str(n)+'.html')
    if fn.exists() and not refresh:return fn.read_text('utf8')
    name='index.html' if n==1 else 'index_'+str(n)+'.html'
    time.sleep(.63)
    url=ROOT+tab+'/'+name
    r=client.get(url,timeout=25,allow_redirects=False)
    r.raise_for_status()
    if r.status_code!=200 or 'text/html' not in r.headers.get('Content-Type',''):
        raise ValueError((url,r.status_code))
    data=r.content.decode('utf-8-sig')
    if '采购与招标管理中心' not in data:raise ValueError(url)
    fn.write_text(data,'utf8')
    return data


def index(folder,tab,refresh=False,pages=None):
    folder.mkdir(exist_ok=True,parents=True)
    listings=Listing(tab)
    with requests.Session() as s:
        head=read(s,folder,tab,1,refresh)
        plain=re.sub(r'\s+','',html.unescape(re.sub('<[^>]+>','',head)))
        n=int(re.search(r'共(\d+)页',plain)[1])
        for i in (pages or range(1,n+1)):
            assert 1<=i<=n
            page=head if i==1 else read(s,folder,tab,i,refresh)
            initial=len(listings.items)
            listings.feed(page)
            if len(listings.items)==initial:raise ValueError((tab,i,'No entries on page'))
            if i==1 or i%10==0 or i==n:print(tab,i,n,len(listings.items),flush=True)
    return listings.items


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('tabs',nargs='+',choices=TABS)
    p.add_argument('--pages',type=int,nargs='+')
    p.add_argument('--refresh',action='store_true')
    a=p.parse_args()
    for key in a.tabs:
        rows=index(a.folder,TABS[key],a.refresh,a.pages)
        (a.folder/(key+'.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=1),'utf8')
