# Orbit S1 / 23363 · 扫拖一体机与充电座

直接打开 `delivery/Orbit-S1.blend`。实际制作和复测版本 **Blender 5.3.1**，Cycles，米制，显示毫米。主机外径 340 mm，顶面 88 mm，雷达顶面 112 mm；前方为 −Y，地面 Z=0。全静态，无动画、骨架/Rig、Simulation、Geometry Nodes 或运行时插件依赖。模型不需要 DSH。没有外部模型、图片、HDRI、字体或链接库；材质节点、灯光与程序纹理均在工程内，无需另行 Pack。

## 如何编辑

- `ROBOT_ROOT` 和 `DOCK_ROOT` 分开移动。10 个集合按功能分组；300 个实体 Mesh 和 50 个实体 Curve 对象（不含棚拍地面及布尔工具），17 种材质。零件保持局部坐标、父级和修改器，不靠物理约束或驱动器。视口默认关闭叠加，右上角 Overlays 可恢复辅助显示（以当前键位为准）。
- 02 集合为负体积工具，默认不绘制；在 Outliner 打开对应眼睛可调整轮槽、滚刷口、脚轮窝、双层盒舱及格栅孔。12 个布尔、6 个阵列、14 个镜像，以及 300 个倒角、300 个加权法线保留在栈上。不要直接删除刀具。可调阵列节距、轮胎块、扣件、罩壳截面、曲线手柄和材质节点。代码中的尺寸以 mm 写入，生成时换算至 m。
- 底盘按 16–48 mm、隔振层 48–50 mm、上壳 50–84 mm、甲板 84–88 mm 分层。侧围为同心环，传感器与触片顺弧贴合。透明窗在缩颈外罩的上下肩之间；外圈、顶盖刻线通过原生多材质面分区制作。服务舱内从下至上为水箱、尘盒、法兰与开孔盖。要看内部可从 Outliner 单独选择零件，用小键盘 `/` 局部查看。
- 双轮带独立胎块、支臂、轴承与销；主刷是六条 V 形螺旋胶翼与两侧承座；边刷分三组共 45 根原生曲线。拖盘有背板、织物及放射面层。充电座分底板、软垫、导轨、立板、双接触组件与带出线套和插头的曲线电源线。主机与座为分开展示，不是实际靠站姿态。

## 查看与复现

`index.html` 为离线图册。四张 3840×2400 正式 PNG 在 `renders/`，24 张 900×720 检查图在 `inspection/`。主图直接使用保存的相机。顶面、底面和雷达单体摄影仅排除独立充电座；仰拍另外移除棚拍地面。环绕和总俯视保留两套装配；没有针对相机移动或删除实体部件。各视角切换仅影响渲染进程，不写回工程。

以下命令在本目录的**工作副本**执行，`blender` 可替换为绝对路径。构建和出图会覆盖对应产物。建议先运行第一条只读检查，重建时请不要使用 Python `-O`。不需要联网或额外 Python 包。

```sh
python3 source/check_delivery.py
# 仅在临时目录从零构建、重开并比较，不替换交付工程
python3 source/clean_rebuild.py blender
# 完整重做
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P source/build_scene.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P source/verify_scene.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P source/render_scene.py -- final
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P source/render_scene.py -- inspection
blender -b --factory-startup --disable-autoexec delivery/Orbit-S1.blend --python-exit-code 1 -P tasks/verify_lidar.py -- --render renders/detail.png --report evidence/task_lidar_qc.json
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tasks/run_mutations.py
python3 source/clean_rebuild.py blender
python3 source/check_delivery.py
```

正式图为 Cycles 32 采样并降噪，检查图为 6 采样；脚本优先使用 Metal，无可用设备时使用 CPU。其他设备上噪声和耗时会不同。`evidence` 的 JPG 只作浏览，原始 PNG 和 JSON 才是核验依据。独立拆题见 `tasks/TASK-LIDAR-01.md`，附起始文件生成、判分、反例脚本。

## 检查与限制

- `scene.json`：重开文件，对求值网格做流形、面方向一致性和正体积检查，所有实体包括曲线求值后做包围盒筛选、顶点到表面距离、法向与射线奇偶检查，以及按对象的接触图。地面不参与连通。近邻阈值 0.08 mm，报告采样深度超过 0.03 mm 的穿入；额外检查支承点、主要接地对象、阵列间距及镜像跨中线情况。
- `final.json`、`inspection.json`：记录实际使用的 blend 摘要、机位、分辨率和逐图摘要。`rebuild.json` 在仅复制构建及检查代码的临时目录复测，比较世界空间求值几何摘要（坐标至 0.001 mm、三角索引、对象名），不要求 Blender 序列化字节相同。
- 仅作静态产品和出题 GT。功能模块为展示级结构，不含真实电路、流路、传动或实际充电功能。接触图按对象而非每个孤岛计算，有限采样不能证明任意精度零交叠或修改后全行程无干涉。外观与结构判断限本组视角；自动判分不代替独立工艺审查。

来源、使用与授权范围见 `LICENSE_SOURCES.md`。
