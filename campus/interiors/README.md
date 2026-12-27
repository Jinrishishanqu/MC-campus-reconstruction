# 按楼层组织室内

主楼继续使用原始要素编号。房间、楼板、楼梯、吊顶和可复用家具保留独立网格。每个楼层构件含有 `role=inside`、`parent_osm`、`storey`、`part` 和 `ceiling`。地下层从 −1 开始，地面层为 1。构建后运行 [verify.py](../verify.py)，同目录生成 `interiors.json`，包含来源编号、建模依据、楼层、家具数及节点序号。节点序号只对应摘要相同的 GLB。

## 查阅与编辑

1. 在 Blender 中展开室内和家具两个集合。选中主楼后，按其 osm 属性寻找对应的 parent_osm。按 storey 选择楼层。单独检查平面时隐藏 ceiling 标记和建筑外壳，保留这一层的楼板与扶手。
2. 立面和室内以同一套局部坐标和室外基准生成。构件内坐标从地坪向上计算，网格和家具沿不同路径施加一次基座偏移。用 [core.py](core.py) 的 room、item 和 shift 组合。开口从墙片剖面切出，勿用黑色贴片封住通道。
3. 在 [cameras.py](cameras.py) 添加局部相机。剖面只在渲染时临时隐藏其他物件。地面走入视角只有在渲染时添加辅助照明，灯具几何和发光面保留在模型里。多次输出不会在场景中留下临时灯具。
4. 在 [audit.py](audit.py) 增补几何断言。除了计算席位，还要检查家具实例是否踩到本层楼板、楼梯上方是否误铺楼板。当前测试用中心点检查落地和头顶空间，不能证明整座建筑无相交。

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
