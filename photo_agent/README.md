# 实拍增量建模

这台电脑已经配置好本机视觉模型。从资源管理器打开 `local/photo-agent/index.html` 查看档案。把新照片按批放进 `local/photo-agent/inbox/`，双击 [处理新照片.cmd](处理新照片.cmd)。窗口会提示分组、模型调用、所选工具、判断和补拍要求。运行结束后刷新工作台。默认本机处理，不启用云端或自动发布。收件箱空且没有已收照片时直接退出。每轮运行一次，不常驻。

命令行的同一入口是 `.venv/Scripts/python.exe -B -X utf8 -m photo_agent inbox`。需要机器可读的 JSON 或指定预算时使用 run。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m photo_agent run local/photo-agent/inbox
```

对象地图可按校区、类型、名字、编号检索，也可直接点选地图。照片与待补页显示授权、归属、冲突和画质。对象档案有补拍建议和楼层。版本对照页显示程序检查通过的候选、前后图和当前版本。页面与本地工作库包含私有信息，勿对外发布。单独更新页面用 `report`。

[调研与取舍](调研.md) · [采集约定](../采集/填写说明.md) · [实拍工具环境](../campus/research/README.md)

在仓库根目录运行。沿用建模环境 Python 3.11 与 `campus/requirements.txt`。第一次使用从仓库里的压缩发布版建立独立的本机基线，不需要原照片库或 Blender 工程。所有命令共用默认位置 `local/photo-agent`，换项目请在子命令前加 `--home local/其他目录`。

```powershell
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 -m photo_agent init
& $py -B -X utf8 -m photo_agent find 采矿楼
& $py -B -X utf8 -m photo_agent show way/218454589
& $py -B -X utf8 -m photo_agent find --kind terrain --near -1075 1398
& $py -B -X utf8 -m photo_agent ingest local/来图/第一批
& $py -B -X utf8 -m photo_agent photos --state unassigned
& $py -B -X utf8 -m photo_agent queue
```

一批可为一个目录或单张照片。目录名、文件名可用完整楼名、采集编号或 `XX-TA_F02_COR_01.jpg`。室内用途与层号明确时识别楼层，方位可写“东立面”。相机定位给出附近候选，不自动落到最近一栋。可用 `assign 照片编号 way/218454589 exterior --section 南立面` 修正，室内用 `interior --section 2`，路段用 `road`，地形用 `terrain`。支持 `ingest 目录 --target way/218454589 --area exterior --section 南立面 --series 修缮后`。每个子目录可有自己的清单。同一拍摄时期或结构状态用相同 series，改造前后分开。series 为空时，按已知年份分组，未知年份另列。独立研究房间不得推测楼层。

也可以复制 `采集/` 的素材索引、楼栋、立面、楼层与房间、路线 CSV 到照片批目录填写，按资料编号关联。或选用目录下的 `manifest.json` 和单图旁的 `照片.jpg.json`。文件名相对批目录使用斜杠。后者只写一张图的属性，不写 file。字段从批默认、CSV 与逐图清单、单图文件、命令行逐级细化。

```json
{
  "defaults": {"target": "way/218454589", "area": "exterior", "section": "南立面", "series": "修缮后"},
  "photos": [
    {"file": "01.jpg", "note": "入口至东侧转角"},
    {"file": "02.jpg", "note": "从转角回望入口"}
  ]
}
```

- 经纬度字段 lat、lon 使用 WGS84。heading 为北向顺时针度数。不要把手机海拔填作地面高。权属 rights 支持“限内部参考”“可随项目发布”“待确认”。最后一种仅记录来源和摘要，跳过像素处理。
- 原件请自己保留。工作库仅保存纠正方向、去除 EXIF 的 JPEG 副本、原文件哈希、局部定位信息与处理记录。副本不会自动遮挡人脸、车牌或房间里的私人信息。默认只在本机处理。只对已经脱敏、授权给指定模型服务的批次使用 `--cleared`。清单中的 allow_api 或 redacted 为 false 会阻止该项授权。可单张 `assign ... --cleared` 或 `--no-cleared`。
- 内容相同的照片只计一次，跨批近似图也会降重。若误判可另补不同角度。错误、弱画质、对象冲突与未定位分开存放。队列 ready 只说明可进入下一阶段。地形和路段缺实测点时保留待补，单图或缺楼层同理。

手机照片可用 HEIC 或 HEIF。本机已装解码器，其他环境按需执行 `uv pip install --python .venv/Scripts/python.exe pillow-heif==1.9.0`。`doctor` 可查工具状态。

用 `& $py -B -X utf8 -m unittest discover -s photo_agent/tests -v` 运行离线测试。不要把私有库或照片清单放进 Git。


## 散图归属与点选量测

照片即使没有清单也可以先入库。工作台的“照片与待补”支持按状态、对象筛选，每页 24 张。点选“标注与归属”后按楼名、道路名或地图中的对象编号检索。若一个名字对应多条道路和一栋楼，需选择具体对象。室内填写实际层号，没有依据时留空。重复拍摄同一组可用“沿用上张分组”。

1. 只做归属或备注时直接点“保存到本批”。量测点都是可选项。不要用当前模型的高度、手机海拔或推测位置当作实测值。
2. 标注建筑时可放大照片，点到实测标志，填编号、东、北、相对高，按“记下这个点”。在下一张可复用同名点的坐标，在新画面重新点选。坡路实测点只填编号和三项坐标，无需像素位置。检查点需单独勾选，不能作为拟合点使用。
3. 逐张保存后点“导出本批标注”。关闭页面前要保留下载的 JSON。页面离线运行，不能直接改数据库。导入后刷新页面即可。文件含私有备注和空间坐标，只留在本机。
4. 下列命令中的路径替换成导出文件所在位置。整批导入会逐张核对照片摘要、原标注和基线。一张不符整批停止。操作写入日志，照片恢复为仅本机。误操作可撤销，已被后续修改的记录不会被强行覆盖。重新运行 run 才会根据新证据重评。

```powershell
& $py -B -X utf8 -m photo_agent annotate "标注文件路径" --dry-run
& $py -B -X utf8 -m photo_agent annotate "标注文件路径"
& $py -B -X utf8 -m photo_agent run
# 下方只用于撤销错误标注，编号见上一条导入结果或照片页。
& $py -B -X utf8 -m photo_agent undo-notes 标注批次号
```

## 直接复核工具

```powershell
& $py -B -X utf8 -m photo_agent doctor
& $py -B -X utf8 -m photo_agent references
& $py -B -X utf8 -m photo_agent tool match way/382877674
& $py -B -X utf8 -m photo_agent tool hybrid way/382877674
```

按[视觉环境说明](../campus/research/README.md)安装工具。工作库下的 `tools/任务号/tool.json` 对应一组已去重的照片。相同输入重复使用缓存。显式重算用 `--refresh` 留存另一份记录。Da3 的相对深度结果在 `depth/set.npz`，稀疏模型在 `sfm/set`。无配准结果也保留诊断。

| 工具 | 每组上限 | 输出和限制 |
|---|---:|---|
| match | 12 | SIFT 双图匹配、平面单应内点与画面覆盖。不同立面、视差很大的照片可能漏检 |
| sfm | 12 | PyCOLMAP CPU 稀疏重建，自估内参 |
| depth | 8 | DA3 Small 相对深度、相机内参。单独结果没有米制尺度 |
| hybrid | 8 | DA3 内参约束 PyCOLMAP。重投影、焦距、长轨迹、配准率与夹角联合检查 |
| plane | 12 | 指定立面控制点，透视校正测量与边缘峰值。无需视觉环境 |

大组顺序切块，相邻块共用两帧。连拍请按时间整理。每个 GPU 工具完成即退出，计算失败或超时不产生合格记录。现有阈值是保守的工程初值，不能视为测绘精度。

单图可选字段 `anchors` 和 `survey` 都是点列表。点用 `{"id":"P1","xyz":[东,北,高]}`，坐标为项目局部米制，海拔减 35 米才是此处的高。不要混用 GCJ-02、手机高度或纬经度。立面 anchors 还需 `"uv":[u,v]`，为纠正 EXIF 后从左上角向右下、范围 0 到 1 的归一化像素坐标。至少 4 个同平面分布的拟合点，另留一个或多个 `"check":true` 的独立点。内点和检查点最大误差分别暂限 8、15 厘米。边缘峰值只提示重复构件位置。不能用外推或一个点的重复标记充当新证据。


### 跨视角尺度与独立检查

同一实测点在每张能看到它的照片上填写同一 id、xyz 和 check，分别量取 uv。下面展示同一检查点的两条示例记录，分别放入两张照片的 anchors 数组。这里的坐标仅用于说明格式。

```json
[
  {"id":"P5","xyz":[100.62,180.52,8.12],"uv":[0.371,0.381],"check":true},
  {"id":"P5","xyz":[100.62,180.52,8.12],"uv":[0.512,0.442],"check":true}
]
```

- 只测平直墙面时用 plane，每张图至少 4 个拟合点和 1 个独立检查点。跨视角三维校准可用 sfm 或 hybrid。不能让检查点参与拟合。
- 稀疏重建先要求至少 3 张且不低于 60% 的视角配准、30 条三视角以上轨迹、三角化中位角至少 6°、平均重投影误差不超过 2 像素，焦距比在 0.35 到 2.8 之间。
- 跨视角标记至少有 4 个拟合点和 1 个检查点。每个点至少被两台已配准相机观测，同名点各轴坐标差不超过 3.5 厘米。点间至少 0.3 米，拟合范围跨度至少 2 米。每个点的最大视差角在 5° 到 145°，各视图误差不超过 3 像素。
- 用正旋转、单一正尺度和平移对齐，拟合和检查的最大残差分别限 12、18 厘米。通过后任务目录才会产生 `cloud-enu.npy`，`tool.json` 中有转换矩阵、相机和误差。仍要检查构件是否落在控制范围内，并通过多个视角复核。请按测量条件评估阈值是否足够。

## 跑一轮 Agent

在本机，照片可以直接放进 `local/photo-agent/inbox/日期或批名`。一个命令完成入库、识别、工具选择、提出修改、程序验收、视觉复核和本地候选版本。处理完退出，不监听目录。也可以单独 ingest 多批，最后不带目录运行一次 run。先用小组试运行。

```powershell
& $py -B -X utf8 -m photo_agent run local/photo-agent/inbox/第一批 --calls 12 --limit 4
& $py -B -X utf8 -m photo_agent run --target way/218454589
& $py -B -X utf8 -m photo_agent history
```

- `--calls` 限定本轮请求尝试次数，含失败和重试。没有价格预算承诺。每次回复有输出长度上限，单组最多 8 张实拍。满 4 张起单独留出一张供复核，优先留出控制点较少的视角，建模者不看这张。模型最多选择两次工具、提出两版几何，每次独立复核都看实拍、同机位改前、改后和变化图。条件不足可给出待补或无需修改。
- `--limit` 控制本轮处理组数，`--identify-limit` 控制未定位识别数，`--no-depth` 禁用 DA3。预算耗尽、接口失败后重跑相同命令，可复用已完成的结果。已处理或暂缓的同一批默认跳过。新照片、位置、量测或父版本有变化才重算。可用 `--refresh` 重新评估。收到照片只做入库时用 ingest。
- 可选 `references` 命令会从已在本机的、摘要正确且引用唯一的旧参考照片和人工归属的实拍建立本地特征索引，不下载图片。新增可靠标注后可重新构建。未定位照片先检索再验证匹配。识别出唯一楼名时要求附近站位或几何匹配支持，无可读标志时需要两张同一建筑的可靠匹配且模型也同意。高置信匹配冲突时不自动归属。旧图本身不算独立交叉证据。
- 楼内未知层、缺尺度的山坡、无连接依据的道路、来源冲突保留待核。不同楼层、不同年代或建筑修缮前后用 section 与 series 主动拆分。一次推理不会把独立报告厅放到校园实坐标中。
- 每轮 `runs/编号/report.json` 记录判断、补拍建议、调用数与错误。每项通过的修改可在 `versions/版本号/review-序号` 找到 before、after 和 delta。正交简化材质图只检几何，橙色标像素差异，坡路俯视图橙蓝分别标抬高和降低，黄线放大平移量。

### 本机视觉 API

默认 local 调用回环接口。每次 HTTP 请求单独启动一次推理子进程并回收，末尾关闭回环端口。适配 [Qwen3-VL-4B-Instruct](https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct/tree/ebb281ec70b05090aa6165b016eac8ec08e71b17) 和 [Transformers 4.57.3](https://huggingface.co/docs/transformers/v4.57.3/en/model_doc/qwen3_vl)。本项目这台 4060 Ti 已配置。另一台机器若需本地 VLM，先安装前述独立视觉环境，再在仓库根运行下列命令。安装过程需要联网，实际推理只读本地权重。权重约 8.9 GB，不能提交至仓库。

```powershell
uv pip install --python local/tri/vision/Scripts/python.exe --target local/tri/vlm-packages --only-binary :all: --no-deps transformers==4.57.3 huggingface-hub==0.36.0 tokenizers==0.22.1 packaging regex tqdm colorama
& local/tri/vision/Scripts/python.exe -I -c "import sys; sys.path.insert(0, 'local/tri/vlm-packages'); from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-VL-4B-Instruct', revision='ebb281ec70b05090aa6165b016eac8ec08e71b17', local_dir='local/tri/qwen3-vl-4b', allow_patterns=['*.json','*.txt','*.safetensors'])"
```

### 外部多模态 API

无需安装本机 Qwen。用环境变量指定你有权使用的端点和模型 ID。密钥设在私有环境里，禁止放进清单或命令参数。程序不读取登录凭据、不会提交照片原件。**使用第三方服务前先检查画面、文字、表格与场所权限。** 已授权照片的缩略图、备注、相关采集表、现有几何摘要、局部坐标或模型检查图可能发送至所选端点。原片路径、原始 EXIF、相机 GPS 和作者字段不随请求发送。远端服务的保存规则由服务商决定。

```powershell
# 先在本机设置 CAMPUS_MODEL 和 CAMPUS_API_KEY。
# 官方 Responses 端点还可以读 OPENAI_API_KEY。其他服务不会自动获得它。
& $py -B -X utf8 -m photo_agent ingest local/已核准/一批 --cleared
& $py -B -X utf8 -m photo_agent queue --share
& $py -B -X utf8 -m photo_agent run --provider responses --share --calls 6 --limit 1
# 对兼容服务另设 CAMPUS_ENDPOINT 为完整的 HTTPS /v1/chat/completions 地址。
& $py -B -X utf8 -m photo_agent run --provider chat --share --target way/218454589
```

Responses 默认 `https://api.openai.com/v1/responses`，使用严格 JSON Schema 和 store=false。chat 要求支持图文 messages 与 JSON 模式。可用 CAMPUS_REVIEW_MODEL 选同一服务下另一复核模型，未配置时由同一模型另开独立请求。外部接口仅纳入已核准的照片，需要同时满足单图授权与本次命令 --share。不会自动切换云端或下载模型。无密钥时也可入库、运行本地工具、检查版本。

## 能修改的内容

1. 建筑按模型轮廓边构建局部坐标系。支持成排窗框、柱、栏杆、雨棚、面板和已有标准矩形窗洞的调整。新窗框保留原墙体，遇到既有玻璃会暂停。resize 按节点号和原窗台高选中一个窗洞，连同窗框、玻璃、窗台和洞口边界修改。宽高倍率各限在 0.82 到 1.18，保留楼板位置和其余楼层。只对 plain、historic、studio 原型开放，设备井、楼梯窗和阳台要单独处理。自动量测需通过控制点校准和两个视角的投影一致性检查。其余尺寸仅是推定。
2. 楼内支持现有可定位楼层的桌、凳、架、隔墙、柱和栏杆。检查楼板支撑、室外越界、天井、墙体与既有家具相交。证据无法落到可信楼板时等待补充。
3. 地形 grade 校正高程，road/route 还可 align 同步修正中心线位置。至少 3 个拟合点和 1 个独立检查点，点标识相同不重复计数。相距至少 0.5 米，单次平移不超过 1.5 米、高差不超过 0.8 米。局部细分、紧支撑径向基函数平滑、邻接三角形翻转与坡变检查后，在真实网格上重采样。近水、建筑地基、球场、桥隧有冲突时暂停。
4. walkway 按 3 至 24 个有序实测点贴地生成 0.8 至 4 米宽的步道。另设至少 1 个独立点检查中心线和高程，误差不超过 15 厘米。步道需连到现有铺装，检查自交、建筑穿越、水面、桥隧、接地和坡度。通过后另存一条高程剖面。只允许受限的局部编辑。整栋拆建、新路网重规划或未定位室内保持待核。

### 从校正照片定位既有窗洞

外立面组中有两张以上建模照片各带至少 5 个 anchors 时，程序会先跑一次 plane，计入两次工具预算。建议控制点围住整扇窗，另留一张同样带控制点的照片供复核。每张照片应看得到窗四周的墙面。无需先在照片上填写窗角。

1. 程序把现有标准窗洞投回最长边 3072 像素的工作副本。投影短边需至少 48 像素。校正后寻找连续的四条边，排除离中心过远、分辨率不足和多条近似强边。两张以上合格照片中，宽、高各自的最大差暂限 6.5 厘米。尺寸变化不到 5.5% 不主动提议。
2. 同一窗框的玻璃净开口常比墙体洞口小。程序同时核对原模型的两种尺寸、竖框位置和横档距顶边距离。原有玻璃净尺寸已能解释的观测会跳过。不同视角对边界分类有冲突时不合并。只有玻璃净尺寸可量时，沿用现有框厚推定外尺寸，仍记作推定。
3. 模型可选 inspect_opening 核实最多四个疑似变化的窗洞，一次选一个。该步骤只看同尺度的局部对照图，需独立识别边界类型并引用至少两张展示过的照片。程序根据选中的视角重算，检查实际网格并回投原图。模型和程序意见不一致时暂缓。复核请求另看原图、留出图和改动前后图。
4. 在“版本对照”展开“对照原窗与校正后的照片”。左上角 MODEL 为原模型，其余 IMG 是校正后的照片局部，青色角标表示程序量到的位置。量测落在内框时看原玻璃净开口，落在墙体洞口时看原洞口。这里的阈值用于筛查，无法保证实地精度。窗洞调整始终需要人工采用。

### 用实拍检查新几何

对于有控制点的窗格、既有窗洞和面板，程序把实际生成的矩形投回校正方向后的图像，检查几何是否仍在控制范围内、标注是否一致。检查图最长边 1440 像素，投影短边至少 22 像素。单个角点的偏差上限取 4 像素和短边 7% 中较大者。还要检查沿四边法向的亮度变化，扣除周围纹理干扰。至少两个独立视角分别有三条边达到 42% 的支持比例。反光、树影、遮挡会降低这个分数，重复格栅也可能制造假匹配，仍需视觉复核。

在“版本对照”中展开“在照片上复核几何投影”。青线是模型投影，橙色虚线是模型调用时给出的量测四角。留出图如果有自己的立面控制点，可以独立检验，不向建模者反馈该图。达到自动采用条件还要求留出图和量测图的每张图至少三边达到 55%，四边平均达到 60%。如果没有独立校准的留出图，建筑改动只进入候选。

额外检查雨棚的双支座，要求两侧贴合可靠墙面，不能贴在玻璃上。局部接触检查不证明建筑具备相应的承重能力。

## 版本、复核和回退

同轮通过的修改统一写入一个候选。每版存父指针、基线摘要、照片证据、工具、审查记录、同机位图、累积几何快照与相邻路线。每项修改的 `review-序号/evidence.json` 固化当时的图号、量测、画质和校准结果。完整模型回读校验后才能登记。回退不删除历史。旧候选不能越过已更新的父版本，原始发布物不受影响。工作台的“版本对照”可查看证据图片、留出和引用标记，也列出近期未通过的隔离试建。

```powershell
& $py -B -X utf8 -m photo_agent history
& $py -B -X utf8 -m photo_agent inspect 版本号
& $py -B -X utf8 -m photo_agent export 版本号 --html --out build/候选查看
& $py -B -X utf8 -m photo_agent promote 版本号
& $py -B -X utf8 -m photo_agent switch
& $py -B -X utf8 -m photo_agent switch 已验收版本号
# 有问题的候选可单独退回，不改当前版本
& $py -B -X utf8 -m photo_agent decline 待审候选编号 "与东翼实拍的门窗数量不符"
```

默认只生成候选。选择 `run --advance` 时，整批还须有独立留出图、人工或结构化归属，建模与复核置信度都不低于 0.94，仅允许有校准的窗格、面板和小幅高程调整。通过只前移本机数据库的版本指针。该选项不会推送、覆盖 Blender 工程、改动已发布网页或写 Minecraft。导出支持完整 GLB 和可选离线漫游页面，目标目录必须是新目录。升级发布基线时用另一个 --home，旧库固定关联原版。

需要可编辑的 Blender 副本时使用 `export 版本号 --html --blend --out build/候选工程`。依赖匹配基线的 `output/campus/CSU.blend`、`verification.json` 与建模环境的 bpy。若原生工程保存在别处，用 `--blend-source 目录` 指向含这两个文件的目录。只克隆仓库时通常没有原生工程，可以先做 GLB 复核。导出会检查源文件摘要、修改的对象位置，重新打开工程，复核各场景相机数量并写入 `blend-check.json`。

整模联调用 `& $py -B -X utf8 -m unittest photo_agent.tests.campus_flow -v`。设置环境变量 CAMPUS_TEST_BLEND=1 可连同原生导出一起检查。设置 CAMPUS_TEST_REPORT 为新的目录名（例如 photo-agent-example）可在 build 下保留只含页面和合成图的演示。使用 v40、测试图案和模拟 HTTP 回答，验证批量合并、独立拒绝、回读、过期和回退。离线测试通过不等同实际建筑精度验收。


## 核验与备份

```powershell
& $py -B -X utf8 -m photo_agent audit
& $py -B -X utf8 -m photo_agent audit --full
& $py -B -X utf8 -m photo_agent backup --out local/校园实拍备份01
& $py -B -X utf8 -m photo_agent --home local/校园实拍备份01 history
```

- audit 核对 SQLite、逐楼数量、基线、工作副本、参考索引、版本文件、当前指针和父版本链。stale_candidates 是基于旧版或旧证据的候选，必须重评才能采纳。--full 还会逐个重建历史模型并核对摘要，耗时随版本数增加。
- backup 从 SQLite 一致性快照出发，把基线、去 EXIF 的照片副本、当前检索索引、版本与审核依据、已完成的判断报告和对照图复制到新目录，检查通过再交付。副本本身可直接用 --home 打开，收件箱为空。省略 --out 时在原目录旁新建一份。备份仍含隐私资料，应保存在自己控制的私有位置。
- 请自行保留相机原件、未处理批次和原生 Blender 工程。备份不含它们，也不含工具中间缓存、模型权重、Python 环境或单独的导出目录。若要防止磁盘故障，另将核验过的备份保存到独立的私有存储。Git 只保存程序和方法说明。
