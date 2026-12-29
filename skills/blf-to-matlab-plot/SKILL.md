---
name: blf-to-matlab-plot
description: 用 MATLAB R2020b 或 R2023b 在 Windows 上读取 CAN BLF，按 DBC 解码扭矩、转速、轮速等信号，保留原始时间戳，导出 CSV、PNG、PDF 和 FIG。用于 BLF 报文分析、CSV 曲线对比及按需进行的 Simulink 离线回放。
---

# 从 BLF 到 MATLAB 绘图

默认直接用 MATLAB 出图。BLF 读写与 DBC 解码需要 Vehicle Network Toolbox。已有解码 CSV 时可以只用 MATLAB。仅当任务要求模型回放或仿真对比时才加载 Simulink。

## BLF 直接出图

1. 确认文件、目标物理量、时间段和单位。优先根据记录配置、工程内 DBC 和已验证的解码脚本定位通道、消息与信号。用 `blfinfo` 核对通道，用 `messageInfo` 核对帧 ID、扩展标志、位定义和单位。若缺少可信定义，先列出已确认的通道、ID、帧数和周期，向使用者索取缺少的 DBC 或位定义。不得凭信号名猜比例。
2. 读 [BLF 解码与直接绘图](references/blf-plot.md)，将本目录的 `scripts` 加入 MATLAB 路径，按实际定义编写可复跑入口，调用 [ms_blf_plot](scripts/ms_blf_plot.m)。每次使用新输出目录。示例值只适用于合成日志。
3. 保留各帧原始时间。离散报文默认使用阶梯图。核对缩放、偏置、方向、有效位、异常间隔和重复时间戳。跨单位信号分图。保护原始数据，明确区分实测、估计和仿真结果。
4. 用原始字节独立复算首帧和至少一个变化点。检查 `frames.csv`、`frame_stats.csv` 和图像，报告通道、信号、样本数、时间范围、单位、缺帧或有效位限制，以及 PNG、PDF、FIG 路径。

没有日志时，可在可写工作目录用 `ms_blf_demo(pwd)` 检查完整链路。它生成合成 BLF 与 DBC，无需 CAN 硬件或 Simulink。

## 其他输入和可选功能

- **已经解码的 CSV**　按 [独立绘图示例](references/workflow.md#独立绘图) 整理长表。若数据已经是物理量，避免重复换算。

- **BLF 或 CSV 驱动 SLX**　读 [回放与接线](references/replay.md)。用 `ms_blf_csv`、`ms_import_csv`、`ms_wire_copy` 和 `ms_replay`，支持现有 From Workspace、普通顶层 Inport、指定内部端口和按端口取输出。复杂接口按模型写适配器。
- **批量仿真与独立出图**　见 [脚本契约与示例](references/workflow.md)，复用 `ms_run_cases` 和 `ms_plot_runs`。
- **启动与版本**　优先按用户指定和模型保存版本选择。默认离线 R2020b，要求较新版本的工程按依赖选择。用完整 exe 路径，非默认安装位置传 `-MatlabExe`。在进程内验证 release。参见 [R2020b](references/R2020b.md)、[R2023b](references/R2023b.md) 和 [故障定位](references/troubleshooting.md)。

## 仅用于模型回放

1. 核对模型回调、初始化路径、数据字典、MEX 和引用模型。优先在独立后台进程用 SimulationInput 注入，结构调整在新命名副本内完成。区分回放、实物任务和固件编译。已有会话及未保存编辑遵照用户授权处理。
2. 先检查工程内 DBC、记录工具配置、接收逻辑和已验证的脚本。核对原始帧、单位、比例、符号、方向、有效位和时钟。存在关键歧义时，列出已查证的候选及最少缺项，继续可以独立完成的工作。
3. 每次使用新结果目录。项目输出留在工程，临时缓存和启动日志遵循用户存储偏好。用户只给模型和报文时，依据需求自行生成可复跑的工程入口，避免要求用户手工导出 CSV、填写配置或连线。
4. 用首末样本、实际执行周期、支路连线、独立复算或已知响应验收。检查 status.log、退出码、CSV/MAT 及实际图像。报告采用的信号、时间区间、采样、图和限制。区分实测、仿真真值、估计与诊断数据。估计器间比较用差值或 RMSD，保留真实时间关系。

Simulink 自检用 `ms_run_job(newRunDir,'2020b',@ms_smoke)` 或将版本参数换成 `'2023b'`。真实回放另核对目标模型的输入和输出。
