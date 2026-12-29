# 中南大学三校区 · Java 26.3 建筑细化版

从当前网页快照里的同一份 CSU.glb 生成一个可直接放入 saves 的新世界。三校区共用坐标系，包含主场景里的室内、桥梁、坡地、道路和校外山体。只读本机已安装的游戏版本及其依赖。生成器不会寻找、打开或修改任何已有玩家存档。

[建筑构件、材质方案与 26.3 采矿楼窗样试验](research/README.md) · [自然色版转换调研、算法与对照结果](转换调研.md)

## 进入校园

在单人游戏选择「中南大学 · 三校区｜建筑细化 26.3」。出生点是潇湘综合教学楼 D 座东侧梯道，坐标为 339、15、1306。默认创造、和平、晴天正午，关闭时间天气推进、生物生成和随机刻。双击空格飞行。默认角色眼睛低于部分桌面，升起一两格可以看清陈设。新增的双扇木门初始敞开，可右键分别开关。

| 地点 | 聊天栏命令 |
|---|---|
| 潇湘 D 座 | `/function csu:xiaoxiang` |
| 麓南三教 | `/function csu:lunan` |
| 岳麓山牌楼 | `/function csu:yuelushan` |
| 采矿楼前坪、门厅 | `/function csu:caikuang`、`/function csu:caikuang_hall` |
| 采矿楼二号主梯、218 室 | `/function csu:caikuang_stair`、`/function csu:caikuang_218` |
| 麓南二教 101 教室 | `/function csu:class101` |
| 岳麓山化学楼 | `/function csu:huaxue` |
| 五舍、八舍活动室 | `/function csu:wushe`、`/function csu:bashe` |
| 体育馆、游泳馆 | `/function csu:gym`、`/function csu:pool` |
| 校史馆、地质博物馆 | `/function csu:museum`、`/function csu:geology` |

随存档附 csu 数据包，在本世界内设置虚空生物群系的颜色并提供 23 个手动传送函数，`校园导览.md` 同时列出原版坐标命令。主世界的生成器只产生空气，关闭地物、湖泊及结构。校园边缘外即虚空。下界和末地保留原版地形生成器。

## 这版做了哪些改动

v40 主场景仍按每米 2 格转换。对有结构标记的窗、门和桌椅，直接使用 [GDPC 8.1.0](https://pypi.org/project/gdpc/8.1.0/) 的方块、朝向变换和[几何放置接口](https://gdpc.readthedocs.io/en/stable/api/gdpc.geometry.html)。[fittings.py](fittings.py) 在本地记录旋转后的放置范围，交给三校区生成器统一处理墙体、周围地形和方块连接。全程离线，不需要安装 GDMC 服务端、建造模组或资源包。

| 在模型里识别到的构件 | 建筑细化版的处理 |
|---|---|
| 岳麓山、麓南的 47,845 组普通窗、875 组教室窗和 238 组采矿楼窗 | 分层确定窗洞。斜墙转折处补相邻玻璃板，窗台用倒置楼梯，部分窗楣加半砖。740 处阳台、阳光房等保留原模型 |
| 岳麓山 161 处、麓南 82 处入口 | 按地面和墙向放门槛、门框、过梁和左右铰链木门，优先预留门前后通道 |
| 连排桌椅与独立座椅 | 2,316 组桌椅至少放入一个部件，用半砖、铁栏杆和木楼梯表现桌板、支脚和靠背。有支撑且有空间的独立座椅落位 611 把，跳过 33 把 |
| 三校区其他几何 | 保留网格外壳、已建室内和原坡地。按用途选材，对两端有支撑的平直玻璃带减薄，根据相邻高差调整台阶和坡屋面。潇湘的独立构件模板只匹配到座椅，门窗仍依赖原网格和玻璃带规则 |

采矿楼局部窗框小于半米，使用 656 条近景 `block_display` 装饰，底下仍有实体玻璃板。细框无碰撞，拆窗时不会跟着消失。其他建筑未添加此类实体。原模型中只有外壳的楼仍保留外壳，部分室内位置为推定。交通设施、家具用途等尚未做成游戏机制。

## 从已发布模型复现

在仓库根目录执行，需要 Python 3.11、NumPy、SciPy、Pillow、JDK 25 和本机已经安装的 26.3 版本目录。下例用 uv 把 GDPC 单独装到 `build/mc-gdpc`，这一步只需做一次。路径指向含同名 jar、json 的实例，依赖在同一游戏根目录的 libraries 下。命令中的实例名和 JDK 路径按本机环境填写。使用新的工作和输出目录，生成器遇到同名目录直接退出。

```powershell
$py = '.venv/Scripts/python.exe'
uv pip install --python $py --target build/mc-gdpc 'gdpc==8.1.0' 'numpy<2.3'
& $py -B -X utf8 tools/extract_preview.py build/published/CSU.glb
& $py -B -X utf8 minecraft/convert.py --instance '游戏根目录/versions/26.3-Fabric 0.20.0' --jdk "$env:APPDATA/.minecraft/runtime/java-runtime-epsilon" --glb build/published/CSU.glb --work build/mc-01 --out output/minecraft/mc-01
```

输出目录中有可解压的 `CSU-26.3-Architecture.zip`、导览、简化预览、方块统计和测试记录。单人游戏使用解压后的 `CSU-26.3-Architecture` 文件夹，`level.dat` 应在该目录第一层。复现时不要覆盖已游玩的世界。游戏本体、依赖、临时区块及玩家存档均不提交。

保留了自然色版的 `spots.tsv`、`previews/` 时，可用下面的命令生成离线 `对比.html`。两个输入目录都应含这两项。机位改变的地点自动跳过。这次保留 15 处，218 室的落脚点变化，单独查看新版预览。

```powershell
& $py -B -X utf8 minecraft/compare.py build/nat2/result build/mc-01/result output/minecraft/mc-01 --architecture
```

## 转换方法

1. [scene.py](scene.py) 用 [campus/model.py](../campus/model.py) 校验 GLB 摘要、实例变换和楼层。只展开主场景。T301、T302 和四组参考模型没有可靠校园定位，不放入主世界。[palette.py](palette.py) 读取本机方块纹理与模型基色纹理，保留功能材料，其余按用途和 Oklab 感知色差匹配。植被使用持久树叶。
2. [Campus.java](Campus.java) 在三角形投影面积最大的轴面上采样，竖向墙面和水平楼板分别处理。[Details.java](Details.java) 对窗格多点采样，部分桌面用半砖。保留空心建筑与楼板洞口，路灯按灯轴和发光中心重新落格。X 向东，Z 向南，模型零高对应 Y=16。校内三轴每米 2 格。校外山体高于相对 100 米的部分竖向每米 0.6 格。山顶保留在 Y=313。
3. 地表下垫七层随坡基础，水体做底和护岸，校园外不铺平面。下沉车道、覆盖段、桥面和地下室分开处理，避免从屋顶或桥面向下填实。坡道会形成一级一级的方块，部分路段需要跳跃。
4. [Architecture.java](Architecture.java) 把 357 种模板装入世界，再跨区块重算玻璃板、铁栏杆和楼梯的相邻状态。只给需要保存非默认状态的区段增加一张状态表。门扇、支撑或玻璃中部连通性检查失败时停止打包。`fittings.json` 记录模板统计，`assembly.tsv` 按校区、来源建筑、位置、构件和模板记录放置格数。普通多层窗的 `level` 是窗组内从下起算的序号，可能与楼层不同。
5. [Region.java](Region.java) 输出 26.3 的 Anvil 区域、调色板和四类高度图。[Trim.java](Trim.java) 单独写入和回读采矿楼装饰实体。灯光由游戏加载时计算。[world.py](world.py) 写入 DataVersion 5023、分离的世界生成设置及规则。传送点从模型视角附近的可站立位置选择。
6. [Survey.java](Survey.java) 检查双格净空、一步一格高差，以及 44 条高程剖面。[Check.java](Check.java) 使用本机游戏代码加载原版和存档数据包的注册表、解码世界设置、识别数据包、编译函数、逐区块读回方块、校验高度图及各状态计数，检查传送点及出生点。[Preview.java](Preview.java) 用方块形状和钢窗装饰生成近似视图，简化透明度、纹理和光照。

## 本次整图复核

| 记录 | 结果 |
|---|---|
| `blocks.tsv`、`states.tsv` | 118,082 个区块，264,487,531 个非空气方块。104 种方块、230 种状态的计数与游戏回读一致。其中有 961,536 块玻璃板，212,927 块楼梯方块含窗台、座椅和屋面 |
| `details.tsv` | 48,958 组窗的中部截面四向连通。243 处入口的两扇门均已按原版碰撞形状检查可通过性，沿两条中心线检查门前、门内、门后的 0.6 × 1.8 格玩家空间 |
| `walks.tsv`、`routes.tsv`、`miss.tsv` | 29 段路径搜索通过，允许跳高一格。22,540 个剖面样本中，22,527 个附近有同高程范围的落脚点。天桥与林荫道附近 13 个样本仍需绕行 |

这些检查不能保证每栋楼的每个房间都可达。尚未在图形客户端实测首次光照、邻块更新及帧率。建筑分件、78 个已建楼层及史料局限见[三校区建模说明](../campus/README.md)和[室内分层说明](../campus/interiors/README.md)。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。地形参考 Terrain Tiles / Mapzen、USGS SRTM 和 GMTED2010、NOAA ETOPO1。
