"""独立解码示例 ZIP，再按方块做通行检查。只检查本样区的轴向楼梯和整格净空。"""
import argparse
from collections import deque
from gzip import decompress
from io import BytesIO
from pathlib import Path
import struct
from zipfile import ZipFile
import zlib
from generate import build, export, load, HERE, ROOMS, RISE, FIRST, STAIR


def nbt(raw):
    s=BytesIO(raw)
    def number(kind):
        return struct.unpack(">"+kind,s.read(struct.calcsize(">"+kind)))[0]
    def name():
        return s.read(number("H")).decode("utf8")
    def item(t):
        if t in range(1,7):
            return number("_bhiqfd"[t])
        if t==8:
            return name()
        if t==9:
            kind=number("B")
            return [item(kind) for _ in range(number("i"))]
        if t==10:
            obj={}
            while (kind:=number("B"))!=0:
                key=name()
                assert key not in obj
                obj[key]=item(kind)
            return obj
        if t==12:
            return [number("Q") for _ in range(number("i"))]
        raise ValueError(t)
    assert number("B")==10 and name()==""
    data=item(10)
    assert s.read()==b""
    return data


def unpack(seq,bits,i):
    n=64//bits
    return seq[i//n] >> (bits*(i%n)) & ((1<<bits)-1)


def region_payloads(region):
    """按区块位置提取未压缩的 NBT，忽略压缩库与区域扇区排布差异。"""
    used={0,1}
    payloads={}
    for idx in range(1024):
        word=int.from_bytes(region[4*idx:4*idx+4],"big")
        if not word:
            continue
        start,count=word>>8,word&255
        assert not (set(range(start,start+count)) & used)
        used.update(range(start,start+count))
        buf=region[4096*start:4096*(start+count)]
        length=int.from_bytes(buf[:4],"big")
        assert buf[4]==2 and 5<=4+length<=len(buf)
        payloads[idx]=zlib.decompress(buf[5:4+length])
    assert len(used)*4096==len(region)
    return payloads


def read_world(archive,folder,cfg,reference=None):
    level_path=folder+"/level.dat"
    region_path=folder+"/region/r.0.0.mca"
    level=decompress(archive.read(level_path))
    payloads=region_payloads(archive.read(region_path))
    if reference is not None:
        assert level==decompress(reference.read(level_path)), folder+" 世界元数据与配置不符"
        assert payloads==region_payloads(reference.read(region_path)), folder+" 区块数据与配置不符"
    header=nbt(level)["Data"]
    assert header["DataVersion"]==4189 and header["Version"]["Id"]==4189
    assert [header["Spawn"+k] for k in "XYZ"]==cfg["spawn"]
    assert header["DataPacks"]["Enabled"]==["vanilla"]
    assert header["WorldGenSettings"]["dimensions"]["minecraft:overworld"]["generator"]["type"]=="minecraft:flat"
    grid={}
    chunks=len(payloads)
    for idx,raw in payloads.items():
        obj=nbt(raw)
        cx,cz=idx%32,idx//32
        assert (obj["xPos"],obj["zPos"],obj["Status"],obj["DataVersion"])==(cx,cz,"minecraft:full",4189)
        assert [s["Y"] for s in obj["sections"]]==list(range(-4,20))
        for section in obj["sections"]:
            y0=section["Y"]*16
            data=section["block_states"]
            palette=[]
            for entry in data["palette"]:
                state=entry["Name"].removeprefix("minecraft:")
                if entry.get("Properties"):
                    state+="["+",".join(k+"="+v for k,v in entry["Properties"].items())+"]"
                palette.append(state)
            if palette==["air"] or y0+15<FIRST:
                continue
            bits=max(4,(len(palette)-1).bit_length())
            if len(palette)>1:
                assert len(data["data"])==(4095//(64//bits)+1)
            for i in range(4096):
                y=y0+i//256
                if y<FIRST:
                    continue
                block=palette[unpack(data["data"],bits,i)] if len(palette)>1 else palette[0]
                if block!="air":
                    grid[cx*16+i%16,y,cz*16+(i//16)%16]=block
        tops=[62]*256
        for (x,y,z) in grid:
            if (x//16,z//16)==(cx,cz):
                i=x%16+16*(z%16)
                tops[i]=max(tops[i],y)
        assert all(unpack(obj["Heightmaps"]["WORLD_SURFACE"],9,i)==top+65 for i,top in enumerate(tops))
    assert chunks==cfg["size"][0]*cfg["size"][1]//256
    print(folder,header["LevelName"],"chunks",chunks,"non-air at Y>=63",len(grid))
    return grid


def walkable(grid,start):
    # 状态用脚下支撑块的坐标表示。仅允许沿指定楼梯升降，不能跳上家具、穿墙或过水。
    def clear(x,y,z):
        block=grid.get((x,y,z))
        return (block and block!="water" and (x,y+1,z) not in grid and (x,y+2,z) not in grid
                and ("_stairs" not in block or block==STAIR))
    def adjacent(p,q):
        x,y,z=p
        xx,yy,zz=q
        if not clear(*q):
            return False
        if y==yy:
            if grid[p]==STAIR or grid[q]==STAIR:
                return (grid[p]==grid[q] or (grid[p]==STAIR and zz==z+1) or
                        (grid[q]==STAIR and zz==z-1))
            return True
        low,high=(p,q) if y<yy else (q,p)
        return (grid[high]==STAIR and high[2]==low[2]+1 and (low[0],low[1]+3,low[2]) not in grid)
    origin=(start[0],start[1]-1,start[2])
    assert clear(*origin)
    queue=deque([origin])
    visited={origin}
    while queue:
        p=queue.popleft()
        x,y,z=p
        for dx,dz in ((-1,0),(1,0),(0,1),(0,-1)):
            for dy in (-1,0,1):
                q=(x+dx,y+dy,z+dz)
                if q not in visited and adjacent(p,q):
                    visited.add(q)
                    queue.append(q)
    return visited


def check(path,cfg):
    if not __debug__:
        raise RuntimeError("不能用 -O 跳过断言")
    # 不同 Python 版本会产生不同的 gzip 头。只在当前环境内做压缩字节对比。
    memory,repeat=BytesIO(),BytesIO()
    export(cfg,memory)
    export(cfg,repeat)
    assert memory.getvalue()==repeat.getvalue(), "同一环境连续生成的 ZIP 不一致"
    print("Local rebuild byte equality OK")
    with ZipFile(path) as z, ZipFile(memory) as reference:
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted(reference.namelist()), "样区文件清单与预期不符"
        a=read_world(z,"Campus_A",cfg,reference)
        b=read_world(z,"Campus_B",cfg,reference)
    print("Decompressed world data match OK")
    assert a==build(cfg,False) and b==build(cfg,True), "与源配置不一致"
    diffs={p for p in a.keys()|b.keys() if a.get(p)!=b.get(p)}
    assert diffs
    for x,y,z in diffs:
        assert any(abs(x-t["entry"][0])<22 and 0<z-t["entry"][1]<24 and
                   FIRST<y<FIRST+RISE*len(t["floors"]) and (y-FIRST)%RISE!=0 for t in cfg["buildings"])
    assert all(b.get(p)==block for p,block in a.items())
    print("Interior additions",len(diffs),"changed exterior cells",0)
    for name,grid in [("A",a),("B",b)]:
        reachable=walkable(grid,cfg["spawn"])
        assert (64,63,27) in reachable
        count=0
        for t in cfg["buildings"]:
            x,z=t["entry"]
            assert (x,FIRST,z) in reachable
            for i,_ in enumerate(t["floors"]):
                y=FIRST+i*RISE
                assert (x,y,z+12) in reachable
                for v in (6,18):
                    for u in ROOMS:
                        assert (x+u,y,z+v) in reachable,(t["id"],i+1,u,v)
                        count+=1
        print("Walkable target points",name,count)
    # 反例，堵住两栋楼门后必须无法进入大厅。
    closed=dict(b)
    for t in cfg["buildings"]:
        x,z=t["entry"]
        for u in range(-2,3):
            closed[x+u,64,z]="stone"
    walk=walkable(closed,cfg["spawn"])
    assert all((t["entry"][0],63,t["entry"][1]+12) not in walk for t in cfg["buildings"])
    print("Blocked-door negative control OK")
    if cfg["overrides"]:
        edit=cfg["overrides"][0]
        building=next(t for t in cfg["buildings"] if t["id"]==edit["id"])
        alt={**cfg,"overrides":cfg["overrides"][1:]}
        other=BytesIO()
        export(alt,other)
        with ZipFile(other) as z:
            variant=read_world(z,"Campus_B",alt)
        delta={p for p in b.keys()|variant.keys() if b.get(p)!=variant.get(p)}
        r=edit["room"]-1
        u=building["entry"][0]+ROOMS[r%4]
        v=building["entry"][1]+(1 if r<4 else 15)
        y0=FIRST+RISE*(edit["floor"]-1)
        assert all(u-3<=x<=u+4 and v<=z<v+9 and y0<y<y0+RISE for x,y,z in delta)
        if edit["use"]!=building["floors"][edit["floor"]-1]:
            assert delta
        print("First room override affects",len(delta),"cells within the designated room only")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scene",type=Path,default=HERE/"scene.json")
    p.add_argument("--zip",type=Path,default=HERE/"campus-demo.zip")
    args=p.parse_args()
    check(args.zip,load(args.scene))
