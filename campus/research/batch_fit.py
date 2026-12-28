"""Review this closed batch from the existing DWG caches. Offline only."""
import csv,json,hashlib,argparse
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RAW=ROOT/'local/tri/trade'
OUT=HERE.parent/'data/batch.json'


def rows():return list(csv.DictReader((HERE/'drawings.csv').open(encoding='utf-8-sig')))


def points(e):
    q=e.get('vertices')
    if not q:q=[e[k]for k in ('startPoint','endPoint')if k in e]
    return np.array([[p['x'],p['y']]for p in q])/1000 if q else np.empty((0,2))


def load(k):return json.loads((RAW/(k+'.json')).read_bytes())


def block(k):
    return {v['name']:v['entities']for v in json.loads((RAW/(k+'.blocks.json')).read_bytes())}


def data():
    allrows=rows()
    # Stage 30 added exactly the final 55 entries.
    selected=allrows[-55:]
    assert len(selected)==55 and selected[0]['key']=='ylFitIntro'
    decisions={
     'S58CAD':('model','门厅、活动室与雨棚按建筑平面对照五月柱梁，54 个车位按总图分组，坡路保留两个 40.30/39.00 高程约束。'),
     'CHCAD':('model','以三层修缮图恢复墙线、楼梯、门窗和公共走廊。结构图用于核对洞口，装修图确定墙裙、蓝门及踢脚。'),
     'MINCAD':('model','采矿楼结构轴线、楼梯剖面、闷顶和夹层底图已落实。'),
     'YLCROSS':('design','提供报告厅座椅与景观构件的独立设计参考。其他楼层、支护、灯位和机电仅核对用途和版本，缺少竣工定位的部分未放入现状场景。'),
     'LNCAD':('design','庭院轮廓、坐凳和停车棚制作独立参考模型。初设与现场阶段有差异，地库、庭院绝对标高与种植位置不作竣工外推。'),
     'XDCAD':('design','宿舍项目的单/双侧车棚、消防门、景墙及围栏做独立构件。材料和通用做法用于区分构件，地块按既有总图。'),
     'ALCAD':('crosscheck','7 月底图与原建筑轴距一致。10 月优化内容主要为安防、通信和报告厅音视频，保留已核对的空间，避免据机电符号新增墙体。')}
    inventory=[]
    for r in selected:
        key=r['key'];f=RAW/(key+'.dwg')
        assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'],key
        d=load(key)
        blocks=block(key)
        mode,note=decisions[r['reference']]
        inventory.append(dict(**r,disposition=mode,processing=note,
                              entities=len(d),blocks=len(blocks)))
    chairs=[e for e in load('ylFitHall') if e['type']=='INSERT'and e.get('name')=='大剧院+文化中心-夏$0$520'
            and e.get('ownerBlockRecordSoftId')=='1F']
    seats=[]
    for e in chairs:
        a=e['insertionPoint'];x,y=a['x']/1000,a['y']/1000
        angle=e.get('rotation',0)-np.pi/2
        forward=abs(e.get('rotation',0)-np.pi/2)<.01
        seats.append([round(y+423.591063,4),round(366.65-x,4),round(float(angle),5),forward])
    assert len(seats)==521 and sum(s[3]for s in seats)==9
    src=block('lnYardCourt')['*Model_Space']
    keep={'23971':'paving','23939':'terrace','2391C':'planter','2391D':'planter_inside','23959':'landing'}
    court=[]
    for e in src:
        if e['handle']not in keep:continue
        p=points(e)-[44195,95365]
        # Vertices are in source drawing units. The local design study is
        # a plane. Arc bulges are retained separately for resampling.
        court.append(dict(handle=e['handle'],kind=keep[e['handle']],
                          xy=np.round(p,4).tolist(),bulges=[v.get('bulge',0)for v in e['vertices']]))
    assert len(court)==5
    return dict(scope='阶段 30 已收集资料，关闭新搜集',drawings=inventory,
                cross_hall=dict(labelled_capacity=516,audience=512,reverse_seats=9,seats=seats,
                                note='图块数量与文字标注不一致。只保存可读实例，不将设计认定为竣工实物。'),
                court=court,
                examples=dict(
                  cross_bench=[3.,.6,.45],cross_planter=[1.5,.6,.5],
                  lunan_bench=[2.4,.5,.55],
                  xiao_shelter_single=[16.,2.5,2.75],
                  xiao_shelter_double=[8.,4.4,2.75],
                  xiao_bike_pitch=.8,xiao_gate_opening=4.5,
                  xiao_pedestrian_opening=1.2,xiao_sign=[6.,.35,1.6],
                  xiao_hedge_bay=[2.4,.60,2.10]))


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args()
    obj=data();s=json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n'
    if args.check:assert OUT.read_text('utf8')==s
    else:OUT.write_text(s,'utf8')
    from collections import Counter
    print('Closed batch',len(obj['drawings']),Counter(r['reference']for r in obj['drawings']))
    print('Hall labelled/decoded',obj['cross_hall']['labelled_capacity'],len(obj['cross_hall']['seats']))
    print('Court',[(r['handle'],len(r['xy']))for r in obj['court']])

if __name__=='__main__':main()
