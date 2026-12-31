# 三校区三维模型

以米为单位同时编辑中南大学潇湘、麓南和岳麓山三个相邻校区。优先检查位置、坡面与空间关系，再检查结构、开口和室内。几何数据跨期，面向历史与校园场景复原。请勿据此测绘、导航或施工。

[工作记录与经验](工作记录.md) · [规划建设与 CAD 查证](工程图件.md) · [来源表](data/sources.csv) · [照片目录](data/photos.csv) · [影像实验](research/README.md) · [材质来源](data/materials/provenance.csv)

## 根据整理数据构建

在仓库根目录运行。Windows 参考环境为 Python 3.11、Blender Python 4.5.3。无需本地照片、AI 权重、游戏、外部服务或 Blender 桌面程序。使用独立目录检验，避免覆盖已发布版本。命令中 .venv 已存在时可跳过第一行。

```powershell
py -3.11 -m venv .venv
$py = '.venv/Scripts/python.exe'
& $py -m pip install -r campus/requirements.txt
& $py -B -X utf8 campus/assemble.py --out build/review
& $py -B -X utf8 campus/sources.py --out build/review
& $py -B -X utf8 campus/terrain.py --out build/review
& $py -B -X utf8 campus/verify.py --out build/review
& $py -B -X utf8 campus/preview.py --out build/review
```

教学区改动后，用 `& $py -B -X utf8 campus/check_walk.py build/review/CSU.glb --all-routes` 验收。需本机 Node.js，项目在 Node.js 26 上测试，直接使用仓库中的 Three.js。检查会把导出网格交给网页的步行代码，从北门逐条回放到 227 个教室后排和致知桥。省略 `--all-routes` 时仍检查全部路线分段、门洞、侧墙、楼梯和桥栏，并完整回放两条代表路线。

- CSU.html 可双击离线查看。网页快照可直接[提取 GLB](../docs/预览说明.md#模型文件)。在线发布时要先渲染一张封面，例如用下方的 --reuse 命令指定 --views WalkFan。
- CSU.blend 包含以米为单位的场景和相机，校外山体单独成组，默认隐藏。CSU.glb 内嵌贴图和可追溯属性，采用 glTF 的向上 Y 轴，三轴依次是东、高度、负北。两份文件都保留联动实例，编辑同一网格会影响所有引用。要单改一个窗格或树形，请先将网格独立化。
- parameters.csv 以建筑分件为行。面积是参考范围，不等于总建筑面积。metrics.json 同时统计建筑来源要素与分件，实例展开后三角形计数不等于独特细节数。Sources.html 可离线查询来源和参考图注。
- [潇湘综合教学楼](interiors/README.md#潇湘综合教学楼)按 A、B、C、D 四座分层。主场景中 22 栋有室内，共 96 个分层视图。打开[教学楼导览](../docs/预览说明.md#潇湘综合教学楼导览)可检查教室、穿堂、桥接高程与阶梯座席。单张渲染可用 WalkGateA、WalkTeachRoom、WalkTeachBC、WalkTeachEast、WalkTeachStage 或 WalkTeachExit。
- [地球科学楼](interiors/README.md#地信楼与地质博物馆)可按“地科楼 338”“地信楼 216”“地科楼 127”查找。南北首层有 60 厘米高差，地下一层可查看车库弯道。两条新增地形剖面为 EarthSlope、EarthCourt。
- [地质博物馆两层七厅](interiors/README.md#地质馆七厅)可搜“地球奥秘厅”“珍宝观赏厅”或“标本 32”。近景给出模型宽、深、高和采购包。形态、展位与多数厅位为推定。
- [素教 B 栋](interiors/README.md#潇湘素教-b-栋)可搜“校史馆”或“校友之家”。三层看序厅与沙盘，四层看阶梯讨论区和折面屋盖。东侧台阶及南侧坡道见剖面 CentreSteps 与 CentreRamp。
- [桃花 C 栋](interiors/README.md#岳麓山桃花-c-栋)在预览里搜索“桃 C 六人间”或“桃花 C 栋”。桃花路坡向、入口台阶在地形剖面里分别查看 PeachGrade 和 PeachSteps。
- interiors.json 由 verify.py 生成。主楼、楼层、家具以及室内观察方法见[分层室内](interiors/README.md)。可生成 Auditorium、Dining1、DiningB 等剖看视角，WalkAudience、WalkPodium、WalkMeals 等为室内人眼视角。
- terrain.json 的路段坡度基于平滑地表和下沉道路的独立纵坡。routes.json 是读取实际 GLB 三角网格后取样的剖面，列顺序是里程、东、北、相对高程。verification.json 保存网格、剖面与来源校验结果。可给 terrain.py 添加 `--check local/tri/copdem.tif`，使用另一套高程核对趋势。平滑与插值不会提高源数据的实测精度。
- [视角表](frames.py) 中的 STREETS 键名以 Walk 为前缀调用。体块或材质改动后必须从头构建。不改场景只出图时可用下列命令。CPU 环境省略设备选项，NVIDIA 显卡可用 OPTIX，结束后核对 RENDER_PID 已退出。

```powershell
& $py -B -X utf8 campus/assemble.py --out build/review --reuse --views WalkBridge WalkPorch WalkSteps --width 1440 --samples 16 --device OPTIX
& $py -B -X utf8 campus/assemble.py --out build/review --reuse --clay --views WalkTruss WalkPorch --device OPTIX
nvidia-smi
```

## 目录与修改入口

| 修改内容 | 入口 |
|---|---|
| 统一坐标与地形 | extract.py、layout.py、survey.py、ridge.py、northwest.py、xiao_grade.py、lunan.py |
| 潇湘素教 B 栋、校史馆与校友之家 | museum.py、interiors/alumni_plan.py、museum_levels.py、assembly_hall.py、history_gallery.py、alumni.py、alumni_roof.py |
| 潇湘两馆与前坪 | arenas.py、arena_skin.py、interiors/arena_plan.py、interiors/aquatics.py、interiors/competition.py |
| 田径场、球场、器械与接坡 | athletics.py、courts.py、court_parts.py、lunan_gardens.py |
| 道路、水系、湖岸与山径 | landscape.py、grove.py、waterside.py、trails.py、terraces.py、terrain_cells.py |
| 清水路天桥、过水桥、跨线桥与下穿段 | skybridge.py、spans.py、bridgework.py、crossings.py |
| 潇湘教学区和学院 | schools.py、fan.py、south.py、faculties.py |
| 岳麓山老建筑、麓南楼群 | heritage.py、axis.py、buildings.py、residence.py、envelope.py |
| 室内与地标 | interiors/、approach.py、lecture.py、commons.py、pavilions.py |
| 麓南五、八舍楼层与家具 | interiors/dorm_plan.py、dormitories.py、dorm_fittings.py |
| 在建工程 | works.py |
| 细部构件和植物 | craft.py、fixtures.py、trees.py、understory.py、woodland.py |
| 材质、字形 | surfaces.py、lettering.py、data/materials/ |
| 编辑、重建与校验 | study.py、assemble.py、model.py、routes.py、terrain.py、verify.py |
| 辅助校核 | research/ 下的相机、比例、植物和表面处理脚本 |

潇湘沿用 [早期几何库和地图](../xiaoxiang/)。扩展入口均为可选参数。旧版目录和独立的存档试验继续保留。建模时不要将地形先量化到方块。地图数据库署名 © [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，适用 ODbL 1.0。地形来自 [Terrain Tiles](https://registry.opendata.aws/terrain-tiles/)，Mapzen、USGS SRTM 与 GMTED2010、NOAA ETOPO1。部分材质由 [Poly Haven CC0](https://polyhaven.com/license) 素材处理，具体作者和链接见来源表。

## 本批更新

本批工程图、照片和规划材料的处理结果及未能确定的部分见[本批处理](本批处理.md)。五舍、八舍和岳麓山化学楼的楼层、室内、门前及道路已更新。采矿楼见[分层说明](interiors/README.md#岳麓山采矿楼)。

交叉学科报告厅、公共教学楼局部、潇湘宿舍景观构件及另五处室内实景采用独立参考模型。输出目录的 designs 文件夹包含四组 Blender、GLB、预览和说明，摆放未注册到校园坐标。重算参考模型可运行 campus/designs.py，参数依次为 --out build/designs 和 YLCROSS、LNCAD、XDCAD 或 PHOTO，每次调用生成一组。
