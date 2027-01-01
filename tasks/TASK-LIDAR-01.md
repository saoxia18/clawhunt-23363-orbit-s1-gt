# TASK-LIDAR-01 · 制作一个可编辑的 Ø70 × 24 mm 扫地机器人雷达

## 出题方

在本交付根目录运行（`blender` 可换成可执行文件绝对路径）：

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tasks/make_starter.py -- starter.blend
```

仅向答题者发 `starter.blend` 和题目要求。生成脚本从 GT 副本移除雷达四件、父级和细节相机，清除孤立数据，不改交付 GT。已有同名文件会拒绝写入。判分脚本只需 Blender 自带模块，不读取原答案或工程的其他脚本。

## 答题者

保留起始工程中的机身、背板、世界坐标与棚拍环境。场景米制，1 BU = 1 m。以世界坐标 (0,30,88) mm 为底座中心，在 `Deck • floating finish` 上制作一组水平同轴、沿 Z 轴分层的激光雷达，放在 `ASM_LIDAR` 空对象下。该父级直接包含且只包含以下四个 Mesh，不得以实例、平面贴图、合并件、占位或已应用的倒角代替：

|对象名|结构要求|
|---|---|
|LIDAR_base|实体底座，紧贴甲板，半径 22 mm 的四个轴向采样点均应有支撑|
|LIDAR_rotating_housing|带内收腰部的旋转外罩，底面贴底座，顶面贴盖板；保留光学窗的径向空间|
|LIDAR_optical_window|连续 360° 环形玻璃，厚度 0.2–4 mm，高度 >5 mm，位于外罩上下沿之间；中腰至少不穿入外罩，间隙 <8 mm|
|LIDAR_topcap|独立顶盖，厚度 ≥1 mm，可设计装饰和刻度|

- 求值后世界坐标总包围尺寸 X/Y 各 70±0.5 mm，Z 24±0.5 mm。各件 X/Y 跨度均 >64 mm，同轴偏差每轴 <0.25 mm，接合面高差 <0.12 mm。安装点 X/Y 每轴偏差 <0.2 mm，高度差 <0.08 mm。
- 四件使用独立、可编辑的封闭网格，单件至少 32 顶点和 16 个面，开启视口和渲染；均须带未应用且有效的 Bevel，至少 2 段，求值后顶点增加。各件有节点材质。窗环全表面用直连材质输出的 Glass BSDF 或 Principled BSDF（常量 Transmission Weight ≥0.65，Metallic <0.2），IOR 1.3–1.8，粗糙度 ≤0.32。
- 新建正交近景相机 `CAM_04_Detail`，完整框入四件，四周留出 1% 以上，组件宽度占画幅 36%–94%。让四件同时可见，96×60 采样网格中各至少 12 条首命中射线。使用 Cycles，输出原始 RGB PNG，不调色、不拼贴。保持场景 3840×2400、100%。提交 `submission.blend` 和 `renders/detail.png`。

## 验收

```sh
blender -b --factory-startup --disable-autoexec submission.blend --python-exit-code 1 -P tasks/verify_lidar.py -- --render renders/detail.png --report score.json
```

13 项全部通过才合格，正常退出码 0，失败 1。硬性前置项失败时可提前停止。除结构和尺寸检查外，判分器在窗带中间沿 48 个方位检查厚度与外罩净空，检查表面节点、甲板支承和取景，解码图片并从提交工程重新渲染一张临时 480×300 参考图。按 96×60 格聚合线性 RGB，平均绝对误差须 <0.065，相关系数 >0.91。像素检查用于拦截空图或错图，不证明作者身份。仅在可信隔离环境运行提交文件。

出题方可另运行 `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tasks/run_mutations.py`，检查删除窗环、缩窄外罩、移除倒角、抬高顶盖、假玻璃、解除父级、整体悬空、错相机及错图九类反例。
