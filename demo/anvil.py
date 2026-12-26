"""只用于本样区的 Java 1.21.4 新存档写入器。没有读取或更新已有世界的入口。"""
import gzip
import struct
import zlib

VERSION = 4189
BED = [("bedrock", 1), ("stone", 123), ("dirt", 3), ("grass_block", 1)]


def num(fmt, value):
    return struct.pack(">" + fmt, value)


def string(s):
    # 这里只使用 ASCII 与不含空字符的中文，满足本样区所需的 modified UTF-8 子集。
    b = s.encode("utf8")
    return num("H", len(b)) + b


def nbt(obj):
    def tag(v):
        if isinstance(v, tuple):
            return v
        if isinstance(v, bool):
            return 1, num("b", v)
        if isinstance(v, int):
            return 3, num("i", v)
        if isinstance(v, str):
            return 8, string(v)
        if isinstance(v, list):
            elems = [tag(i) for i in v]
            kind = elems[0][0] if elems else 0
            assert all(t == kind for t, _ in elems)
            return 9, num("B", kind) + num("i", len(v)) + b"".join(b for _, b in elems)
        if isinstance(v, dict):
            parts = []
            for k, value in v.items():
                t, payload = tag(value)
                parts.append(num("B", t) + string(k) + payload)
            return 10, b"".join(parts) + b"\x00"
        raise TypeError(v)
    return b"\x0a\x00\x00" + tag(obj)[1]


def long(n):
    return 4, num("q", n)


def packed(ids, width):
    per = 64 // width
    words = [0] * ((len(ids) + per - 1) // per)
    for i, value in enumerate(ids):
        words[i // per] |= value << (width * (i % per))
    return 12, num("i", len(words)) + struct.pack(">%dQ" % len(words), *words)


def state(name):
    base, sep, attrs = name.partition("[")
    data = {"Name": "minecraft:" + base}
    if sep:
        data["Properties"] = dict(s.split("=") for s in attrs.rstrip("]").split(","))
    return data


def section(y, blocks):
    if isinstance(blocks, str):
        states = {"palette": [state(blocks)]}
    else:
        pal = {b: i for i, b in enumerate(dict.fromkeys(blocks))}
        states = {"palette": [state(b) for b in pal]}
        if len(pal) > 1:
            states["data"] = packed([pal[b] for b in blocks], max(4, (len(pal)-1).bit_length()))
    return {"Y": (1, num("b", y)), "block_states": states,
            "biomes": {"palette": ["minecraft:plains"]}}


def chunk(cx, cz, grid, highest):
    sections = []
    # 方块在各自子区块内按 y, z, x 排列，x 变化最快。
    def base(y):
        if y == -64:
            return "bedrock"
        if y < 60:
            return "stone"
        return "dirt" if y < 63 else "air"
    cols = [(cx*16+x, cz*16+z) for z in range(16) for x in range(16)]
    maps = {k: [] for k in ["WORLD_SURFACE","MOTION_BLOCKING","MOTION_BLOCKING_NO_LEAVES","OCEAN_FLOOR"]}
    for x,z in cols:
        top = highest[x,z]
        for key in maps:
            y = top
            while y >= 63:
                block = grid.get((x,y,z),"air")
                if (block == "air" or (key == "OCEAN_FLOOR" and block=="water")
                        or (key == "MOTION_BLOCKING_NO_LEAVES" and "_leaves" in block)):
                    y -= 1
                else:
                    break
            maps[key].append(y+65)
    max_y = max(highest[c] for c in cols)
    for s in range(-4,20):
        if -3 <= s < 3:
            value = "stone"
        elif 16*s > max_y:
            value = "air"
        else:
            value = [grid.get((x,y,z),base(y)) for y in range(16*s,16*s+16) for x,z in cols]
        sections.append(section(s,value))
    return nbt({"DataVersion":VERSION,"Status":"minecraft:full","xPos":cx,"zPos":cz,
                "yPos":-4,"LastUpdate":long(0),"InhabitedTime":long(0),"isLightOn":False,
                "sections":sections,"Heightmaps":{k:packed(v,9) for k,v in maps.items()},
                "structures":{"starts":{},"References":{}},"PostProcessing":[[] for _ in range(24)],
                "block_entities":[],"block_ticks":[],"fluid_ticks":[]})


def level(name, spawn):
    flat = {"type":"minecraft:flat","settings":{
        "biome":"minecraft:plains","lakes":False,"features":False,"structure_overrides":[],
        "layers":[{"height":n,"block":"minecraft:"+b} for b,n in BED]}}
    dims = {"minecraft:overworld":{"type":"minecraft:overworld","generator":flat}}
    for k, source in [("nether",{"type":"minecraft:multi_noise","preset":"minecraft:nether"}),
                      ("end",{"type":"minecraft:the_end"})]:
        dim = "minecraft:the_"+k
        dims[dim] = {"type":dim,"generator":{"type":"minecraft:noise","biome_source":source,
                                             "settings":"minecraft:"+k}}
    return nbt({"Data":{
        "DataVersion":VERSION,"version":19133,"LevelName":name,"LastPlayed":long(0),
        "Version":{"Name":"1.21.4","Id":VERSION,"Series":"main","Snapshot":False},
        "SpawnX":spawn[0],"SpawnY":spawn[1],"SpawnZ":spawn[2],"SpawnAngle":(5,num("f",0.0)),
        "GameType":1,"Difficulty":(1,b"\x00"),"allowCommands":True,"initialized":True,
        "hardcore":False,"Time":long(5000),"DayTime":long(5000),"raining":False,
        "MapFeatures":False,"DataPacks":{"Enabled":["vanilla"],"Disabled":[]},
        "GameRules":{"doDaylightCycle":"false","doMobSpawning":"false","doWeatherCycle":"false",
                     "spawnRadius":"0","doFireTick":"false"},
        "WorldGenSettings":{"seed":long(2026),"generate_features":False,"bonus_chest":False,"dimensions":dims}
    }})


def world(grid, spawn, size, name):
    w,d = size
    assert w % 16 == d % 16 == 0 and 0 < w <= 512 and 0 < d <= 512
    highest = {}
    for (x,y,z),b in grid.items():
        assert 0 <= x < w and 0 <= z < d and 63 <= y < 320, (x,y,z)
        if b!="air":
            highest[x,z]=max(highest.get((x,z),62),y)
    region=bytearray(8192)
    for cz in range(d//16):
        for cx in range(w//16):
            payload=b"\x02"+zlib.compress(chunk(cx,cz,grid,highest),9)
            entry=num("I",len(payload))+payload
            sectors=(len(entry)+4095)//4096
            assert sectors<256
            offset=4*(cx+32*cz)
            region[offset:offset+4]=num("I", (len(region)//4096 << 8) | sectors)
            region.extend(entry.ljust(sectors*4096,b"\x00"))
    return {"level.dat":gzip.compress(level(name,spawn),mtime=0),"region/r.0.0.mca":bytes(region)}
