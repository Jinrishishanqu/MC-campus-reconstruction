# 中南大学三校区 · Java 26.3 虚空存档

从当前网页快照里的同一份 CSU.glb 生成一个可直接放入 saves 的新世界。三校区共用坐标系，包含主场景里的室内、桥梁、坡地、道路和校外山体。只读本机已安装的游戏版本及其依赖。生成器不会寻找、打开或修改任何已有玩家存档。

[建筑构件、材质方案与 26.3 采矿楼窗样试验](research/README.md) · [自然色版转换调研、算法与对照结果](转换调研.md)

## 进入校园

在单人游戏选择「中南大学 · 三校区｜自然色 26.3」。出生点是潇湘综合教学楼 D 座东侧梯道，坐标为 339、15、1306。默认创造、和平、晴天正午，关闭时间天气推进、生物生成和随机刻。双击空格飞行。默认角色眼睛低于部分桌面，升起一两格可以看清陈设。

| 地点 | 聊天栏命令 |
|---|---|
| 潇湘 D 座 | `/function csu:xiaoxiang` |
| 麓南三教 | `/function csu:lunan` |
| 岳麓山牌楼 | `/function csu:yuelushan` |
| 采矿楼前坪、门厅 | `/function csu:caikuang`、`/function csu:caikuang_hall` |
| 岳麓山化学楼 | `/function csu:huaxue` |
| 五舍、八舍活动室 | `/function csu:wushe`、`/function csu:bashe` |
| 体育馆、游泳馆 | `/function csu:gym`、`/function csu:pool` |
| 校史馆、地质博物馆 | `/function csu:museum`、`/function csu:geology` |

随存档附 csu 数据包，在本世界内设置虚空生物群系的颜色并提供 20 个手动传送函数，`校园导览.md` 同时列出原版坐标命令。主世界的生成器只产生空气，关闭地物、湖泊及结构。校园边缘外即虚空。下界和末地保留原版地形生成器。

## 从已发布模型复现

在仓库根目录执行，需要 Python 3.11、NumPy、SciPy、Pillow、JDK 25 和本机已经安装的 26.3 版本目录。路径指向含同名 jar、json 的实例，依赖在同一游戏根目录的 libraries 下。命令中的实例名和 JDK 路径按本机环境填写。使用新的工作和输出目录，生成器遇到同名目录直接退出。

```powershell
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 tools/extract_preview.py build/published/CSU.glb
& $py -B -X utf8 minecraft/convert.py --instance '游戏根目录/versions/26.3-Fabric 0.20.0' --jdk "$env:APPDATA/.minecraft/runtime/java-runtime-epsilon" --glb build/published/CSU.glb --work build/mc-01 --out output/minecraft/mc-01
```

输出目录中有可解压的 `CSU-26.3-Natural.zip`、导览、简化色块预览、方块统计和测试记录。单人游戏使用解压后的 `CSU-26.3-Natural` 文件夹，`level.dat` 应在该目录第一层。复现时不要覆盖已游玩的世界。游戏本体、依赖、临时区块及玩家存档均不提交。

## 转换方法

1. [scene.py](scene.py) 用 [campus/model.py](../campus/model.py) 校验 GLB 摘要、实例变换和楼层。只展开主场景。T301、T302 和四组参考模型没有可靠校园定位，不放入主世界。[palette.py](palette.py) 读取本机方块纹理与模型基色纹理，保留功能材料，其余按用途和 Oklab 感知色差匹配。植被使用持久树叶。
2. [Campus.java](Campus.java) 在三角形投影面积最大的轴面上采样，竖向墙面和水平楼板分别处理。[Details.java](Details.java) 对窗格多点采样，部分桌面用半砖。保留空心建筑与楼板洞口，路灯按灯轴和发光中心重新落格。X 向东，Z 向南，模型零高对应 Y=16。校内三轴每米 2 格。校外山体高于相对 100 米的部分竖向每米 0.6 格。山顶保留在 Y=313。
3. 地表下垫七层随坡基础，水体做底和护岸，校园外不铺平面。下沉车道、覆盖段、桥面和地下室分开处理，避免从屋顶或桥面向下填实。坡道会形成一级一级的方块，部分路段需要跳跃。
4. [Region.java](Region.java) 输出 26.3 的 Anvil 区域、调色板和四类高度图。灯光由游戏加载时计算。[world.py](world.py) 写入 DataVersion 5023、分离的世界生成设置及规则。参数来自已安装版本。传送点从模型视角附近的可站立位置选择。
5. [Survey.java](Survey.java) 检查双格净空、一步一格高差，以及 44 条高程剖面。剖面中有穿过树池或桥下的采样线，适合比较高程，不能直接作为导航路线。[Preview.java](Preview.java) 直接对方块网格投射视线，简化透明度、方块形状和光照。
6. [Check.java](Check.java) 使用本机游戏代码加载原版和本存档数据包的注册表、解码世界设置、识别数据包、编译函数、逐区块读回方块、校验高度图与方块总数，检查传送点及出生点。未启动图形客户端，模组渲染、真实碰撞和首次光照仍需在游戏中核对。

当前建筑分件、78 个已建楼层及其历史资料的局限见[三校区建模说明](../campus/README.md)和[室内分层说明](../campus/interiors/README.md)。部分建筑仍是外壳。方块化会合并狭窄门洞、细窗框及家具，物件用途、门扇开合和交通设施没有转为游戏机制。

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0。地形参考 Terrain Tiles / Mapzen、USGS SRTM 和 GMTED2010、NOAA ETOPO1。
