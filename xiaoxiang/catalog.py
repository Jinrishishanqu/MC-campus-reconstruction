"""Make the offline visual index from the cached evidence. No network requests."""
import csv,hashlib,html,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
RAW=ROOT.parent/'local'/'xx-refs'
TABLE=ROOT/'data'/'references.csv'
highlights={
 'teaching-45':'综合教学楼 · 设计总平面','teaching-46':'综合教学楼 · 平面与教室分布',
 'teaching-47':'综合教学楼 · 立面及剖面','xxp7-05':'D 座 · 双扇形阶梯教室航拍',
 'teaching-02':'教学楼南侧 · 扇形屋盖','xxp6-01':'D 座侧面 · 放射肋与草坡',
 'teaching-20':'教学楼 · 庭院跨梁','teaching-23':'教学楼 · 内院','teaching-25':'教学楼 · 两侧列柱',
 'teaching-29':'教学楼 · 内部楼梯','teaching-36':'教学楼 · 并行桁架廊桥','teaching-39':'教学楼 · 桥底及支承',
 'xxp6-02':'图书馆 · 西侧主入口','xxp6-03':'图书馆 · 北翼与中部高度关系',
 'xxp6-04':'图书馆 · 东向立面与水岸','xxp7-01':'图书馆 · 湖边低翼','xxp7-09':'图书馆 · 入口玻璃塔与报告厅',
 'xxp7-03':'教学片区 · 图书馆与水系','library-01':'新校区图书馆 · 远景','library-02':'新校区图书馆 · 临水面',
 'xxp3-03':'两馆 · 主馆斜墙和泳馆','xxp4-04':'体育馆 · 大台阶与斜檐','xxp4-06':'游泳馆 · 玻璃端面',
 'xx5-02':'体育馆和游泳馆 · 平台与屋顶','xx5-05':'体育场、两馆和运动区的相对位置',
 'xxp4-05':'体育场 · 单侧弧形雨篷与看台','xxp7-08':'体育场 · 西看台','xxp3-02':'北侧田径场 · 方向与划线',
 'xxp3-01':'场馆东北 · 水系与桥','xxp4-02':'场馆北侧 · 园路和桥',
 'xxp6-08':'东门 · 进校轴线和两侧楼群','xxp6-09':'东门 · 石柱与门廊',
 'xxp6-06':'素质教育中心 B 栋 · 顶部采光构造','xxp2-01':'素质教育中心 B 栋 · 底部架空',
 'build6-14':'素质教育中心 B 栋 · 位置示意','build6-05':'景观轴 · 后湖路下沉与校内桥位置',
 'build6-07':'2016 年部分项目分布图','build6-10':'地信楼与金贵楼总图','meal-01':'一食堂 · 开业时入口外墙细部'
}
def role(key):
    k,n=key.rsplit('-',1);n=int(n)
    if key in ['teaching-01','teaching-48','teaching-49','build6-16'] or k=='library' and 3<=n<=7:
        return '排除','其他馆舍或页面附图，不参与几何拟合'
    if k=='teaching':
        if n>=45:return '设计图','综合教学楼总图、平面、立剖面'
        if 3<=n<=10:return '设计图','设计手稿及空间构思'
        return '教学楼','综合教学楼及周边，参照建成时的空间关系'
    if k in ['build6','human']:return '工程资料','不同时期的规划图、施工照片或效果图，不直接认定为现状'
    if k=='library' and n>=8:return '室内候选','校图书馆多馆合页，室内位置未确认，未入模'
    if k=='meal' and n>1:return '食堂候选','校方投用报道，未用作几何测量'
    checked={'xx5-04':'排球场东北角、分段围网和路边铺地',
             'xx5-07':'北田径场、隔网、棚椅与网球场东入口',
             'xx5-09':'网球场和篮球场之间的东西向通路与灯杆',
             'xxp4-07':'北田径场东侧草地与远端毓秀楼'}
    if key in checked:return '实景核对',checked[key]
    if key in highlights:return '实景核对','实景或航拍'
    return '校园候选','来自校方潇湘校区相册或校园图片，未逐一定位'
def build_index():
    from PIL import Image
    buf=list(csv.reader((RAW/'images.csv').open(encoding='utf-8-sig')))[1:]
    root='https://jjc.csu.edu.cn'
    for j,s in enumerate(['5/BC/02/0853FC18B5ED526762904E1A51C_447B48E8_1CC0C.jpg',
                          '8/57/B1/18CC4C874655D3C3251555D4A56_9C720C57_BF22C.png',
                          '1/3F/52/2A6B8A69CD5216E38B3C958A9B6_67333392_16E78.jpg'],1):
        buf.append([f'meal-{j:02d}',root+'/info/1045/1762.htm',root+'/__local/'+s])
    rows=[]
    for key,page,url,*_ in buf:
        file='images/'+key+('.png' if key=='meal-02' else '.jpg')
        f=RAW/file
        if not f.is_file():continue
        with Image.open(f) as im: w,h=im.size;im.verify()
        category,note=role(key)
        rows.append([key,category,'是' if key in highlights else '',highlights.get(key,note),file,page,url,
                     w,h,f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest()])
    rows.sort(key=lambda x:(list(highlights).index(x[0]) if x[0] in highlights else 99,x[1],x[0]))
    with TABLE.open('w',encoding='utf-8-sig',newline='') as f:
        c=csv.writer(f);c.writerow(['编号','分组','精选','用途或判断','相对参考目录','所在页面','资源地址','宽','高','字节','SHA256'])
        c.writerows(rows)
    return rows

def gallery(rows):
    from collections import Counter
    count=Counter(r[1] for r in rows)
    print('files',len(rows),'unique',len(set(r[-1] for r in rows)),'focus',len(highlights),dict(count))
    assert all(any(x[0]==key for x in rows) for key in highlights)
    tabs=['精选','设计图','教学楼','实景核对','工程资料','室内候选','食堂候选','校园候选','排除','全部']
    buttons=''.join('<button>'+t+'</button>' for t in tabs)
    cards=[]
    for key,cat,pin,note,file,pg,url,w,h,size,sha in rows:
        text=html.escape(note)
        cards.append(f'<article data-group="{cat}" data-pin="{pin}"><a class="pic" target="_blank" href="{file}"><img src="{file}" alt="{text}" loading="lazy"></a><section><small>{key}　/　{w} × {h}</small><h3>{text}</h3><a href="{html.escape(pg)}" target="_blank" rel="noopener">出处</a>　<a href="{html.escape(url)}" target="_blank" rel="noopener">原图网址</a></section></article>')
    (RAW/'index.html').write_text('''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>潇湘校区 · 参考资料</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>
*{box-sizing:border-box}body{font:15px/1.6 system-ui,sans-serif;background:#f0f1ec;color:#1c3936;margin:4vw auto;width:92%;max-width:1460px}
h1{font-size:26px;margin:5px 0}small{font:13px system-ui;color:#53716a}h3{font-size:16px;margin:7px 0 15px;line-height:1.6}
a{color:#196558;text-underline-offset:3px;font-size:14px}
nav{position:sticky;top:0;background:#f0f1ecf7;padding:12px 0;display:flex;gap:5px;flex-wrap:wrap;align-items:center}
button,input{font:inherit;border:0;padding:7px 13px;border-radius:7px;background:white;color:inherit}input{max-width:210px}
button{cursor:pointer}button.active{background:#175346;color:white}main{margin:12px 0;display:grid;gap:18px;grid-template-columns:repeat(auto-fill,minmax(270px,1fr))}
article{background:white;border-radius:12px;overflow:hidden}section{padding:14px 18px 17px}
img{display:block;width:100%;height:220px;object-fit:contain;background:#e3e6df}
</style><small>中南大学　/　公开资料工作底稿</small><h1>潇湘校区 · 影像与设计图</h1>
<p>点击缩略图查看本地原图。精选优先展示教学楼平面、航拍、图书馆、体育设施和东门。工程方案与校园候选需要分别核验。版权归各原作者和发布方所有。</p>
<p><a href="csu-campus.mp4#t=30" target="_blank">招生片画面 · 从 00:30 看图书馆与湖桥</a>　<a href="csu-youth.mp4" target="_blank">校团委视频画面 · 未用于定位</a>　<a href="../../output/xiaoxiang/Xiaoxiang.html">三维模型</a></p>
<nav>'''+buttons+'''<input id="q" placeholder="按编号或说明筛选"><span id="num"></span></nav><main>'''+''.join(cards)+'''</main>
<script>
const bs=document.querySelectorAll('button'),q=document.getElementById('q')
function show(tab){let n=0;for(const b of bs)b.classList.toggle('active',b.textContent===tab)
for(const el of document.querySelectorAll('article')){el.hidden=!(tab==='全部'||el.dataset.group===tab||tab==='精选'&&el.dataset.pin)||!el.textContent.toLowerCase().includes(q.value.trim().toLowerCase());if(!el.hidden)n++}
document.getElementById('num').textContent=n+' 张'}
for(const b of bs)b.onclick=()=>{q.value='';show(b.textContent);window.scrollTo(0,0)}
q.oninput=()=>show(document.querySelector('button.active').textContent);show('精选')
</script></html>''','utf-8')

if __name__=='__main__':
    if TABLE.is_file() and not (RAW/'images.csv').exists():
        gallery(list(csv.reader(TABLE.open(encoding='utf-8-sig')))[1:])
    else:gallery(build_index())
