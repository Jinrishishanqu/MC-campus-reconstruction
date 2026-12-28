# 公开照片与相机几何实验

建模脚本可以直接使用整理好的数据。这里记录的是用原始资料复查尺寸的方法。原图、视频、神经网络权重、点云和特征数据库均保留在本地。详见 [数值记录](../data/ai_checks.json) 和 [图片索引](../data/photos.csv)。

## 在 RTX 4060 Ti 16 GB 上的结果

同一栋楼要有足够多的重叠视角，照片中还要有可辨认的稳定特征。对 64 张不同影像进行了 12 组共 68 次输入。小模型的两批峰值分配分别约 1.8 与 2.7 GiB。显存只反映这两批输入。

1. 用 [Depth Anything 3 Small](https://huggingface.co/depth-anything/DA3-SMALL/tree/e08cab65ca0ec38e7826075418411ab90cab4da3) 同时推断相对深度和相机内参。先统一裁切，通过逆矩阵把内参还原到原图坐标。预测深度没有绝对米制尺度。
2. 用 [PyCOLMAP](https://github.com/colmap/colmap/blob/main/python/README.md) 在 CPU 上做特征匹配和稀疏重建。相机自由估计时，个别焦距与画幅之比偏离常见范围数十倍。重投影误差小仍可能退化。固定预测内参后重新匹配，分别尝试默认和放宽初始化条件。
3. 在原图标四角，解共面矩形的两条对角线中点重合条件，以 **高除以宽** 记录比例。对焦距做 ±15% 扰动，比较夹角、跨照片重复性和相对深度的一致性。尺度锚点另取自底图和公开尺寸。
4. 只把可靠的比例用于参数建模。同一结论至少保留图号与限制。转角、挑檐、台阶、房间分隔需要另看侧面和室内资料。

| 对象 | 配准数、稀疏点和三视图以上点 | 使用判断 |
|---|---|---|
| 岳麓山南门 | 3/4 · 129 · 100 | 两图的高与柱心距之比 1.118、1.132 |
| 民主楼 | 4/5 · 129 · 105 | 檐下至门槛高与门楼宽之比 1.659、1.625。三角化夹角中位约 4.9°，纵深把握较低 |
| 岳麓山图书馆 | 6/6 · 261 · 213 | 五道窗带高度比 0.402、0.396。整楼轮廓受天空影响，深度偏差大，舍弃 |
| 民主楼拱门补组 | 6/7 · 423 · 275 | 用于核对门楼分件。其余各组没有形成可用稀疏解 |

表中为固定内参并放宽初始化条件的一轮。重复图、窄视角和来源年代不同限制了这些结果。没有把这些点直接拼成全校模型。将来如有同一时段、同一焦段且环绕连续的素材，可再尝试多视图稠密重建。

## 重跑方法

在仓库根目录操作。Python 3.11、Windows、兼容 CUDA 12.8 的驱动。AI 环境独立于建模环境，两个环境中的 NumPy 版本不同。将所需的公开图按 sparse.py 中的编号以 .jpg 后缀存进 local/tri，先核对图片索引中的 SHA-256。旧编号见 [潇湘图片索引](../../xiaoxiang/data/references.csv)。权重只需把上述固定版本的 config.json 和 model.safetensors 放到 local/tri/da3-small，脚本会核对摘要。

```powershell
uv venv local/tri/vision --python .venv/Scripts/python.exe
$vision = 'local/tri/vision/Scripts/python.exe'
uv pip install --python $vision --only-binary :all: pycolmap==4.2.1 numpy==2.2.6 scipy==1.15.3 pillow==13.0.0 opencv-python-headless==5.1.0.95 requests
uv pip install --python $vision --torch-backend cu128 torch==2.9.1 torchvision==0.24.1
uv pip install --python $vision --no-deps depth-anything-3==0.1.1
uv pip install --python $vision omegaconf==2.3.0 addict==2.4.0 einops==0.8.2 safetensors==0.8.0
$north = 'Lotus','Memorial','Peace','Gate','Avenue','Plaza','Hillside'
$detail = 'Fan','Skywalk','Westfront','Roof','Arch'
& $vision -B campus/research/multiview.py local/tri local/tri/da3-small local/tri/depth1 --sets $north
nvidia-smi
& $vision -B campus/research/multiview.py local/tri local/tri/da3-small local/tri/daStudy --sets $detail --size 980 630
nvidia-smi
& $vision -B campus/research/sparse.py local/tri local/tri/sfm1 --sets $north
& $vision -B campus/research/sparse.py local/tri local/tri/sfm2 --sets $north --prior local/tri/depth1 --loose
& $vision -B campus/research/sparse.py local/tri local/tri/sfm3 --sets $north --prior local/tri/depth1
& $vision -B campus/research/sparse.py local/tri local/tri/sfm4 --sets $detail --prior local/tri/daStudy --loose
$rooms = 'Mining','MineWing','MineBack','RedHall','BlueHall','B214'
& $vision -B campus/research/multiview.py local/tri local/tri/da3-small local/tri/depthMine --sets $rooms --size 784 560
nvidia-smi
& $vision -B campus/research/sparse.py local/tri local/tri/sfmMineFree --sets $rooms
& $vision -B campus/research/sparse.py local/tri local/tri/sfmMine --sets $rooms --prior local/tri/depthMine --loose
.venv/Scripts/python.exe -B campus/research/record.py local/tri
```

单次推理程序在 finally 中同步设备、释放缓存，随后进程退出。核对日志打印的进程号已经退出，再进行下一批。不要关闭其他程序。已存在的完整稀疏模型会被重读，改变输入或参数请使用新的输出目录。不同版本、线程调度及随机初始化可能令点数略有变化。

### 采矿楼和中铝科技大楼

同批 36 张图按门楼、前翼、背面、红椅讲堂、蓝椅讲堂和中铝 B214 分六组。推理峰值 1978.2 MiB。累计输入 104 次，对应 100 个原图摘要。每组取自[照片表](../data/photos.csv)，与参数文件 [sparse.py](sparse.py) 中的照片名对应。

| 固定预测内参并放宽初始化 | 注册 / 输入 | 稀疏点 / 至少三视图 | 中位三角化角 | 平均重投影偏差 |
| --- | ---: | ---: | ---: | ---: |
| 采矿楼中段正面 | 3 / 7 | 128 / 82 | 28.53° | 0.808 像素 |
| 采矿楼 T302 | 3 / 7 | 62 / 39 | 48.25° | 0.635 像素 |

另四组以及内参自由估计对照组没有得到保留的稀疏重建。照片中座位重复，幕布内容会变，不能用匹配点数推算座数。通过 `python campus/research/facades.py local/tri/depthMine --mining` 重算正面门楼红砖外缘。以照片原始宽度 831 像素标定同一墙面，檐下至室外墙脚高除以宽，在 ZMINH-04、08、15 分别为 1.066、1.055、1.073。透视投影所得角度为 87° 至 93° 之间。近正面图的深度趋势相对差约 0.002，其余两张约 0.235、0.179，树木及雨篷遮挡的位置只读轮廓，不取深度。这个比例不含坡屋面，不能直接代替总高度。

## 其他几何工具

- [fan_fit.py](fan_fit.py) 从 P7-05 手动对应点检验潇湘 D 座双翼的半径和退台。
- [pond_fit.py](pond_fit.py) 把湖岸控制点与照片对齐，估计水榭和曲桥位置。
- [roof_fit.py](roof_fit.py) 以屋面角点拟合坡屋顶。分离相机姿态、标高和建筑朝向，避免把透视变形画进建筑。
- [parcel.mjs](parcel.mjs) 与 [gate_fit.py](gate_fit.py) 只用于复查[南门附近的历史图](../工程图件.md)。公开附件解包后将用地范围图在本地命名为 `local/tri/parcel.dwg`。脚本校验该图的 SHA-256，校验失败时先确认版本。需 Node 20 或以上，在忽略目录安装解析器。已有同名选取文件时脚本会拒绝覆盖。

```powershell
npm install --prefix local/tri/cad --ignore-scripts @mlightcad/libredwg-web@0.10.1
node --max-old-space-size=4096 campus/research/parcel.mjs
.venv/Scripts/python.exe -B -X utf8 campus/research/gate_fit.py local/tri/parcel.selection.json
```

此次读取出现代码 4 警告。通过图名和日期只选择一个图块，并逐一断言所用轮廓、符号、标注及 10 个跨期参照物。该过程不能证明整个文件无损。内嵌现状底图与外层用地框有明显的平移差异，不能用图幅边界、外框或其他校区的变换套入。对位只拟合局部平移，建筑质心残差中位数 1.04 米，最大 3.26 米。判断层数用独立的楼层文字，两个有效标高之差用作屋面相对高度，有歧义的轮廓不采纳。

311 个候选符号中，220 个能与邻近文字及文字对象高程互相校验。与近邻中位数相差超过 1.32 米的 4 个点不参与平滑。剩余点仅用于历史场地对比，插值成 12 米网格，远离观测处退回原地形趋势。脚本将每个 36 米方格轮流留出，校验其余已筛选点的插值能力。此检验不包含坐标配准误差、点筛选偏差或后续工程变化。复算时默认与仓库内的统计摘要比对，明确传入 `--save` 才改写摘要。

## 校方公开公告索引

```powershell
.venv/Scripts/python.exe -B -X utf8 campus/research/bulletins.py local/tri/bulletins engineering results intent purchases awards
```

脚本读取采购中心公开列表中的标题和链接，顺序访问、间隔请求并在本机缓存。对新目录执行可取得另一时点的快照。按需选择栏目或追加 `--pages 1 2`，后者只输出指定页面。快照日期 2026-12-27 时工程招标 523、工程结果 431、采购意向 1,137、货物服务采购 2,219、货物服务结果 2,236。这里只计列表标题。公告正文、答疑中提到的图件、网页能实际下载的附件和现场实施依据应分别核实。同一项目有过废标、重发和更正时，跟踪到对应包号再使用。原始文件均留在被忽略的 local 下。

## 两种平面配准

```powershell
.venv/Scripts/python.exe -B -X utf8 campus/research/plan_fit.py 2380 2722 2532 2696
.venv/Scripts/python.exe -B -X utf8 campus/research/court_fit.py
```

[plan_fit.py](plan_fit.py) 记录 ATDOC 一期第 215 页扫描总图的 18 个人工判读点，按 9914 × 7011 像素整页计，左上角为原点。取地图轮廓的最小旋转外包矩形中心，同口径在图上估读，9 处拟合三参数仿射的每个输出轴，9 处保留核验。拟合组平面偏差中位数 2.79 米，留出组 8.20 米，留出最大 14.50 米。图上的审批轮廓和现状体量可能不同。不能据此整体移动建筑、替换校界或直接量取门窗。脚本可传入任意多对 u、v 检查大致落点。

[court_fit.py](court_fit.py) 将学校[潇湘相册第 5 页](https://zhaosheng.csu.edu.cn/xyfc/xxxq/5.htm)的 xx5-05 中四片蓝色网球场的双打边线作为共面参照。2400 × 1599 像素图上拟合 16 个角点，已知量采用地图场地中心和通用双打尺寸。逐片留出时，角点偏差中位数 0.705 米、最大 1.463 米。三排篮球场可辨认的 15 个中圈投至模型，北坐标中位数约 175、145 和 116 米。相邻两排要给篮架留空间，模型取 175.13、143.70 和 112.20 米。最西两列、东侧边角超出相片校核范围。跨越地面高差、航拍遮挡和场外远处不采用这一变换。

## 工程图纸版本

查找入口及附件位置见[工程图件](../工程图件.md)。按 [drawings.csv](drawings.csv) 将逐项登记的 93 份建筑、规划和景观 DWG 在 `local/tri/trade` 中以第一列命名。首条命令检查所有 DWG 文件的版本和摘要，也可只传要核对的一个或几个文件名，不带扩展名。第二条需要与 parcel.mjs 相同的 libredwg-web 版本，仅对两份确认过的图提取本地地形校核所需的记录。已有同名选取结果会停止，避免覆盖手工核对的记录。

```powershell
node campus/research/drawings.mjs
node --max-old-space-size=4096 campus/research/drawings.mjs --survey
```

如需核对带专业图层的分图，可以单独运行 `node --max-old-space-size=4096 campus/research/drawings.mjs --extract ylMiningPlan ylMineFrame ylMineBase`。只处理清单中明确点名且摘要一致的图，重建被 Git 忽略的 `local/tri/trade/<编号>.json` 与同名 `.blocks.json`。前者为所选标准实体，后者为图块。该命令会覆盖这两类自动缓存，不覆盖手工判读或原件。各个项目可能有依赖未加载的自定义对象，图上留白需查另一专业底图。分图命令与测量模式分开运行。

公共教学楼总承包附件的大 RAR 内含嵌套 ZIP 与 RAR。Windows tar 列出的文件可能只是最后一层的两份装配式图。用 rarfile 4.2 检查外层目录和 CRC，可读取以存储方式封装的建筑 ZIP 与景观 RAR。ZIP 旧式中文目录可用 Python 的 `metadata_encoding="gb18030"` 识别。只提取指定文件到自定本地路径。PDF 按文件页序，避免封面和附图导致页码错位。

读图时先分开图框、底图和设计对象。主总平、宿舍总平和单体图分别审查图形单位，建筑单体内的毫米不能直接加到总图的米上。部分图在 LibreDWG 中有非零告警。逐项检查选取的图块实例、缩放、旋转、点数和标注，无法解读的自定义对象保留空缺。两张宿舍图和两张教学楼图均不作竣工证明。

### 两份麓南总图的标高

完成上面的本地筛选后，在项目根目录运行以下命令。无参数重算 8 米网格并与仓库的 [lunan.json](../data/lunan.json) 比对。`--compare` 另测建模使用的连续地面，`--mesh` 另测实际导出的三角形地面。只有显式传入 `--save` 才会更新模型网格。

```powershell
.venv\Scripts\python.exe -B -X utf8 campus/research/lunan_fit.py --compare
.venv\Scripts\python.exe -B -X utf8 campus/research/lunan_fit.py --mesh output/campus/CSU.glb
```

1. 检查图块与图签，核对同名文件的摘要。总图用米，选择保留楼翼对齐。用升华 20、21、24、25 栋及南一舍、二舍求中位平移。南六舍作为独立检查，未参与求解。
2. 用圆心和文字对齐点做双向最近邻，要求距离小于 4.25 米，第一与第二候选差大于 0.9 米。两图的文字竖向属性不同，一图能核对文字的高度值，另一图竖向属性为零，只用其印刷读数。重合点要求相距不足 0.1 米且读数相差至多 0.01 米。
3. 局部七邻域中位差超过 1.63 米的点留在本地，可能是沟底，也可能是真实挡墙落差。以最近六点距离加权，按 8 米间隔取十分米，按支撑距离渐隐。仓库只保存概化面。35 米为模型名义基准，两张图与其他校区不保证同一测量基准。
4. 按 32 米方块逐块移除后重新拟合，单独报告留出误差。道路、基础、台阶等局部调整随后进行。最终网格的点位偏差是对历史图的拟合误差，不能代替留出检验或现实测量。

### 宿舍单体验证

`node --max-old-space-size=4096 campus/research/drawings.mjs --dorms` 从两张单体图核对指北针多段线、轴距、走廊轴线、修缮图的四人间注记数、室外地坪、门厅、梯下及屋顶。八舍立面图例的朱红色面砖对应一种填充名称，选中修缮立面上的同类区域复核。填充名称本身不能用作材料名称。两份原件的摘要和句柄相互关联，换图必须重新选取图框。该步骤不导出建筑图原件。

### 图书馆中庭与书架

`node --max-old-space-size=4096 campus/research/drawings.mjs --library` 直接读取 [图件目录](drawings.csv) 中的 ylLibrary。图纸标为现状及拆除，各层图框横向间距为 126.15 米。原图的平面采用毫米，八层与负一层的图框居中方式还改变了纵向偏移。以两侧横向楼梯对齐层间坐标。

- 核对顶层、两侧平台、上屋面与最高边缘的七个数值，检查平台和附属用房图签。另核对层标高和三至六层约 10.97 × 16.01 米的中庭开口。挑空的北端伸入楼梯，不能用整块竖直透明盒替代。
- 书架符号由 600 毫米外框、500 毫米内框和两根对角线构成。只取四顶点外框，每排保留中心横坐标和前后端的纵坐标，按毫米取整排序。各层数量和摘要见 [library.json](../data/library.json)。
- GLB 复核读取每个实例的坐标、旋转、尺度和实际柜体端板，忽略凸出的标签与手轮。重组同一摘要可检出漏排、错层或某一排长短偏离。书架的实物尺寸和是否保留到今天没有现场复测。
- 解码这份 DWG 时库返回代码 64。选用的尺寸在逐图检查后再复核，未声称完整还原全部图层。

### 潇湘全区总图与宿舍片区

工程标段、图名与附件路径见[工程图件](../工程图件.md#潇湘完整总平面的-cad-在哪里)。将原图在本地命名为 `xxDormSite.dwg`。模型构建只读取汇总网格。配准复核在项目根目录执行，原始抽取文件写入本地研究目录，已有同名文件时不覆盖。

```powershell
node --max-old-space-size=5152 campus/research/drawings.mjs --master
.venv\Scripts\python.exe -B -X utf8 campus/research/master_fit.py --compare
```

1. [图块检查](master.mjs)先核对图签、模型空间、标高符号基点、三角尖端、对应属性、比例与朝向。旧字码按图中标识还原。此次解码器返回 68。对选用的几何单独校验，未核对的旧式对象和图纸空间不参与运算。
2. [配准与留出](master_fit.py)以金贵楼、毓秀楼、体育馆主馆、综合教学楼 B 座和建艺楼外接矩形为控制。只解旋转、等比缩放和平移。四栋检查建筑按同一顺序比较，单平移的偏差分别为 8.29、6.55、5.25、5.67 米，相似变换后为 5.11、4.59、1.81、1.81 米。A 座、图书馆、轻合金等跨期轮廓不一致，未参与解算。误差包括底图偏差和建筑外边界选取的影响。
3. 332 个标高符号，去掉 17 个括号双值和一个其他图层的单值。314 个候选中 266 个在校界内。排除投到水体的 7 处及 3 处可能属于高架或上层平台的高值。其余 256 个设计参考点以 16 米网格、0.1 米分档，距观测点较远时减弱影响。连续保留整块 96 米街区不参与拟合，255 个有邻近支撑的标记绝对误差中位数 0.277 米，P90 为 1.312 米。
4. 宿舍片区另有 1030 个圆点符号。去除重叠副本得 746 个，729 条不重复数字。读数与对象高度相差约 39.088 米，不能照搬对象的 Z 坐标。保留相互最近、与次近候选有明显间隔的 698 对。取校内且在后湖路以西的稳定点 425 处。8 米网格、32 米分块留出，中位绝对误差 0.130 米，P90 为 0.441 米。后湖路的上跨、下穿另外分层建模，避免把路面和盖板平均成坡。
5. 上述留出是插值器在同张图内的检验。实际场景还需和道路、楼底与湖岸相接。用下节命令加 `--local-table xdGround` 生成或核对本地详勘表，再运行 `master_fit.py --holes --mesh output/campus/CSU.glb` 核验实际三角形。153 处孔口均未用于插值。图件和报告可能采用相近时期的基础资料。两者的一致程度不能外推为当下高程精度。显式传入 `--save` 才会更新 [xiaoxiang.json](../data/xiaoxiang.json)。

### 三份详勘报告

[工程图件](../工程图件.md)按标段记录公开附件和具体路径。复核时，在可用 Python 3.11、NumPy 和 `pdfplumber==0.11.9` 的环境里执行 `python campus/research/spot_checks.py`。可选 `--folder` 指定含以下三个 PDF 的目录。仅整理公开图表的地面高度，默认不写文件。模型构建无需 PDF 解析库和原始文件。

| 本地文件 | 来源 | 页序 | 有效点 | 高程范围（米） |
| --- | --- | --- | --- | --- |
| interPoints.pdf | YLCROSS 附件 3 详勘压缩包内勘探点一览表 | 1–2 | 40 | 41.38–43.90 |
| smartGround.pdf | SMARTS 详勘报告 | 20–21 | 61 | 33.75–38.97 |
| xdGround.pdf | XDCAD 挂网附件 2 详勘报告 | 38–42 | 153 | 34.60–36.69 |

逐文件核对 SHA-256。重新按页面坐标排列表格文字，检查行号和勘探编号。宿舍表未见 85 号，155 至 159 号写明取消。分清地面高程、钻探深度和地下水位，按东、北排序并单独核对东坐标的带号。仅减去局部原点，跨校区套合仍需用原图或建筑控制点复核。不能把同一批设计图转印的资料视为相互独立的实测。

交叉学科大楼总图的三段数组在解码时出现空指针或异常长度，诊断时跳过这些数组，未采用受影响的弧段。建筑图、总图和景观底图分别核对。完整通过摘要检查只说明文件相同，不代表解析器读出了全部构件。

### 两馆嵌入平面

同一条 `drawings.mjs --master` 命令会核对[两馆测读表](../data/arenas.json)。主馆屋盖两端的外包框中心为平面原点，东为 x，北为 y。副馆绕这个原点逆时针 20°，先投到副馆坐标再比较前沿、屋盖折线和两组踏步外包框。楼梯数组前三项用主馆坐标，末两项用副馆坐标。误差容许 0.011 米是图内读数取整容差。实际套合精度还受底图、投影及竣工变化影响。

另运行 `python campus/research/plan_fit.py 3127 3433 3318 3532`，两馆估计中心的相对差为西 94.7、北 48.6 米。这里比较相对位置，未当作第二次实测。高度来自工程资料，池子尺寸和席位总数另据设备、开馆记录，检查脚本不会从屋盖图推导这些数值。

### 两馆前坪的双视角复核

运行 `python campus/research/arena_fit.py`。两张 2400 × 1599 的招生网照片 [xxp4-04](https://zhaosheng.csu.edu.cn/xyfc/xxxq/4.htm) 和 [xxp3-03](https://zhaosheng.csu.edu.cn/xyfc/xxxq/3.htm) 在[实景索引](../../xiaoxiang/data/references.csv)有原图链接及摘要。无需照片也能复算。程序将局部读点还原到原图，按总图的屋角和梯口各自拟合两台相机。云台姿态及相对起飞点的高度只作初值。

| 照片 | 用于拟合的控制点 | 原图重投影中位差、最大差 |
| --- | ---: | ---: |
| xxp4-04 | 13 | 9.0、21.0 像素 |
| xxp3-03 | 8 | 3.7、17.7 像素 |

没有用副馆入口顶及主馆外倾玻璃屏四角来求相机。用两组视线交会，前廊两端约 16.6、15.8 米。主馆玻璃屏上沿约 21.5 至 21.6 米，向南多探出约 4.5 米。与室内净高、楼板及挑檐交叉检查后再定模型尺寸。馆名墙下角解到 −1.8 米，说明近景绝对高度误差可达米级。用实景辨认上下两级平台，以地面为零重估墙高。三排树池仅回投到地面。实际树数、停车线、栏杆间距、臂长及灯具属示意。切忌把拟合残差换算为地形或竣工测量精度。

## 分图校核桃花 C 栋

在项目根目录运行 `node --max-old-space-size=4096 campus/research/drawings.mjs --taohua`。先验三份 DWG，再从原始文件读取成对轴号、总尺寸、房间文字和实体插入。结果与[桃花测读表](../data/taohua.json)比对。记录选择见[工程图件](../工程图件.md#岳麓山桃花学生公寓-c-栋)。LibreDWG 0.10.1 读建筑图提示 68，结构图、暖通提示 4，因此限定为可复核的局部测读。建筑图中缺失的整段墙线不能按敞开处理。

1. 建筑修缮图按图签确定四个平面，三至五层共图。只读修缮图框，避开左侧原状图和下部放大样。盥洗间是左对齐的三字文字，取字串中点分配到轴格。六台洗衣机在二层图、原状图、放大图各出现一次。
2. 结构图分六块读 2250 条墙线。按 240 毫米厚的两面恢复墙轴，核对内走廊、南北退台、阳台隔墙。板图用来补对位，房间用途看建筑底图。
3. 暖通图只看建筑背景。用各图框下、左侧的总尺寸定位。对比床图块边界和采购长宽，按插入点所在轴格分房，再统计四人、六人和非学生房间。四、五层标高按上下层等距推算。不得把图纸上的家具条件视为现住人数。
4. 工程量清单与图块、文字是三组计量。例如淋浴器数能核对盥洗间标记总量，不能代表宿舍数。采购床数与平面数的差留在核验结果中。

### 素质教育中心 B 栋

在仓库根目录运行 `node --max-old-space-size=6144 campus/research/drawings.mjs --alumni`。核对本地 7 份图的摘要、框位、总轴距和[测读值](../data/alumni.json)。可在参数后追加一个或几个图名，如 `alumni1 alumniSteel`。解码建筑与一层图时报告 68，屋顶景观 69，说明、三层、四层及钢架图 4。这里只核验明确读出的实体，不能证明全图完整。

1. 一层原状与装修图偏移 144006.94 毫米。用两侧总轴线尺寸确定原状中心，用装修图东北圆柱和外排柱内收量定位第二套坐标。层名 COLUMN 与装饰柱分开。仅按图块名称会多算 1 根结构柱。
2. 座椅取图块实体边界中心，先施加含镜像的比例，再按弧度旋转。沿 x 合排、沿 y 排序。九排座椅交错排列，靠台一排留两格空位。后部钢平台 Hs 加值另列。家具图块不决定钢架标高。
3. 四层检查两条总轴距、折墙关键点与 43 处窗图块。建筑改造图另读屋面外框和 30 个天窗中心，景观图在块表内取 dt 底图和铺装阵列。同一建筑出现于多个专业底图，避免把这些副本当作对现状的多次独立测量。
4. 具体清单表名、行号、设计补充说明及校史馆不同时期的资料见[分层测读](../工程图件.md#b-栋分层测读)。

### 地信楼地块复查

沿用 `node --max-old-space-size=5152 campus/research/drawings.mjs --master` 与 `python campus/research/master_fit.py --holes`。前者对 XDCAD 总图按句柄重新量南墙方向、分段外缘、三处突出轮廓、六个开间、局部高度和室外标高。后者以整校区旋角加上南墙角，保持图上尺寸，取三个现有地图构件共八处角点的平移中位数。该局部位移只用于楼群，勿写回整幅地形。原图警告和推定范围见[工程图件](../工程图件.md#潇湘地球科学楼和地质博物馆)。

### 地质博物馆采购

将 GSTART、GSAM 与 GRESULT 对应的公开页原文分别记为本地 GSTART.html、GSAM.html、GRESULT.html，在仓库根目录运行 `python campus/research/specimens.py local/tri`。按项目号和成交表列数核对，逐行展开第一列跨行的包号，保留原始尺寸顺序。另加 `--save` 会更新尺寸表。在公告列表页按文章类别拼接的地址可能返回 404，遇到同号标题先按招标编号检索校方正式条目。

地球仪采用 [Natural Earth 1:110m 陆地面](https://www.naturalearthdata.com/downloads/110m-physical-vectors/)。将[原始 GeoJSON](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_land.geojson)存为 `local/tri/ne_110m_land.geojson`，运行 `python campus/research/globe.py` 复核。缩小到直径约 1.7 米后简化外圈，不表示行政区划。另加 `--save` 可重建 [coasts.json](../data/coasts.json)。

### 采矿楼图纸到模型

```powershell
node --max-old-space-size=4096 campus/research/drawings.mjs --extract ylMiningPlan ylMineFrame ylMineBase
.venv/Scripts/python.exe -B -X utf8 campus/research/mining_fit.py --check
```

本地先保留原始来源包，模型只读 [mining.json](../data/mining.json)。生成时去掉 `--check`。以结构图八对相互垂直的总尺寸分别恢复各图框原点。四层墙柱图、四张梁板图同为 92.8 × 16.8 米控制轴线，翼部 14.4 米。读取走道两侧墙线时先合并柱截面。例如 1F37F 覆盖 660 毫米，墙线上 1660 毫米的断口可能只剩 1000 毫米。保留单独的柱列，不能把每道空白都解释成门。窗组开间 3.4 米，首层洞宽 1.9 米，二至四层 2.4 米。短轴的端窗分层另取。

4F543 至 4F56D 依次为 −2.08、0、1.95、3.9、5.7、7.5、9.3、11.1 米。用 4F537 至 4F53D 的级高、级数和 4F58D 等水平分格交叉校核，半跑的踏面数比立面数少一。闷顶楼板 14.7 米，翼部屋架从 14.5 到 18.792 米，中央从 19.3 到 24.191 米。结构标高、实体压脊最高点和暖通底图的建筑高度是不同对象。57C9 与 57EB 的夹层轴线长 24 米，含朝西两个无窗基础开间。没有取得下庭院的实测绝对高程。

### 已收集资料的整批处理

本次不再发起外部检索。七组工程新增的 55 份原图用既有摘要核对，处理记录写入 [batch.json](../data/batch.json)。83 条新增来源逐项记录于 [batch_sources.csv](batch_sources.csv)，可用几何、版本佐证、未能定位和缺少附件分别说明。

运行 batch_fit.py 重建批次数据，--check 逐字核对已保存结果。chemical_fit.py 同样只读取本地缓存。原始维修平面以 74.50 × 15.76 米轴线对齐，三层各自配准，实墙由相对的墙面线和小闭合区域合并恢复，不把门洞当成连续墙。窗台及过梁再按开口宽度补。原始 WALL 中 250、370、125 毫米面距需要保留，不能把它们当成 240、360、120 毫米后直接丢弃。

两个麓南道路标注使用共同坐标原点但不同起点。八舍北路前段 55.58 米降 1.30 米，停车通道 46.58 米也降 1.30 米。总图车位框是四段 6、12、12、24 个，节距约 0.80 米。给道路和挡墙附近的网格加密后，从导出面复核两侧铺装和中心线，防止只验证连续函数而遗漏三角面插值造成的高差变化。图纸坐标配准误差不等于网格检查误差。

交叉楼座椅保留图块的平移、旋转和反向实例。只统计可读图块，保持 516 人文字与 512 加 9 个实例的差异。公共教学楼的局部图线保留未闭合状态，不自动补出全庭院。独立照片示例只表达可见陈设和比例范围，尺寸、排数、人数及高度附估计说明。四组参考模型均以米为单位。
