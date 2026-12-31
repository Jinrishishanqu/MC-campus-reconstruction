"""Prepare vector outlines of whole inscriptions, not a font or web resource."""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont, ImageDraw
import shapely as sh

TEXT=['中南大学','图书馆','民主楼','和平楼','冶金馆','采矿楼','升华楼','体育馆',
      '二食堂','礼堂','第一教学楼','升华','云麓园','琢','中南大学一食堂',
      '江湾商学楼','升华大道','求知路','新民路','楚怡路','清水路','升华学生公寓',
      '第三教学楼','第二教学楼','中南大学图书馆','体育场','校史馆','潇湘校区',
      '麓南校区','岳麓山校区','和声堂','毓秀楼','职工医院','三一大楼','金贵楼',
      '中南大学地质博物馆','地球科学楼','问渠','七食堂','八食堂','憩园','风华园','半月湖','荷花池',
      '自动化学院','物理学院','化学化工学院','建筑与艺术学院','医学生命科学大楼',
      '中南大学二食堂','CENTRAL SOUTH UNIVERSITY','CSU','月云亭','文法楼','中南讲堂','憩园广场','云麓学术交流中心',
      '中南大学马克思主义学院','过刊室','图书阅览室','多功能报告厅','自习室','403','407','408','520',
      '123','210','221','230','234','301','329','101','法学院','人文学院','国学研究中心',
      '总服务台','红旗书吧','新书阅览区','外文图书阅览室','自助借还','检索工具书阅览室','报告厅','书库','研讨室','阅览室',
      '中南大学体育馆','游泳馆','羽毛球馆','运动员休息室','更衣室','新闻发布厅','健身房','裁判休息室',
      '桃花公寓C栋','值班室','洗衣房','活动室','淋浴间','工具间',
      '中南大学校史馆','典藏故事','最忆中南','知行合一','经世致用','百年中南','务实报国','百年华章','源远流长',
      '时代新篇','凯歌奋进','校友之家','会议室','贵宾室','座谈室','茶室','校史陈列','校友书屋','互动体验',
      '清华','热烈庆祝韶山铁路通车','中南工业大学','湖南医科大学','长沙铁道学院','2000','2024','序厅','校友服务','接待室','百年校史',
      '地质博物馆','地球奥秘厅','古生物地史厅','矿物岩石厅','矿石矿床厅','珍宝观赏厅','学科史厅','科普报告厅',
      '交流空间','读书空间','地球科学与信息物理学院','海百合','古生代','中生代','新生代',
      '112','124','127','214','216','217','324','338','341','424','507','108','B1',
      '1','2','3','4','5','6','7','8','9','0','24',
      '礦業天下','MINING BUILDING','1956','懿德馆','模型室','教学实验室','资源与安全工程学院',
      '218','222','223','224','227','T301','T302','开水间','实验室','电梯',
      'A','B','C','D','座','层','教室','阶梯教室','综合教学楼','教学区','连廊','楼梯','出口','楼层索引']


def outlines(text,font):
    size=font.size
    w,h=size*len(text)+16,size+16
    image=Image.new('L',(w,h))
    ImageDraw.Draw(image).text((w/2,h/2),text,font=font,fill=255,anchor='mm')
    mask=np.asarray(image)>128
    y,x=np.where(mask)
    m=(x.max()+x.min()+1)*.5
    n=(y.max()+y.min()+1)*.5
    # Store the silhouette of a typeset sign. Keep holes within each character.
    g=sh.coverage_union_all(sh.box(x-m,n-y-1,x+1-m,n-y)).simplify(.91)
    g=sh.make_valid(g)
    return [[[[round(a*2),round(b*2)] for a,b in list(path.coords)[:-1]]
            for path in (p.exterior,*p.interiors)] for p in sh.get_parts(g)
            if p.geom_type=='Polygon' and p.area>3]


if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('--font',default='C:/Windows/Fonts/NotoSansSC-VF.ttf')
    args=ap.parse_args()
    font=ImageFont.truetype(args.font,100)
    font.set_variation_by_axes([640])
    labels={t:outlines(t,font) for t in TEXT}
    path=Path(__file__).parent/'data/lettering.json'
    path.write_text(json.dumps(labels,ensure_ascii=False,separators=(',',':'))+'\n','utf-8')
