"""根据一个虚构街区的楼栋、楼层和例外表，离线生成两份独立的 Java 存档。"""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from anvil import world

HERE=Path(__file__).resolve().parent
ROOMS=(-18,-9,8,17)
RISE=5
FIRST=63
STAIR="smooth_quartz_stairs[facing=south,half=bottom,shape=straight,waterlogged=false]"
GLASS="light_blue_stained_glass"
TRIM="smooth_quartz"
PAVE="smooth_stone"


def load(path=HERE/"scene.json"):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def site(cfg):
    width,depth=cfg["size"]
    if [width,depth]!=[128,96]:
        raise ValueError("本样区只定义了 128×96 格的场地。")
    grid={(x,FIRST,z):"grass_block" for x in range(width) for z in range(depth)}
    def patch(x1,z1,x2,z2,b,y=FIRST):
        for x in range(x1,x2+1):
            for z in range(z1,z2+1):
                grid[x,y,z]=b
    # 水面、滨水小路、主轴、入口接路。后续画路覆盖河面处即为桥面。
    patch(7,24,120,30,"water")
    for z in (21,32):
        patch(6,z,121,z+1,"stone_bricks")
    patch(60,0,68,95,PAVE)
    patch(4,36,123,40,PAVE)
    patch(5,82,122,85,"stone_bricks")
    patch(63,0,65,95,"polished_andesite")
    for x in (60,68):
        patch(x,23,x,31,"stone_bricks",64)
        for z in (23,31):
            grid[x,65,z]="sea_lantern"
    for x in (57,70):
        for y in range(64,71):
            patch(x,11,x+1,13,"bricks",y)
        patch(x,11,x+1,13,"sea_lantern",69)
    for y,b in ((70,TRIM),(71,"dark_prismarine"),(72,"dark_prismarine")):
        patch(54+(y-70),10,74-(y-70),14,b,y)
    for x in range(60,69,2):
        grid[x,70,10]="sea_lantern"
    for x in [10,19,28,37,46,55,73,82,91,100,109,118]:
        for z in [16,90]:
            for y in range(64,70):
                grid[x,y,z]="oak_log"
            for y,r in [(68,2),(69,2),(70,1),(71,0)]:
                for dx in range(-r,r+1):
                    for dz in range(-r,r+1):
                        if dx*dx+dz*dz<=r*r+1 and (dx or dz or y>=70):
                            grid[x+dx,y,z+dz]="oak_leaves[persistent=true,distance=1,waterlogged=false]"
    for x in (16,48,80,112):
        for y in range(64,68):
            grid[x,y,34]="polished_andesite"
        grid[x,68,34]="sea_lantern"
    taken=set()
    ids=set()
    for b in cfg["buildings"]:
        x,z=b["entry"]
        if b["id"] in ids or not b["floors"] or not (24<=x<width-24 and 47<=z<=55):
            raise ValueError("建筑标识重复、无楼层或超出样区可用边界")
        ids.add(b["id"])
        zone=set(range(x-23,x+24))
        if zone & (taken|set(range(60,69))):
            raise ValueError("占用了其他建筑或主路")
        taken.update(zone)
        patch(x-3,40,x+3,z-1,"stone_bricks")
        patch(x-7,z-5,x+7,z-1,PAVE)
        for u in (-6,6):
            patch(x+u-1,z-4,x+u+1,z-3,"azalea_leaves[persistent=true,distance=1,waterlogged=false]",64)
    return grid


def furnish(put,u,y,front,kind):
    def item(dx,dy,depth,block):
        put(u+dx,y+dy,10-depth if front else 14+depth,block)
    if kind=="classroom":
        for dx in range(-2,4):
            for dy in (2,3):
                item(dx,dy,9,"green_concrete")
        item(-2,1,7,"stripped_spruce_log")
        for row in (2,4):
            for dx in (-2,-1,2,3):
                item(dx,1,row+1,"birch_planks")
                facing="south" if front else "north"
                item(dx,1,row,"oak_stairs[facing="+facing+",half=bottom,shape=straight,waterlogged=false]")
    elif kind=="reading":
        for dx in (-3,4):
            for d in range(2,9):
                for h in (1,2,3):
                    item(dx,h,d,"bookshelf")
        for dx in (-1,0,1,2):
            item(dx,1,6,"spruce_planks")
        for dx in (-1,1):
            item(dx,1,5,"brown_concrete")
            item(dx,1,7,"brown_concrete")
    else:
        raise ValueError("无此房间模板 "+kind)


def building(grid,b,details,edits):
    x,z=b["entry"]
    accent=b["accent"]
    levels=len(b["floors"])
    def put(u,y,v,material):
        grid[x+u,y,z+v]=material
    for i in range(levels+1):
        y=FIRST+RISE*i
        for u in range(-22,23):
            for v in range(25):
                if 0<i<levels and -2<=u<=0 and 16<=v<=20:
                    continue
                edge=u in (-22,22) or v in (0,24)
                lamp=i>0 and u in (*ROOMS,0) and v in (5,12,19)
                put(u,y,v,TRIM if edge else "sea_lantern" if lamp else PAVE if i==levels else "birch_planks")
        if i==levels:
            for u in range(-22,23):
                for v in (0,24):
                    put(u,y+1,v,accent)
            for v in range(1,24):
                for u in (-22,22):
                    put(u,y+1,v,accent)
            for u in range(-3,4):
                for v in range(4,21):
                    if -2<=u<=2:
                        put(u,y+1,v,GLASS)
                        put(u,y,v,GLASS)
                    else:
                        put(u,y+1,v,TRIM)
            break
        for dy in range(1,5):
            for v in (0,24):
                for u in range(-22,23):
                    if i==0 and v==0 and -2<=u<=2 and dy<=3:
                        continue
                    a=abs(u)
                    if a<=3:
                        mat=GLASS if a!=0 else TRIM
                    elif a in (4,13,22):
                        mat=TRIM
                    else:
                        mat=GLASS if dy in (2,3) and a in (6,7,8,10,11,12,14,15,16,18,19,20) else accent
                    put(u,y+dy,v,mat)
            for u in (-22,22):
                for v in range(1,24):
                    is_window=dy in (2,3) and v%6 in (2,3,4)
                    put(u,y+dy,v,GLASS if is_window else accent)
        if i<levels-1:
            for step in range(RISE):
                for u in (-2,-1,0):
                    put(u,y+1+step,16+step,STAIR)
        if i>0:
            for u in (-3,1):
                for v in range(16,21):
                    put(u,y+1,v,TRIM)
        if not details:
            continue
        for dy in range(1,5):
            for u in (-13,-4,4,13):
                for v in list(range(1,11))+list(range(14,24)):
                    put(u,y+dy,v,"white_concrete" if dy>1 else accent)
            for v in (10,14):
                for u in range(-21,22):
                    if abs(u)<4 or (dy<4 and any(k<=u<=k+1 for k in ROOMS)):
                        continue
                    put(u,y+dy,v,GLASS if dy==3 else "white_concrete")
        for room in range(8):
            key=(b["id"],i+1,room+1)
            use=edits.pop(key,b["floors"][i])
            furnish(put,ROOMS[room%4],y,room<4,use)
    for u in range(-5,6):
        for v in range(-3,0):
            put(u,67,v,"sea_lantern" if v==-2 and u%3==0 else TRIM)
    for u in (-4,4):
        for y in range(64,67):
            put(u,y,-3,accent)


def build(cfg,details):
    grid=site(cfg)
    edits={(o["id"],o["floor"],o["room"]):o["use"] for o in cfg["overrides"]}
    if len(edits)!=len(cfg["overrides"]):
        raise ValueError("重复覆盖同一间房")
    for b in cfg["buildings"]:
        building(grid,b,details,edits)
    if details and edits:
        raise ValueError("指向了不存在的房间 "+repr(edits))
    return grid


def export(cfg,destination):
    # 独占创建，避免改写使用者已有的存档。ZIP 内第一层为两个相互独立的世界。
    archives={}
    for folder,details in [("Campus_A",False),("Campus_B",True)]:
        name="校园样区 A · 骨架" if not details else "校园样区 B · 内饰"
        files=world(build(cfg,details),cfg["spawn"],cfg["size"],name)
        for key,value in files.items():
            archives[folder+"/"+key]=value
    with ZipFile(destination,"x",compression=ZIP_DEFLATED) as z:
        for key,value in archives.items():
            z.writestr(ZipInfo(key,(2026,1,1,0,0,0)),value,compress_type=ZIP_DEFLATED)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",type=Path,default=HERE/"scene.json")
    p.add_argument("--out",type=Path,default=HERE.parent/"build"/"campus-demo.zip")
    args=p.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    try:
        export(load(args.scene),args.out)
    except FileExistsError:
        p.error(f"{args.out} 已存在，请用 --out 指定新文件名")
    print(args.out)
