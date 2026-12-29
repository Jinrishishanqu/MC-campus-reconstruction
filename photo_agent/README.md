# 实拍增量建模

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

一批可为一个目录或单张照片。目录名、文件名可用完整楼名、采集编号或 `XX-TA_楼层_编号.jpg`。相机定位给出附近候选，不自动落到最近一栋。可用 `assign 照片编号 way/218454589 exterior --section 南立面` 修正，室内用 `interior --section 2`，路段用 `road`，地形用 `terrain`。支持 `ingest 目录 --target way/218454589 --area exterior --section 南立面 --series 修缮后`。同一拍摄时期或结构状态用相同 series，改造前后分开。独立研究房间不得推测楼层。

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

用 `& $py -B -X utf8 -m unittest discover -s photo_agent/tests -v` 运行离线测试。不要把私有库或照片清单放进 Git。


## 直接复核工具

```powershell
& $py -B -X utf8 -m photo_agent doctor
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
