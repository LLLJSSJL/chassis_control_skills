# 共用的 MATLAB 工作流

BLF 解码、模型接线及顶层 Inport 注入见 [回放与接线](replay.md)。

## 独立绘图

以下示例使用合成数据，只需要 MATLAB。在 MATLAB 中将当前目录设为本 Skill 的目录，即含有 `SKILL.md` 和 `scripts` 的文件夹。在有写入权限的工作目录中保存结果。若安装目录只读，先把 `tempname(pwd)` 的参数改为可写工作目录。

```matlab
addpath(fullfile(pwd,'scripts'));
outDir = tempname(pwd);
mkdir(outDir);
t = (0:0.01:2)';
a = table(repmat("demo",numel(t),1),repmat("torque",numel(t),1), ...
    t, 20*sin(2*pi*t), 'VariableNames',{'Case','Signal','Time_s','Value'});
ms_plot_runs(a,{'Torque'},'Torque (N m)',fullfile(outDir,'example'),[],'line');
disp(outDir)
```

真实数据整理为四列长表。每个 `Case` 和 `Signal` 组合对应一条曲线，`Time_s` 是递增的秒时间戳，`Value` 是有限数值。按各组合首次出现的顺序传入图例。每张图使用同一物理单位。输出基名用字符向量，不含扩展名。离散量传入 `'stairs'`，连续量用 `'line'`。已有同名文件时换用新基名。

## 合成仿真自检

需要 MATLAB 和 Simulink。将本 Skill 的 `scripts` 加入路径后，在可写目录的独立会话运行以下命令。R2023b 请把版本参数换成 `'2023b'`。

```matlab
newRunDir = tempname(pwd);
ms_run_job(newRunDir,'2020b',@ms_smoke);
disp(newRunDir)
```

查看 `status.log` 中的 PASS、`results/stats.csv` 的两行统计以及 `sweep.png`、`sweep.pdf` 和 `sweep.fig`。自检会在新目录中创建合成 CSV 和模型。

## 启动脚本

PowerShell 中用带绝对路径的落盘 .m 入口，把参数写在入口或实验配置脚本中。空格路径用变量传递。结果目录应新建，启动日志父目录需已存在。

    & $launcher -Release 2023b -EntryScript $entryFile -LogFile $logFile -WorkingDirectory $projectDir

入口示例。工具目录是 skill 安装目录下的 scripts。工程初始化若写工作区应单独审阅并保留必要变量。

    addpath(skillScripts);
    ms_run_job(newRunDir,'2023b',@runExperiment);

runExperiment 是接受 outDir 的工程函数。换到 R2020b 时同步更改预期版本与启动器参数。合成验证可将 @runExperiment 换成 @ms_smoke。出现 FAIL 时看 status.log 和仿真错误文件。成功后核对产物。状态只有 START 时先判断任务是仍在执行、被中断还是进程异常退出。

## 导入与同步

    spec(1) = struct('Name','Tm_in','Column','MCU_Torque','Scale',1,'Offset',0,'Group','motor');
    spec(2) = struct('Name','wm_in','Column','MCU_MotorSpeed','Scale',pi/30,'Offset',0,'Group','motor');
    [inputs, meta, raw] = ms_import_csv(csvFile,'Hardware Time',1,0.001,spec);

例中 Hardware Time 单位为秒。毫秒用 1e-3。函数保留 CSV 原始表头，先找精确名称，再找唯一 .Suffix 或 /Suffix；按配置读取数值列，空白保持缺失。Group 非空时仅取该组同一行全部有效的报文。可在每个 spec 增加 ValidColumn 和 ValidValue；无需校验的列用空 ValidColumn。同一时间戳按有效的最后一行处理。输入先验证时间单调。遇跨总线多时钟、计数器回绕或时间倒序，先处理来源和时钟定义。

CSV 使用 UTF-8、逗号分隔、第一行单行表头。原始表头按列位置映射，因为部分 R2020b 环境中即使设置 preserve，检测出的字段仍可能被改名。带额外描述行或其他编码的日志应先按来源有记录地转换。

meta.native 保留每个信号的原生时间、值和源行。meta.sourceRows、ageSeconds、fresh 描述网格复用，fresh 表示相邻网格引用行变化，无法提供网格间漏掉的帧数。首个共同可用时刻为仿真零点，StopTime 为各输入共同覆盖下的最后一个网格点。轮速换算前查 DBC，若两轮均为 km/h，则两轮均值除以 3.6R 获得 rad/s。只在对比需求允许时将参考数据因果保持到某条曲线的时刻，计算差值时裁剪共同区间并剔除有效位为零的帧。

## 扫参、导出及绘图

    cases(1) = struct('Name','nominal','Variables',inputs,'StopTime',meta.stopSeconds);
    cases(2) = cases(1);
    cases(2).Name = 'stiffer plant';
    cases(2).Variables.Kplant = 15000;
    [wave,stat] = ms_run_cases(modelFile,cases,{'Ths'},fullfile(outDir,'results'),'2023b');
    ms_plot_runs(wave,{'Nominal','Stiffer plant'},'Half-shaft torque (N m)',fullfile(outDir,'torque'));

Kplant 是示例，必须核对原模型变量作用域与名称。SimulationInput 的默认全局覆盖不会替换同名 Model Workspace 变量。需要时，在工程适配器中显式传递 Workspace。启用明确、唯一的 logsout 名称。ms_run_cases 读取数值或逻辑标量 timeseries，多个工况或通道都可独立记录时间。总线、向量及枚举需先选元素、明确有效位，或按项目扩展记录方式。

输出包含 results.mat、waveforms.csv、stats.csv。处理统计前确认输出 Last_s 与预期终点、MedianDt_s 和样本数。模型中用于强制停止的逻辑可能导致仿真提前返回，按实验目的判定。参数失配试验应在被观测对象与观测器使用独立参数变量，保留各案仿真参考量。先串行建立可复现基线。需要并行时再预检 Parallel Computing Toolbox、并行许可、模型回调、MEX 与项目 worker 路径。

要把 Simulink 缓存和生成代码也放置到实验目录时，由工程入口临时设置 Simulink.fileGenControl 的 CacheFolder、CodeGenFolder，并在同一会话恢复原配置。后台日志的控制台版本可能因终端编码而乱码，读取 MATLAB -logfile 输出或 status.log 原文件核查。

ms_plot_runs 输出 300 dpi PNG、矢量 PDF、可编辑 FIG。传入共同绘图单位与明确的图例，默认阶梯曲线。连续状态可传 mode='line'。用 window=[t0,t1] 输出关键片段。原始时间戳保持不变。图例明示仿真估计、实车 CAN 观测器、诊断信号和实测，分窗标出变扭和谐振段。

[SimulationInput.setVariable](https://www.mathworks.com/help/simulink/slref/simulink.simulationinput.setvariable.html) · [From Workspace](https://www.mathworks.com/help/simulink/slref/fromworkspace.html)
