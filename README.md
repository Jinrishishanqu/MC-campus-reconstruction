# 中南大学校园复原 · Minecraft Java 版

[复原 TODO](TODO.md) · [综合教学楼导览](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/GateA) · [采矿楼北门与雕像](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/MineFront) · [前坪进楼路线](https://jinrishishanqu.github.io/MC-campus-reconstruction/#r/MineGate)

**[实拍照片增量建模](photo_agent/README.md)**　[大场景重建调研](photo_agent/调研.md)　按建筑、室内、道路和地形积累证据，保留三校区基线。

在已配置的 Windows 工作区，把新照片放进 `local/photo-agent/inbox/`，双击 [处理新照片.cmd](photo_agent/处理新照片.cmd)。在 `local/photo-agent/index.html` 查看建筑档案、补拍要求和版本对照。照片默认只在本机处理。

**[Java 26.3 三校区虚空存档 · 潇湘教学楼版](minecraft/README.md)**　潇湘、麓南、岳麓山同图，校内每米 2 格。出生在潇湘综合教学楼 A 座北面，可上三层过 A–B、B–C 连廊，经 C 座二层到 D 座阶梯教室。地图附 39 个传送点。导出目录的离线对照页能查 227 间模型教室的走法、方块切片和传送命令。教室开间和陈设含推定。用 `/function csu:caikuang` 前往采矿楼北侧雕像。

[建筑转换调研与采矿楼四组窗样](minecraft/research/README.md) · [自然色版选色与机位对照](minecraft/转换调研.md)

**[从北门走到 D 座阶梯教室](https://jinrishishanqu.github.io/MC-campus-reconstruction/#g/TeachD1-10)**　[单间剖面](https://jinrishishanqu.github.io/MC-campus-reconstruction/#c/TeachD1-10) · [后排看讲台](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/TeachD1-10) · [沿中轴走到致知桥](https://jinrishishanqu.github.io/MC-campus-reconstruction/#g/Zhizhi)。在「选择教室」里点任一模型开间，切换剖面、后排视角、连续步行或复制本版的 MC 传送命令。途中可暂停、换段、加速和接手操作。

**[进入校园步行漫游](https://jinrishishanqu.github.io/MC-campus-reconstruction/#p/PortalD)**　WASD 或摇杆移动，拖动转向，V 切换视角。可在三校区切换起点。从潇湘综合教学楼到致知桥有 22 个导览站点，可从任一站步行，或直接进入 [A 座教室](https://jinrishishanqu.github.io/MC-campus-reconstruction/#p/TeachRoom)、[B–C 玻璃连廊](https://jinrishishanqu.github.io/MC-campus-reconstruction/#p/TeachBC)、[D 座阶梯教室](https://jinrishishanqu.github.io/MC-campus-reconstruction/#p/TeachEast)。

**[打开三校区三维预览](https://jinrishishanqu.github.io/MC-campus-reconstruction/)**　[潇湘](https://jinrishishanqu.github.io/MC-campus-reconstruction/#a/Campus) · [麓南](https://jinrishishanqu.github.io/MC-campus-reconstruction/#a/Lunan) · [岳麓山](https://jinrishishanqu.github.io/MC-campus-reconstruction/#a/Yuelu) · [网页使用与更新](docs/预览说明.md)

本阶段集中复原三校区的建筑、室内、道路及坡地。可从[麓南三教四层](https://jinrishishanqu.github.io/MC-campus-reconstruction/#f/382796820/4)、[中南讲堂](https://jinrishishanqu.github.io/MC-campus-reconstruction/#a/Lecture)或[求知路剖面](https://jinrishishanqu.github.io/MC-campus-reconstruction/#r/Qiuzhi)进入。各楼精度不同，房间位置和地形含推定。

[体育馆与游泳馆](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/Front) · [馆内看台](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/UpperRow) · [麓南五舍寝室](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/FiveRoom) · [岳麓山图书馆中庭](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/BookWell)

[潇湘校史馆](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/Mosaic) · [三层序厅](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/Relief) · [四层校友之家](https://jinrishishanqu.github.io/MC-campus-reconstruction/#a/Alumni) · [岳麓山桃花 C 栋](https://jinrishishanqu.github.io/MC-campus-reconstruction/#a/Peach3) · [六人间](https://jinrishishanqu.github.io/MC-campus-reconstruction/#s/PeachSix)

[三校区建模与复现](campus/README.md) · [室内分层说明](campus/interiors/README.md) · [规划和 CAD 核查](campus/工程图件.md) · [建模记录](campus/工作记录.md) · [模型提取与离线查看](docs/预览说明.md#模型文件)

以下保留早期单校区工程与试用存档的说明。

在游戏外整理校园影像、设计建筑、生成方块，直接导出能在原版 Minecraft 中游览的世界。第一阶段先让六个校区从空中可辨认、主路能走通，后续逐栋补齐外立面、室内路线和陈设。玩家无需在游戏里手建或使用 WorldEdit。

**早期成果**　潇湘校区（原新校区）已有可编辑的三维外观底模 v0.1。校界、路网、水体与楼群可从空中核对。部分楼高和屋顶按公开资料估算。

[阶段报告](docs/潇湘校区复原阶段报告.md) · [19 页公开版 PDF](output/pdf/潇湘校区复原阶段报告-公开版.pdf) · [模型与重建说明](xiaoxiang/README.md) · [资料与判断](xiaoxiang/资料与判断.md)

![潇湘校区三维底模鸟瞰](output/xiaoxiang/Campus.png)

地图数据 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) · ODbL 1.0

**查看校园**　克隆或下载并解压仓库后，双击 [Xiaoxiang.html](output/xiaoxiang/Xiaoxiang.html) 离线浏览。用 Blender 编辑 [Xiaoxiang.blend](output/xiaoxiang/Xiaoxiang.blend)，或将 [GLB 模型](output/xiaoxiang/Xiaoxiang.glb) 导入其他软件。查看模型无需安装 Python 或下载参考照片。

## 原版存档生成试验

下图和两份 Java 版存档均为虚构测试场景，用于验证在游戏外生成建筑与替换内饰。原版客户端加载与步行验收仍待完成。

[开发交接与方案取舍](docs/开发交接.md) · [完整实施方案](中南大学原版复原实施方案.md) · [手机拍摄卡](采集/手机拍摄卡.png) · [试用存档](demo/campus-demo.zip)

![虚构样区的俯视图与教学楼首层平面。两次生成共用建筑骨架，第二次补入教室和阅览室。](demo/preview.png)

## 在新电脑上验证虚构样区

安装 Git 和 Python 3.10 或以上版本。当前原型只用 Python 标准库，不需要显卡驱动开发包、建模软件或第三方 Python 包。在 PowerShell 里运行以下命令。

```powershell
git clone https://github.com/Jinrishishanqu/MC-campus-reconstruction.git
Set-Location MC-campus-reconstruction
python --version
python -B -X utf8 demo/verify.py
```

若已克隆，从仓库根目录执行最后两行即可。检查器会重新生成场景，比较解压后的世界数据，并检查以下行为。

| 测试 | 默认样区的预期结果 |
|---|---|
| 补齐内饰 | 新增 4,325 格，室外变化 0 格 |
| 从出生点步行 | 骨架版 40 个预留位置和内饰版 40 个房间内点均可达 |
| 主动堵门 | 两栋楼的大厅都变得不可达，检查器能识别 |
| 撤销单间替换 | 仅该房间内 78 格变化 |

若要生成自己的副本，可执行以下命令。输出目录会自动创建，已有文件不会被覆盖。再次运行时请换一个文件名。

```powershell
python -B -X utf8 demo/generate.py --out build/trial-01.zip
python -B -X utf8 demo/verify.py --zip build/trial-01.zip
```

解压后把 `Campus_A` 和 `Campus_B` 两个独立目录放入 Java 1.21.4 对应的 `saves` 目录。A 版保留楼体、楼梯和道路，B 版补齐房间。两份都是新世界。详见[样区说明与试走路线](demo/README.md)。

## 怎样参与

- **拍摄**　只交原始照片和视频即可。按[手机拍摄卡](采集/手机拍摄卡.png)拍一栋楼或一段路线，也有[单页 PDF](output/pdf/手机拍摄卡.pdf)。不要求测距、定位、画图或填表。
- **整理**　参考[公开资料线索](采集/公开线索.csv)和[采集表使用说明](采集/填写说明.md)。把实地确认、照片推定和模板补齐的部分分开记录。
- **开发**　先复验样区，再读[开发交接](docs/开发交接.md)。下一步建议从一处路口走到一间教室，验证一段真实立面和一条室内外路线。
- **验收**　用玩家视角核对转向、楼梯、窗列与房间用途。当前程序检查采用简化通行模型，游戏内的碰撞、光照和重进仍需实测。

## 仓库内容

| 文件 | 用途 |
|---|---|
| [潇湘校区建模](xiaoxiang/) · [模型输出](output/xiaoxiang/) | 生成代码、地图、公开资料索引、可编辑模型、七张渲染图和建筑参数 |
| [实施方案](中南大学原版复原实施方案.md) | 六区计划、资料来源、空间建模、部件库、分工及验收 |
| [开发交接](docs/开发交接.md) | 技术取舍、设备条件、试点安排、数据边界 |
| [采集目录](采集/) | 可转发拍摄卡、6 张空表和公开资料索引 |
| [样区参数](demo/scene.json) · [生成器](demo/generate.py) | 虚构场地、楼层、房型及单间例外 |
| [世界写入器](demo/anvil.py) · [校验器](demo/verify.py) | 写出 Java 版 NBT 和 Anvil 区域文件，回读并检查通行 |

**资料管理**　这是公开仓库。个人拍摄原片、视频抽帧、拍摄位置、填好的登记表和未获准公开的资料统一放在本机 `local/` 或仓库外。`build/` 存放本机输出。两个目录都由 Git 忽略，换机时另行备份。提交前检查 `git status --short` 和暂存差异。
