# 按楼层组织室内

主楼继续使用原始要素编号。房间、楼板、楼梯、吊顶和可复用家具保留独立网格。每个楼层构件含有 `role=inside`、`parent_osm`、`storey`、`part` 和 `ceiling`。地下层从 −1 开始，地面层为 1。构建后运行 [verify.py](../verify.py)，同目录生成 `interiors.json`，包含来源编号、建模依据、楼层、家具数及节点序号。节点序号只对应摘要相同的 GLB。

## 潇湘综合教学楼

[teaching_plan.py](teaching_plan.py) 保管三座直条楼的板面标高、走廊、门位和楼梯净洞。长度单位为米，平面轴向与校园东、北一致，高度相对教学区场地。模型和转换器共用这些参数。[teaching_rooms.py](teaching_rooms.py) 细分教室、讲台、吊顶和采光井。[teaching_views.py](teaching_views.py) 提供剖看和行人机位。

调楼层时应一起检查外窗、走廊、庭院短桥和跨楼桥口。A、B、C 三层同高。B 座院内桥另设在二、四、六层。[teaching_audit.py](teaching_audit.py) 在导出的 GLB 中重新取面，检查双门通道、过道、半层平台、梯段和跨廊。讲台、双人桌均为共享原型。看 [工作记录](../工作记录.md) 中的 T45–47 与 P7-05 依据。房间分隔、标牌与席位为示意。

D 座由 [fan.py](../fan.py) 保管航拍轮廓、放射梁、凹口和覆土坡。[fan_plan.py](fan_plan.py) 按扇区半径和夹角排教室。走道宽度用每排弧长求解，再沿切线排双人座。中轴教室和直段使用同一套排距与级高。[fan_rooms.py](fan_rooms.py) 处理两翼的落地、起坡、折返梯和二层廊桥。两个主入口接 1.248 米平台，进入楼内后沿短梯下降到 0.15 米，二层接 C 座 4.21 米板面。这些高度均为相对教学区的模型值。

[teaching_index.py](teaching_index.py) 记录 208 间普通教室和 19 间阶梯教室的讲台方向、开间四角、桌椅排数和过道上的三个采样点。开间按楼座、楼层和两位序号定位，例如 `TeachD1-10`。6,430 组双人桌椅共 12,860 个模型席位。编号与席位只供复原模型定位。

[teaching_walk.py](teaching_walk.py) 将每间教室接到 A 座北门。A 座各层第 14、15 开间邻内廊，四层第 04、05 开间邻北侧窗廊。调整进深时，以 [teaching_plan.py](teaching_plan.py) 中的 `gallery_from` 决定隔墙、窗和灯的位置。相邻两间教室若有独立侧墙，端部隔墙也要相应收短。每次改动先检查两侧通行和窗台阻挡，再执行 [实走检查](../check_walk.py)。网页自动走到普通教室时从后门入内，到阶梯教室时从侧门经过讲台上阶。游戏中路线按落盘的方块重新求解，经前排、中段到后排。

## 查阅与编辑

1. 在 Blender 中展开室内和家具两个集合。选中主楼后，按其 osm 属性寻找对应的 parent_osm。按 storey 选择楼层。单独检查平面时隐藏 ceiling 标记和建筑外壳，保留这一层的楼板与扶手。
2. 立面和室内以同一套局部坐标和室外基准生成。构件内坐标从地坪向上计算，网格和家具沿不同路径施加一次基座偏移。用 [core.py](core.py) 的 room、item 和 shift 组合。开口从墙片剖面切出，勿用黑色贴片封住通道。
3. 在 [cameras.py](cameras.py) 添加局部相机。剖面只在渲染时临时隐藏其他物件。地面走入视角只有在渲染时添加辅助照明，灯具几何和发光面保留在模型里。多次输出不会在场景中留下临时灯具。
4. 在 [audit.py](audit.py) 增补几何断言。除了计算席位，还要检查家具实例是否踩到本层楼板、楼梯上方是否误铺楼板。当前测试用中心点检查落地和头顶空间，不能证明整座建筑无相交。

检查玻璃连廊时，对照 `WalkTeachAB`、`WalkTeachBC` 和 `WalkTeachCD` 三个视角。用 `WalkTeachCourt` 与 `WalkTeachWalk` 看 B 座庭院两侧，用 `WalkTeachSouth` 从南楼看 C 座北廊。[render.py](render.py) 按 [teaching_plan.py](teaching_plan.py) 的跨廊位置、庭院范围和灯列，从现有灯具朝下的表面读取中心和尺寸，临时放置矩形面光源。跨楼时只取本层，院内取两侧各层，露天短桥保持自然采光。光源强度按预览效果拟合。更改灯列坐标时同步检查 [teaching_rooms.py](teaching_rooms.py) 中的吊顶布置。渲染结束后移除临时光源，游戏灯具另由方块转换流程生成。

```powershell
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 campus/interiors/dining_plan.py
& $py -B -X utf8 campus/study.py build/review/CSU.blend --out build/interior --ids 382863602 289010341 --views Auditorium WalkAudience WalkPodium WalkStage DiningB Dining2 WalkMeals --samples 12
```

## 资料与推断

| 场景 | 文献和照片约束 | 模型中尚需核实 |
| --- | --- | --- |
| 麓南礼堂 | [校团委场地说明](https://54sh.csu.edu.cn/info/1082/1086.htm)给出千人以上容量和舞台配置。[土木学院](https://civil.csu.edu.cn/info/1002/12770.htm)从前方拍到红椅、前排桌、后墙窗和侧墙吸声板。[国际教育学院](https://intl.csu.edu.cn/info/1052/2910.htm)等有反向的舞台与灯架照片 | 暂未获得校团委平面图。设 30 排，各排 8、18、8 席，实建 1,020 个模型座位。坡度、过厅、翼台、入口及门窗尺寸均为估值。节目布景留空，屏幕为示意牌 |
| 麓南二食堂 | [竣工验收](https://hqbzb.csu.edu.cn/info/1014/2757.htm)写明地上四层、地下一层和 78 × 60.4 米扇形框架。[启用报道](https://hqbzb.csu.edu.cn/info/1014/2781.htm)明确各层功能、一层 8 档口、二层同时容纳 1,500 人。照片 LN1-07、DINE-02 和 NIGHT-09 可核对交叉外梯与钢网架 | 以地上四层室内轮廓加局部地下室近似配平 12,815 平方米，未另计室外廊梯和雨篷。这一口径供体量拟合。地下边界、外廊、厨房和电梯位置、分组桌椅及装修均为推测。按启用时功能摆设，含[后续四楼调整](https://hqbzb.csu.edu.cn/info/1014/2833.htm)的线索 |
| 潇湘体育馆、游泳馆和中南讲堂 | 原有场地、看台、泳道和舞台示意归入统一楼层索引 | 三处只标主要空间。讲堂与主图书馆沿用同一个地图编号，编辑时需要区分分件 |
| 麓南一教（文法楼） | LN2-04 四层北侧立面与坡屋顶。[123 报告厅](https://law.csu.edu.cn/info/1055/1461.htm)两侧门及蓝色背板、[221](https://law.csu.edu.cn/info/1055/7238.htm)双屏、[329](https://clj.csu.edu.cn/info/1033/1116.htm)红椅及深蓝前墙。210、230、301 会议室与[234 教室](https://54sh.csu.edu.cn/info/1092/4854.htm)也有带房号照片 | 折形连廊和两段楼体据地图。三处报告厅在后栋的配置、主楼房间顺序和楼梯位置均待平面图。前坪按照片推定树列、车位与铺地 |
| 麓南二教 | [法学院](https://law.csu.edu.cn/info/1055/9343.htm)明确在二教 101 举办过培训。继续教育管理办公室资料也支持教学用途 | 保留地图不对称边缘。四层、朝向、色彩、开间和座椅均为拟合，照片未能确认 101 原貌 |
| 麓南三教 | [学院入口与旧教室](https://law.csu.edu.cn/info/1055/1454.htm)、[407 木饰面与报告席](https://ps.csu.edu.cn/info/1118/3719.htm)、[408 双屏与折线灯槽](https://ps.csu.edu.cn/info/1165/10147.htm)、[520 旧貌](https://ps.csu.edu.cn/info/1118/2808.htm)、[六楼报告厅](https://xgw.csu.edu.cn/info/1154/6411.htm)及[虚拟仿真实验课](https://ps.csu.edu.cn/info/1211/9467.htm) | 未配电梯见采购说明。照片有年代差异，门牌所在翼、相对位置、房间大小及楼梯数未测。三楼 VR 房间据采购单和学院照片推定。其余空间以普通教室和研讨空间占位 |

## 三教家具如何复核

[2025 年安装说明](https://czzx.csu.edu.cn/csustatic/zbggghwfwl/20250515/5177.html)与[中标附件第 1 页](https://czzx.csu.edu.cn/csustatic/zbgshwfwl/20250611/5281.html)、[2026 年安装说明](https://czzx.csu.edu.cn/csustatic/zbggghwfwl/20260817/7036.html)与[中标分项报价明细表第 1 页](https://czzx.csu.edu.cn/csustatic/zbgshwfwl/20260909/7134.html)成对阅读。下表是采购尺寸，单位为毫米。数量按对应采购单建模，尚无验收和摆放图。

| 空间 | 采购项与数量 | 规格和模型处理 |
| --- | --- | --- |
| 一楼过刊室 | 双面 38 组，单面 12 组 | 双面 1280 × 700 × 2280，5 层净高各 400。单面 900 × 350 × 2000 |
| 三楼阅览室 | 双面 8 组，期刊柜 8 组 | 双面 1000 × 450 × 2000，6 层净高各 300。期刊柜 1200 × 390 × 1850，倾斜展示板属推定 |
| 三楼自习室 | 74 张卡桌 | 1000 × 600 × 1100。配椅类型按同单弓形椅参照 |
| 403 | 93 套固定课桌椅 | 中心距 520，桌面高 750，座高 440，写字板深 300。按 6 排 10 位和 3 排 11 位、三组排列 |
| 407 | 156 位 | 宽 660，前后 550，高 950。暂排 13 行，每行 2 组各 6 位。主席台座椅另计 |

2026 年新增 13 位礼堂椅和 24 位课桌椅没有对应房号，不直接叠加。检查程序对导出网格的局部三轴包络和部分椅间距进行数值比对。楼板、楼梯和室内构件共用 [college_plan.py](college_plan.py) 的局部坐标和层高。使用 `WalkLecture403`、`WalkForum`、`WalkCarrels`、`WalkImmersive`、`WalkReading`、`WalkStacks` 复核室内，使用 `Law`、`Second`、`Stacks`、`ThirdFloor` 和 `Forum` 核对分层。

## 麓南五舍、八舍

平面和外立面取自[校方招标](https://czzx.csu.edu.cn/csustatic/zbgggcl/20250609/5270.html)对应的[长沙交易中心工程标段](https://changsha.hnsggzy.com/#/resources/transactionDetail/construction?bidSectionId=081f3374-fe2a-4f97-902e-802fefd2819a&t=GC)。[后勤部回顾](https://hqbzb.csu.edu.cn/info/1008/6315.htm)记载 2025 年暑期竣工。实际完成情况仍可能与修缮图不同。

| 模型 | 五舍 | 八舍 |
| --- | --- | --- |
| 图纸及入口 | 图上朝上为北，主入口向南 | 图上朝下为北，主入口向北 |
| 建筑轴线 | 19 × 3.8 米加 0.30 米变形缝 | 19 × 3.6 米加 0.30 米变形缝 |
| 分层 | 七层，3.2 米层高 | 六层，3.4 米层高 |
| 地坪相对首层 | 室外 −0.75 米，门厅 −0.30 米，梯下 −0.70 米 | 室外 −0.92 米，门厅 −0.47 米，梯下按维修后 −0.60 米 |
| 屋面与局部高点 | 主屋面 22.40 米，正面装饰高点 26.00 米 | 上层楼板 20.40 米，屋面 21.30 米，局部女儿墙 22.71 米 |
| 样板间 | 走廊两侧成组，折线阳台 | 东端外廊，北侧短翼，直边阳台 |
| 剖面与人视 | Five1、Five2、Five7、FiveRoom、WalkFiveRoom、WalkFiveStairs | Eight1、Eight2、Eight6、EightRoom、WalkEightHall、WalkEightLobby |

朝向以建筑图指北针为准，地图缺角和入口突出部分作复核。位置以地图长边方向及最小化平面不重合面积拟合。楼板、楼梯和门洞均为有厚度的独立几何。上铺和桌柜参考[学工部迎新导览](https://xyh.univs.cn/a/xyh_xyh_zndxxsgzbc/231008/1862287.shtml)、[公共管理学院走访](https://xgw.csu.edu.cn/info/1114/16953.htm)及[计算机学院宿舍照片](https://cse.csu.edu.cn/info/1110/5725.htm)。报道中有多栋宿舍，照片没有逐栋对应。卫浴内部、开门角度、床具与活动室布置含推定。模型内房间数由图面上“四人间”的计数展开，不代表实际住宿人数。

## 岳麓山图书馆

入口面朝云麓园。主馆沿用 791601351，两个独立的地图构件 1032071233、1032071234 保存东、西梯廊的外屏，梯段与楼板按主馆的层号组织。三者共用首层。主馆高程起点为模型相对值 21 米，图内室外地坪低 0.60 米，主入口在二楼。南翼到十层，顶层平台 +40.80 米、上屋面 +44.40 米、边缘最高 +46.30 米。北翼在七层退成屋面。详见[图件说明](../工程图件.md#岳麓山图书馆)。

| 楼层 | 模型内容 | 依据与限制 |
| --- | --- | --- |
| B1、首层 | 南翼箱形基础、两部贯通楼梯、报告厅、前厅、下沉阅读花园、会议与采编分区 | 维修前平面。仅作地下空间体量和分格，内部设备从略。厅内排椅、花池及陈设推定 |
| 二层 | 大台阶、南入口、北侧步桥与双门厅、东侧服务台、新书架、自助机、两处原电子阅览室 | 二层总台方位有馆方依据。书吧在图中两间旧阅览室内示意，未给 218、222 强行贴方位。桌面插座和门材质依改造报道 |
| 三至六层 | 门厅局部上空、通高中庭、两侧内天井、南侧阅览区、北翼书库 | 层间开口、各排书架位置和尺寸取图。存书类型参照现行服务信息，书籍、手轮、书架高度和桌椅为示意 |
| 七至九层 | 采光顶、北翼屋面、南翼办公室、八层外文阅读、九层接待 | 2025 年鉴定报告图 1.3 核对三列五排单独起拱的采光窗。弧度、檐下分格、办公陈设含拟合 |
| 十层 | 南翼局部顶层，两侧露台与附属用房、两组折返梯 | 采用顶层现状平面和屋面图的不同标高。室内按图分间，未模拟设备。该层的存在不代表向读者开放 |

在 [library_plan.py](library_plan.py) 维护层标高、洞口、梯跑、庭院和书架排布。构建入口为 [yuelu_library.py](yuelu_library.py)。[library_flow.py](library_flow.py) 处理连通，[library_skin.py](library_skin.py) 处理立面，[library_north.py](library_north.py) 处理北门与山坡步桥，[library_roof.py](library_roof.py) 处理屋顶平台、采光窗和屋盖，[library_rooms.py](library_rooms.py) 划分阅览及服务空间，[library_furniture.py](library_furniture.py) 建立共享家具。[library_audit.py](library_audit.py) 对导出几何、屋面开口、台阶和地面做抽样检查。

快速核对可用视图 `WalkBookAerial`、`WalkBookSteps`、`WalkBookCourt`、`WalkBookReport`、`WalkBookDesk`、`WalkBookBar`、`WalkBookRows`、`WalkBookWell` 和 `WalkBookForeign`。楼层图从 `YueLibB` 到 `YueLib10`。沿 `BookSteps` 看南广场到二层，沿 `BookNorth` 看北坡到二层。另有 `WalkBookNorth`、`WalkBookDoors`、`WalkBookLights`、`WalkBookRoof`。

## 潇湘体育馆与游泳馆

[两馆图件与照片](../工程图件.md#潇湘体育馆与游泳馆)分开核对屋盖、标高、座椅和水面。详图与推断保留在各构件的 refs、basis 和 notes。室内楼层是观察分组。

| 楼层 | 已建模内容 | 来源与局限 |
| --- | --- | --- |
| 主馆一层 | 比赛地板、可收看台、球架、计时器、发布厅和辅助用房 | 首层木地板按约 5513 平方米布置。房间位置、器械和灯具为示意 |
| 主馆二层 | 观众入口、固定看台、环廊、折返梯 | 二层外走道对照总图，室内席位为按总数拟合的分区 |
| 主馆三层 | 上部两色看台、两侧训练场、屋架和吊顶 | 展开时覆盖练习区。未细分局部更高的配套楼层 |
| 副馆一层 | 比赛池、训练池、出发台、泳道、看台、部分更衣空间 | 场地地面实际开洞。池内能看到池底，池下设备区未划分 |
| 副馆二层 | 前廊、双排十四片羽毛球场、屋盖和高窗 | 玻璃门洞和前坪据航拍拟合。未按实测划出全部辅助用房 |

[arena_plan.py](arena_plan.py) 定义两馆局部坐标、池底开挖和台阶。[arenas.py](../arenas.py) 与 [arena_skin.py](../arena_skin.py) 建立两层步道、外墙与屋架外壳。[aquatics.py](aquatics.py)、[competition.py](competition.py)、[bleachers.py](bleachers.py) 和 [arena_games.py](arena_games.py) 负责室内。检查全景 GLB 时，[arena_audit.py](arena_audit.py) 读取椅架脚点、池面与池底、台阶和挑廊，并逐个核对训练器材的收放位置。

在预览按 `WalkMatch`、`WalkVolleyDrill`、`WalkBasketDrill`、`WalkSideShuttle` 切换比赛、四片排球、两片篮球及侧台八片羽毛球训练布置。过场通过显示状态和器材位置切换，未制作收放机械动画。普通 GLB 软件和 Blender 打开时为比赛状态，网页和渲染脚本用同一组布置元数据。用 `WalkFront`、`WalkNameWall`、`WalkFolded` 看外墙和两馆关系。用 `WalkLengths`、`WalkRacing`、`WalkShuttles` 核对水面、出发台和上层净高。

## 岳麓山桃花 C 栋

从 [TCCAD](../工程图件.md#岳麓山桃花学生公寓-c-栋) 的建筑底图量取房间与床位。楼层、门厅、弧形窗、三组楼梯和屋面用 [taohua.py](taohua.py) 和 [局部坐标](taohua_plan.py) 建造。以外轴线中点套合地图长边，长轴向东偏北 7.73 度。卧室、铁架床、下桌衣柜、卫浴和洗衣机在 [taohua_fittings.py](taohua_fittings.py) 中复用网格。首层轴格图上西侧 106 用于值班，东侧 105 用途另列，两间均未计作学生宿舍。

| 分层 | 学生宿舍 | 公共空间 | 查看 |
| --- | --- | --- | --- |
| 一层 | 8 间六人房、12 间四人房 | 主门厅、值班台和两端外楼梯，值班室另有 2 床 | Peach1、WalkPeachGate、WalkPeachLobby |
| 二层 | 8 间六人房、14 间四人房 | 东端弧窗内六台洗衣机、中间夹层工具间 | Peach2、PeachCore、WalkPeachWash |
| 三至六层 | 每层 8 间六人房、14 间四人房 | 弧窗活动室、分侧隔间的公共淋浴间。两端楼梯继续上屋面 | Peach3、Peach6、WalkPeachStair、WalkPeachLounge |
| 局部 | 进门处有柜子与盥洗区，寝室到阳台经过推拉隔断。有三处北向阳台内收，一间北向四人房无阳台 | 走廊转入各房间的门位和方向按图分开 | PeachBays、WalkPeachSix、WalkPeachFour、WalkPeachVanity、WalkPeachHall |

查南侧三组外梯与弧窗用 `PeachFront`，查北面用 `WalkTaohua`。地形剖面 `PeachSteps` 取样入口六级台阶，`PeachGrade` 沿桃花路向东。为避免车道压到下部直梯，保留道路接点，门前中心线向南让约 2.18 米。入口附近以 0.5 米网格复核，不把等高插值当作实测。图纸不给出的遮阳构件、装饰分色、栏杆细样、灯具、活动室布置和门牌样式按功能推定。四至五层的相对标高和房号依三至五层共用平面顺推。

[导出核验](taohua_audit.py) 分别统计学生床位和两张值班床。直接从 GLB 读取各床架的顶高与支承、楼梯与入口踏步、玻璃隔断滑轨和走廊净空。每层抽查三条平行线穿过寝室通道，楼梯查踏面中心。这不能替代全面的碰撞、无障碍或安全检查。

## 潇湘素教 B 栋

校史馆和校友之家共用一栋楼。搜索“素教 B 栋”“校史馆”或“校友之家”可进入各层。原始轴网、楼层关系和屋盖裁切见 [alumni_plan.py](alumni_plan.py)，依据和不确定项见[图件测读](../工程图件.md#b-栋分层测读)。下面的相机名称用于命令行出图。

| 部位 | 观察点 | 建模依据与做法 |
| --- | --- | --- |
| 室外 | Museum、WalkCentreB、WalkMosaic、WalkBArc、WalkArchiveDoor | [外墙](../museum.py)按照片拟合折片错缝和内衬，通过 64 段网格重复实现。首层柱网、低入口及坡道参照原状图。室外高差查看 CentreSteps、CentreRamp |
| 一层 | MuseumHall、WalkTimeline、WalkTierRoom、WalkPanelB | [架空柱廊](museum_levels.py)、西侧门厅、低门厅与接待室。[报告厅](assembly_hall.py)有九排分级座位、前排缺位和台上七椅。台前单独做四级踏步和讲台。保留图名 164 人，不增加一把椅子凑数 |
| 二层 | MuseumPass、WalkMezzanine | 依据楼梯高程推定过厅与西侧房间。缺完整二层装修底图 |
| 三层 | MuseumGallery、WalkPassageB、WalkRelief、WalkPreface、WalkSandTable、WalkRailHistory | [校史馆展厅](history_gallery.py)依据开馆实景搭三面浮雕、赋文台、历史建筑沙盘、火车头和展柜。按正式馆介设置 16 组内容，排列与展品细节为示意 |
| 四层 | Alumni、WalkCommonsB、WalkCouncilB、WalkFoldsB、WalkCourtLight、WalkPavilionB、WalkHighLight | [校友之家](alumni.py)分讨论区、会议及座谈室、办公、茶歇、文创长廊和露台。[折面屋盖](alumni_roof.py)裁出 30 处菱形天窗，沿斜墙开 43 处窗。分隔及家具参考施工图与材料手册，呈现设计方案 |

[几何检查](alumni_audit.py)从导出的三角形复查踏步、转台、室内陈设和天窗玻璃。通道沿三条平行线每 4 厘米采样，横向间隔 30 厘米，检查脚下支承和其上 1.92 米范围。梯段检查中心，转角与相邻采样点之间仍可能有障碍。室外接缝另查高低入口、东侧与南侧台阶底边。

### 地信楼与地质博物馆

[总图读数](../工程图件.md#潇湘地球科学楼和地质博物馆)和[楼层坐标](earth_plan.py)用南楼西南角作基点，+x 沿南墙向东，+y 进入中庭。两栋的相对零点分别为 2.15、2.75 米。西侧两段连廊各消化 0.30 米是建模假设。

| 空间 | 三维视角 | 可确认程度 |
| --- | --- | --- |
| 北楼、内院与廊桥 | WalkEarthFront、WalkEarthEntry、WalkEarthCourt、WalkEarthLink | 校方正面和内院图。楼间浅坡、石材分缝、廊桥竖向位置、植栽高度推定 |
| 五个楼层 | EarthFloor1–5、WalkEarthNorth、WalkEarthWood、WalkEarthLime、WalkEarthBloom、WalkEarthTalk | 北一和南一至四的交流空间逐层有实景，开间位置、工作间与家具推定 |
| 学院会议室 | WalkEarth216、WalkEarth338、EarthAuditorium、WalkEarthStage | 清单与实景互证。127 暂排 10 排共 180 席，置于一层连体，非房间定位图。338 明确在南楼 |
| 地库 | EarthB1、WalkEarthBend、WalkEarthBay | 在[地库模型](earth_garage.py)里从入口沿坡道至弧形转弯，保留两处上行楼梯。外圈和车库口有图，车道高程和内部布局推定 |
| 博物馆东翼 | WalkGeoDoor、WalkGeoSteps、Geo1、Geo2、WalkGeoTheatre | 入口收进，通高玻璃，楼梯中间有平台。1483 矩形与天窗的关系未确证。科普报告厅用途有据，位置及 108 席为推定 |

[地信楼检查](earth_audit.py)从 GLB 的楼板、台阶和家具实例读取几何。检查走道与坡廊采样点的净空、各梯段及平台，车库内沿两条车道检查支撑面，并确认露天坡道上没有地面封口。楼南路线和内院南北步道必须落在铺装上。测试有间距，未作全场景碰撞或使用安全鉴定。

### 地质馆七厅

馆内按校方[七个主厅](https://xcb.csu.edu.cn/info/1313/1632.htm)分组，展厅的连接与次序供模型游览。序厅、玻璃回廊和中庭与七个主厅分别统计。房间分界、结构详图和展位图尚缺。[采购记录](../工程图件.md#展品采购的量尺)只约束编号标本的外包尺寸。

| 空间 | 视角 | 含义 |
|---|---|---|
| 序厅 | WalkGeoFoyer、WalkCrinoid | 电子屏对高窗，深色地坪，海百合长幅有茎和羽状分支 |
| 地球奥秘厅 | WalkSolar、WalkTerra | 轨道灯、行星展墙、弧幕与展球，水陆采用 Natural Earth 简化海岸线 |
| 古生物地史厅 | WalkFossil、WalkGeoAtrium、WalkFold、WalkGeoTable、WalkGeoTime | 大小两具展示骨架、独立肋骨和颌骨、岩台、地层墙、建筑沙盘。种属与沙盘原型待核 |
| 科普报告厅 | WalkGeoTheatre | 一层西翼为推定位置，另有地科楼 127 报告厅 |
| 矿物岩石厅 | WalkGeoRocks、WalkGeoRock | 有二楼位置记录。石样的朝向与切面、底座和相邻展位按可用空间拟合 |
| 矿石矿床厅 | WalkGeoMine、WalkGeoOre | 墨绿门头、错台展岛和蜂窝灯，阶梯柜和红色标签 |
| 珍宝观赏厅 | WalkGeoGems、WalkGeoGem | 深框、六边纹饰、单柜与成组玻璃罩。编号小样与背景小样分别建立 |
| 学科史厅 | WalkGeoArchive | 红墙、格架、仪器和无特定身份的雕像示意 |

网页和离线版可以搜索“标本 1”“箭石化石”等，从节点实际朝向计算近景。[展品检查](geo_audit.py)先在局部系对比网格三轴，再独立核对前三件含底座总高、32 个近景落点、七厅名称与过道两侧抽样。厅外临时开放及参观要求以学校公告为准。

## 岳麓山采矿楼

[结构数据](../data/mining.json)的原点取主轴十字中心。从北侧前坪面向大门，图纸横轴向右指西，纵轴向里指南。沿用原提取文件中的边名作为索引，地理方向由 [校园变换](mining_plan.py) 统一给出。[装配程序](mining.py)把外墙窗扇放进所属楼层，瓦顶与前坪各自成件。相对首层的标高由一号梯剖面和屋面标注控制，绝对位置依据地图长边拟合。门廊前的题石、纪念物和树木参考不同时期的实景，可能存在年代差异。

| 分层或视角 | 依据与限制 |
|---|---|
| MineLower、WalkMineLab、WalkMineCourt | 西端有窗的四开间，夹层地坪拟合为 −3.24 米。一号东梯低口 −2.08 米另有剖面，两者分开接坡 |
| MineFloor1、WalkMineEntry、WalkMineStair | 保留二号主梯，参照木护壁和半层窗。一号东梯与电梯按维修方案展示。屏风用原创地层图案代替无法辨认的书法 |
| WalkMineGallery、WalkMineModels | 懿德馆和教学模型室依据两篇报道分别拟合。所在层、开间以及两处的相互关系未核实 |
| MineFloor2、WalkMine222、WalkMine224 | 217、218、222、223、224、227 及接待室分开建模。房间用途有记录，房号在走廊哪一侧未定 |
| MineFloor3、MineFloor4、MineFloor5 | 结构墙线和柱位按层取值，轻隔断、办公家具和检修设备按可用空间示意。第五项只看中央闷顶 |
| MineT301、MineT302 | 独立实景拟合，分别用红座、木色前桌、红幕和蓝座、深色主席台、凹槽灯。排数与席位只统计模型，不外推真实容量 |

**没有定位的房间如何处理**

从 [ZMINY](https://54sh.csu.edu.cn/info/1092/4718.htm) 与 [RM2030](https://srse.csu.edu.cn/info/1057/2030.htm) 能看见两侧窗和中间阶梯。主楼结构图有贯通长廊，横跨两翼放一个报告厅会截断长廊。在 `CSU.blend` 用场景选择器切换，GLB 的默认场景保留校园坐标，两个附加场景各用本室的地面中心线作为基准。网页从采矿楼分层按钮选择 T301 或 T302。转给只支持单场景的工具时，应只处理默认场景，另存两个独立空间。定位有图可核后再并入实测轴网。

[三维验收](mining_audit.py)从导出的三角面检查窗组、门洞、走道、踏步、夹层场地开口与座椅支承。检查点通过也不能证明全空间无碰撞或符合通行规范。

## 五舍、八舍本批修正

依据四月建筑图和五月修改图，五舍二层以上活动室左侧有斜角，右侧另隔一间。两边门洞分别连接走廊，中央前窗之后是首层雨棚，楼上没有把雨棚全部算成房间。八舍 220 活动室前墙是分开的窗组，首层配电间、值班区、北侧门外平台与侧边短梯分别建模。活动室 400 毫米方柱按四角布置，五舍梁横向跨中，八舍梁沿进深。两图的「≤50 人」是容量上限，没有按 50 把模型填满。

FiveFoyer、FiveClub、EightFoyer、EightClub 为新增剖面。WalkFiveClub、WalkEightClub 为室内观察点。五舍长桌、幕布、吊扇参考 2024 年维修前照片，示例放二层，方向与维修后的实际陈设未核实。其余楼层不照搬该家具。

## 岳麓山化学楼

建筑图明写三层，4.25 米层高，13.68 米建筑高度。将旧模型四层改正后，从三张修缮图框分别恢复墙体，保留洞口及不同层的分隔，楼梯按图示两侧双跑布置。蓝白走廊墙裙、蓝色门、80 毫米踢脚来自装修图。实验台只在一个开间示意，不按设备图块推断采购数量。

ChemOld1 至 ChemOld3 可查看各层，WalkChemOldHall、WalkChemOldStair、WalkChemOldFront 分别看走廊、楼梯和南门。房间家具、窗高、屋面及校园绝对地坪含拟合。来源和重算方法见[本批处理](../本批处理.md)。
