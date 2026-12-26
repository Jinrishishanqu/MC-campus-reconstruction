# 离线生成样区

**虚构场地，未使用中南大学的建筑尺寸、影像、坐标或现有地图。** 这里验证的是同一份数据可以先生成带楼梯的楼体，再加房间和陈设。示例中的格数直接由程序指定，不代表真实校区的比例建议。

![从存档回读的俯视图和首层平面](preview.png)

## 直接查看

解压 [campus-demo.zip](campus-demo.zip)，把独立的 `Campus_A` 和 `Campus_B` 两个文件夹放进 Java 版对应游戏目录的 `saves` 中。每个文件夹的第一层都有 `level.dat` 和 `region`。如果存在同名目录，先给新样区换一个文件夹名。目标版本为 Java 1.21.4，创造模式。建议分别打开两份独立副本，保留原始压缩包以便再次比较。

出生位置约为 `(64, 64, 7)`。往南，即 Z 增大的方向，穿过门架、过桥，到横向步道。西侧入口为 `(32, 64, 50)`，东侧入口为 `(96, 64, 50)`。直穿大厅后向南上楼，出楼梯朝侧面绕回走廊。A 版检查道路、外墙、楼板和楼梯，B 版检查教室与阅览室。两份存档都不需要安装模组或运行建造指令。

## 调整一次

使用 Python 3.10 或以上版本，只需要标准库。在仓库根目录运行，下列命令会在本地 `build/` 下另建一个 ZIP。若同名文件已经存在，请换一个文件名。程序不会修改已有存档。

```powershell
python -B -X utf8 demo/generate.py --out build/review-01.zip
python -B -X utf8 demo/verify.py --zip build/review-01.zip
```

不传 `--out` 时，生成器默认写到 `build/campus-demo.zip`。校验器不传 `--zip` 时检查仓库中的 `demo/campus-demo.zip`。要检查自建存档，记得传入新路径。

[scene.json](scene.json) 中 `T` 楼为 3 层，`R` 楼为 2 层。`floors` 从首层向上列出各层的默认房型。每层从北到南分成两排，每排从西往东编号，北排为 1–4，南排为 5–8。`overrides` 将 T 楼一层 1 号教室改成阅览室。可以复制配置，调整楼层或单间用途，再把 `--scene local/experiments/trial-01.json` 同时传给两个命令。支持 `classroom` 和 `reading` 两种房型，使用原版方块作家具示意。

## 通过了哪些检查

[generate.py](generate.py) 根据虚构场地和楼层表生成方块，[anvil.py](anvil.py) 写入压缩的 NBT 与 Anvil 区域文件。[verify.py](verify.py) 重新解码 ZIP 中的世界数据，检查区域文件分配、区块编号、方块调色板和表面高度图，并以简化通行模型遍历。复验预置包用 `python -B demo/verify.py`。

- 默认设置下 A、B 各 48 个区块。B 新增 4,325 格，原有室外和结构方块保持不变。两个版本各有 40 个房间位置从出生点可达，A 对应预留坐标，B 对应实际分隔的房间内点。
- 人为堵上两栋楼的门后，检查器能检测到大厅不可达。撤销默认的单间替换后，差异集中在这一间房，共 78 格。
- 在当前环境连续生成两次，检查 ZIP 是否逐字节相同。与随仓库分发的样本比较时，核对文件清单、解压后的 `level.dat` 和按位置索引的区块 NBT。这样 Python 版本导致的压缩头差异不会引发误报。验证输入应是生成器直接写出的 ZIP，进游戏保存后世界元数据会变化。
- 平面图从存档中的方块数据绘制，显示屋顶俯视和约 Y=65 的剖切，保留整段楼梯并用示意色区分家具。没有启动原版客户端实测加载、光照或实际碰撞。首次试点应在目标版本中加载、步行和重进一次。

## 可迁移范围

这个最小样例只支持一个区域文件、固定场地、矩形楼、同向楼梯、预定义材料和简单楼层。没有 GIS、CAD、照片导入、多片区、任意角度、真实地形和完整的方块碰撞引擎。验证器只允许样区已知的行走方向和楼梯类型，不能作为任意地图的通行证明。不要把本样例扩成一个全校密集三维数组。正式项目要按区块写出，独立维护地点、构件规则和版本适配器。

格式参考包括 [Java 世界结构](https://minecraft.wiki/w/Java_Edition_level_format)、[区块](https://minecraft.wiki/w/Chunk_format)、[区域文件](https://minecraft.wiki/w/Region_file_format)、[1.21.4 版本标识](https://raw.githubusercontent.com/misode/mcmeta/1.21.4-summary/version.json)和[超平坦预设](https://raw.githubusercontent.com/misode/mcmeta/1.21.4-data/data/minecraft/worldgen/world_preset/flat.json)。
