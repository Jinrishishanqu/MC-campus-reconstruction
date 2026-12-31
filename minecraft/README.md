# 中南大学三校区 · Java 26.3 采矿楼北门版

从当前网页快照里的同一份 CSU.glb 生成一个可直接放入 saves 的新世界。三校区共用坐标系，包含主场景里的室内、桥梁、坡地、道路和校外山体。只读本机已安装的游戏版本及其依赖。生成器不会寻找、打开或修改任何已有玩家存档。

[建筑构件、材质方案与 26.3 采矿楼窗样试验](research/README.md) · [自然色版转换调研、算法与对照结果](转换调研.md)

## 进入校园

在单人游戏选择「中南大学 · 三校区｜采矿楼北门 26.3」。出生在岳麓山校区采矿楼北侧前坪，方块坐标为 `-2167 67 -2871`，朝南略偏西。绕过雕像进门，沿二号梯上楼，从二层东侧走廊进入 218 或 223。西侧夹层庭院比前坪低 7 格。默认创造、和平、晴天正午，关闭时间天气推进、生物生成和随机刻。双击空格飞行。角色眼睛低于部分桌面，升起一两格可以看清陈设。木门初始敞开，可右键开关。

| 地点 | 聊天栏命令 |
|---|---|
| 潇湘 D 座 | `/function csu:xiaoxiang` |
| 麓南三教 | `/function csu:lunan` |
| 岳麓山牌楼 | `/function csu:yuelushan` |
| 采矿楼前坪、门厅 | `/function csu:caikuang`、`/function csu:caikuang_hall` |
| 采矿楼西院、二号主梯 | `/function csu:caikuang_court`、`/function csu:caikuang_stair` |
| 采矿楼二层两间会议室 | `/function csu:caikuang_218`、`/function csu:caikuang_223` |
| 桃花公寓 C 栋三层弧窗活动室 | `/function csu:taohua_lounge` |
| 麓南二教 101 教室 | `/function csu:class101` |
| 岳麓山化学楼 | `/function csu:huaxue` |
| 五舍、八舍活动室 | `/function csu:wushe`、`/function csu:bashe` |
| 体育馆、游泳馆 | `/function csu:gym`、`/function csu:pool` |
| 校史馆、地质博物馆 | `/function csu:museum`、`/function csu:geology` |

随存档附 csu 数据包，在本世界内设置虚空生物群系的颜色并提供 26 个手动传送函数，`校园导览.md` 同时列出原版坐标命令。主世界的生成器只产生空气，关闭地物、湖泊及结构。校园边缘外即虚空。下界和末地保留原版地形生成器。

## 这版做了哪些改动

v41 主场景仍按每米 2 格转换。采矿楼及楼内坐标整体转过 180°，前坪、雕像、门廊、石阶对接北侧道路。对有结构标记的窗、门和桌椅，使用 [GDPC 8.1.0](https://pypi.org/project/gdpc/8.1.0/) 的方块、朝向变换和[几何放置接口](https://gdpc.readthedocs.io/en/stable/api/gdpc.geometry.html)。[fittings.py](fittings.py) 在本地记录旋转后的放置范围，交给三校区生成器统一处理墙体、周围地形和方块连接。转换可离线完成，不需要安装 GDMC 服务端、建造模组或资源包。

| 在模型里识别到的构件 | 北门版的处理 |
|---|---|
| 岳麓山、麓南的 47,845 组普通窗、875 组教室窗和 238 组采矿楼窗 | 分层确定窗洞。斜墙转折处补相邻玻璃板，窗台用倒置楼梯，部分窗楣加半砖。740 处阳台、阳光房等保留原模型 |
| 岳麓山 161 处、麓南 82 处、潇湘 D 座 6 处双扇入口 | 按地面和墙向放门槛、门框、过梁和左右铰链木门，预留门前后通道 |
| 采矿楼走廊 147 处、北门 1 处、桃花 C 栋 10 处门洞 | [access.py](access.py) 读取原楼层的开口坐标，保留通行净空，在厚墙上补门扇、门楣和横亮 |
| 连排桌椅与独立座椅 | 2,316 组桌椅、644 把独立椅按模板整组放入。其中 31 组桌椅、33 把椅子调整了位置，每轴至多一格。桌上 62 张纸贴合半砖 |
| 道路、天桥和下穿道 | [Paving.java](Paving.java) 把标线放在路面上，用半砖和定向楼梯缓和高差，去掉桥下侵入车道的 558 个土方块 |

采矿楼有 1,176 个 `block_display` 展示实体，表现窗框、三拱窗、楼铭、纪念球、台座凸棱、纸张和投影图形。玻璃板、门、金块内芯、台座仍为真实方块。展示实体无碰撞，拆除附近方块后会保留。楼铭在砖面上平移了约 0.42 米，省略了过小的英文与年份。原模型中只有外壳的楼仍保留外壳。雕像背面、房间开间、地坪和退距含拟合，依据及局限见[工作记录](../campus/工作记录.md)。交通设施和家具用途尚未做成游戏机制。

## 从已发布模型复现

在仓库根目录执行，需要 Python 3.11、NumPy、SciPy、Shapely 2、Pillow、JDK 25 和本机已经安装的 26.3 版本目录。下例用 uv 把 GDPC 单独装到 `build/mc-gdpc`，这一步只需做一次。路径指向含同名 jar、json 的实例，依赖在同一游戏根目录的 libraries 下。命令中的实例名和 JDK 路径按本机环境填写。使用新的工作和输出目录，生成器遇到同名目录直接退出。

```powershell
$py = '.venv/Scripts/python.exe'
uv pip install --python $py --target build/mc-gdpc 'gdpc==8.1.0' 'numpy<2.3'
& $py -B -X utf8 tools/extract_preview.py build/published/CSU.glb
& $py -B -X utf8 minecraft/convert.py --instance '游戏根目录/versions/26.3-Fabric 0.20.0' --jdk "$env:APPDATA/.minecraft/runtime/java-runtime-epsilon" --glb build/published/CSU.glb --work build/mc-01 --out output/minecraft/mc-01
```

输出目录中有可解压的 `CSU-26.3-NorthGate.zip`、导览、简化预览、方块统计和测试记录。单人游戏使用解压后的 `CSU-26.3-NorthGate` 文件夹，`level.dat` 应在该目录第一层。复现时不要覆盖已游玩的世界。游戏本体、依赖、临时区块及玩家存档均不提交。

## 拖动比较源模型和存档

打开导出目录的 `复原对照.html`。页面内嵌全部图片，可以单独转移并在离线环境中打开。默认显示北前坪，左右拖动比较同一相机下的建筑。另有角色眼高、5 张可放大近景、26 个传送命令以及按校区筛选的路线表。点「采矿楼动线」的「放大」，切换到一层或二层查看存档切片。上北下南，橙点为路线经过的门。平面图外轮廓取自源模型，内部方块来自已写入的区域文件。

生成器会写出 `验收.json`，记录模型摘要、存档摘要、出生点、路线、碰撞检查、水平切片等。若输入 GLB 同级有匹配的 `verification.json` 和 `renders/Walk*.png`，会同时生成对照页。单从网页提取 GLB 时没有原始渲染图。补齐相同版本的渲染输出后，可执行以下命令，不需要再转换存档。第二条命令需要项目验收环境的 Playwright 和 Edge。

```powershell
& $py -B -X utf8 minecraft/review.py output/minecraft/mc-01 --renders output/campus/renders
& $py -B -X utf8 minecraft/check_review.py output/minecraft/mc-01 --screenshots build/mc-review
```

上述检查以离线临时浏览器运行，复制命令时用模拟剪贴板，覆盖 320 到 1440 像素的排版。11 组机位沿用 Blender 相机的位置、目标与焦距，9 个可切换的角色视角按实际落点向上 1.62 格计算。角色视角不参与同机位对比。

### 与早期方块版比较

保留了自然色版的 `spots.tsv`、`previews/` 时，可用下面的命令生成历史版本的离线 `对比.html`。两个输入目录都应含这两项。机位改变的地点自动跳过。

```powershell
& $py -B -X utf8 minecraft/compare.py build/nat2/result build/mc-01/result output/minecraft/mc-01 --architecture
```

## 转换方法

1. [scene.py](scene.py) 用 [campus/model.py](../campus/model.py) 校验 GLB 摘要、实例变换和楼层。只展开主场景。T301、T302 和四组参考模型没有可靠校园定位，不放入主世界。[palette.py](palette.py) 读取本机方块纹理与模型基色纹理，保留功能材料，其余按用途和 Oklab 感知色差匹配。植被使用持久树叶。
2. [Campus.java](Campus.java) 在三角形投影面积最大的轴面上采样，竖向墙面和水平楼板分别处理。[Details.java](Details.java) 对窗格多点采样，部分桌面用半砖。保留空心建筑与楼板洞口，路灯按灯轴和发光中心重新落格。X 向东，Z 向南，模型零高对应 Y=16。校内三轴每米 2 格。校外山体高于相对 100 米的部分竖向每米 0.6 格。山顶保留在 Y=313。
3. 地表下垫七层随坡基础，水体做底和护岸，校园外不铺平面。下沉车道、覆盖段、桥面和地下室分开处理，避免从屋顶或桥面向下填实。坡道会形成一级一级的方块，部分路段需要跳跃。
4. [Architecture.java](Architecture.java) 把 363 种模板装入世界，再跨区块重算玻璃板、铁栏杆和楼梯的相邻状态。只给需要保存非默认状态的区段增加一张状态表。门扇、支撑或玻璃中部连通性检查失败时停止打包。`fittings.json` 记录模板统计，`assembly.tsv` 按校区、来源建筑、位置、构件和模板记录放置格数。普通多层窗的 `level` 是窗组内从下起算的序号，可能与楼层不同。
5. [Region.java](Region.java) 输出 26.3 的 Anvil 区域、调色板和四类高度图。[Trim.java](Trim.java) 单独写入和回读采矿楼装饰实体。灯光由游戏加载时计算。[world.py](world.py) 写入 DataVersion 5023、分离的世界生成设置及规则。传送点从模型视角附近的可站立位置选择。
6. [Walking.java](Walking.java) 以约 0.6 × 1.8 格玩家空间检查净空、门扇与梯级朝向，分别记录可达性和整格跃差。四邻域寻路同时检查上行、下行的高差。[Rooms.java](Rooms.java) 分别检查室内点位与有限范围的指定动线。[Profiles.java](Profiles.java) 检查 44 条高程剖面。
7. [Check.java](Check.java) 使用本机游戏代码加载注册表、解码世界设置、识别数据包、编译函数、逐区块读回方块，校验高度图、各状态计数、传送点及出生点。[Stored.java](Stored.java) 核对写入后的门扇、重要路线、雕像和门廊等具体坐标。[Preview.java](Preview.java) 用方块形状与展示实体生成近似视图，简化透明度、纹理和光照。
8. [PassageAudit.java](PassageAudit.java) 在同一次回读中提取一、二层切片。沿指定路线将角色的水平范围与原版碰撞盒相交，进入或离开碰撞盒时重新核对脚下支撑、可用净高和踏步高差。对照实验只临时改变检查用的碰撞形状。结果写到存档外的表格，游戏内的方块不变。

## 本次整图复核

| 记录 | 结果 |
|---|---|
| `blocks.tsv`、`states.tsv` | 原版回读 118,083 个区块，264,579,782 个非空气方块。实际使用 113 种方块、268 种状态，计数一致。174 个地形区域文件，1 个实体区域文件 |
| `details.tsv`、`windows.tsv` | 48,958 组窗中部连通。37 组至少半面接触泥土或草方块，267 组局部接土，未挖除周围坡地。407 处门洞通过检查 |
| `north.tsv`、`footsteps.tsv` | 区域文件中共复核 1,205 个位置记录，含 688 扇木门的朝向、上下半部、铰链及支撑，269 条落脚及净空记录。雕像金块全部位于 Z = −2855 或 −2854，北门 Z = −2834 |
| `clearance.tsv`、`slices.tsv` | 260 次相邻格移动分为 788 段，最小净高 2 格，12 次有高差，最大单次升降 0.5 格。关闭木门后，北门、218、223 和桃花 C 活动室的原路径均受阻。用实心方块替代两跑楼梯后均检出整格踏步。切片在 Y = 68、76，字符 `D G S # .` 依次为门、玻璃、楼梯或半砖、其他方块和空气 |
| `rooms.tsv`、`itinerary.tsv` | 18 栋的 111 条非零室内相关路径均可达，106 条无整格跃差。一般搜索可能绕至室外。另测 9 段指定路线均无整格跃差，模拟封堵北门、223、桃花 C 弧窗活动室后均按预期断路 |
| `walks.tsv`、`profiles.tsv` | 32 段常规路线可达，允许跳高一格。22,618 个剖面样本中，22,158 个中心格与设计标高相差不超过半格，22,605 个附近有落脚点。限定水平偏差 1 米、标高差 0.75 米时，44 条剖面中 41 条连通，39 条无整格跃差 |
| `detours.tsv`、`room-risers.tsv` | 半月湖曲桥和天桥南侧跨水桥需绕行，牌楼至图书馆的直线剖面穿绿化，另测实际导览点之间可走通。礼堂舞台、体育馆高区和中层、化学楼外侧、素教 B 报告厅仍有整格高差 |

这些检查不能保证每栋楼的每个房间都可达。尚未在图形客户端实测首次光照、邻块更新及帧率。建筑分件、78 个已建楼层及史料局限见[三校区建模说明](../campus/README.md)和[室内分层说明](../campus/interiors/README.md)。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。地形参考 Terrain Tiles / Mapzen、USGS SRTM 和 GMTED2010、NOAA ETOPO1。
