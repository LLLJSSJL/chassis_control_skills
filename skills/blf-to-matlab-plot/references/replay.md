# 从用户的报文到模型输出

## 找到正确的信号

以输入文件的实际位置和所属工程为起点，检查相邻的 DB、CAN、Database 目录、记录工具通道配置、初始化 .m、现有导入脚本、SLX 内 CAN 解包和转换块。可用 `rg --files` 限定 .dbc、.arxml、.ini 和 .m。按用户要求的物理量反向追踪模型输入和输出，查符号、坐标、采样周期、位宽和类型。不同 DBC 可能用相同 ID 表示不同信号。

1. 用 `info=blfinfo(blfFile)`、`disp(info.ChannelList)` 确定通道。用 `b=blfread(blfFile,channel)` 和 `groupsummary(b(:,{'ID','Extended','Length'}),{'ID','Extended','Length'})` 核对帧型及计数。大文件先按已知 ID 过滤。
2. `db=canDatabase(dbcFile)`、`messageInfo(db,messageName)` 查定义。对照原始字节手算首帧、极值和曲线中的跳变，核对缩放与偏移。按定义处理复用位、枚举、无效码、超时和方向。只有 BLF 且找不到可信解码时，先给通道、ID、长度、周期和缺失定义，询问配套 DBC 或所需信号的位定义。已知可靠字节公式可自行生成同结构 CSV。
3. 读取 SLX 的保存版本、回调和依赖后，用独立进程 `load_system(modelFile)`。用 `find_system(m,'BlockType','FromWorkspace')` 查 VariableName、Interpolate、SampleTime 和末值策略，用 `find_system(m,'SearchDepth',1,'BlockType','Inport')` 查 Port。看 `get_param(block,'PortConnectivity')`、`get_param(block,'PortHandles')`、MATLAB Function 签名与实际连线。核对 `get_param(m,'FixedStep')`、起止时间、已有日志、触发任务和参数作用域。定位原始量与目标之间的换算，防止重复转换。模型含引用或掩码时确认实际作用层级，再选测试点。

## 生成每个工程自己的入口

由助手创建和运行 MATLAB 入口。以下是配置格式，字段值按实际数据和模型替换。使用绝对文件路径以及全新的结果目录。在独立进程中把工程依赖与技能 scripts 加入搜索路径。先读初始化脚本，确认写入的变量。必要时使用本次独立的 `Simulink.fileGenControl` 缓存与代码目录。

    addpath(skillScripts)
    cfg.Release = '2020b';
    cfg.Model = modelFile;
    cfg.CopyName = 'ReplayCheck';
    cfg.BLF = blfFile;
    cfg.Channel = channel;
    cfg.DBC = dbcFile;
    cfg.Messages(1).Message = 'DriveStatus';
    cfg.Messages(1).Signals = {'Speed','Torque','Valid'};
    cfg.TimeColumn = 'Time_s';
    cfg.SecondsPerUnit = 1;
    cfg.Step = 0.001;
    cfg.Signals = struct('Name',{'omega','torque'}, ...
        'Column',{'Speed','Torque'},'Scale',{pi/30,1},'Offset',0, ...
        'Group','drive','ValidColumn','Valid','ValidValue',1);
    cfg.Inputs = struct('Block','Drive/Estimator','Port',{1,2}, ...
        'Variable',{'omega','torque'},'Step',cfg.Step);
    cfg.Outputs = struct('Block','Drive/Estimator','Port',1, ...
        'Name','LoadEstimate','Step',0.01);
    cfg.Plots.Signals = {'LoadEstimate'};
    cfg.Plots.Labels = {'Estimated load torque'};
    cfg.Plots.Unit = 'Torque (N m)';
    cfg.Plots.File = 'load_torque';
    cfg.Plots.Mode = 'stairs';
    cfg.Plots.Window = [];
    ms_run_job(newRunDir,cfg.Release,@(d)ms_replay(cfg,d));

- **报文与 CSV**　`ms_blf_csv` 用 Vehicle Network Toolbox 和一个匹配的 DBC，筛选通道、ID、扩展标志和帧长，排除错误帧和远程帧。每条消息一个配置项。不同消息的同名字段用 `cfg.Messages(k).Columns` 逐列起不同别名。frames.csv 保留原始秒时刻和稀疏值，frame_stats.csv 记录帧数和最大间隔。多通道、多 DBC 按来源分别解码，核实共同时间基准后再合并。输入已有 CSV 时省去 BLF、Channel、DBC、Messages，设置 `cfg.CSV` 和真实时间列及单位。
- **时间与质量**　同组信号按同一有效行取值，异步帧分组。区分帧有效位与可用龄期。`cfg.ClockHz` 默认 1e6，按需要设为 1e9 处理纳秒相对时间。用可精确表示的整数时钟，避免大绝对时刻超过 flintmax。限于共同时间窗，起点归零，因果 ZOH，同一时刻取最后有效行。检查 `meta.native`、`meta.ageSeconds`、`meta.fresh`、`meta.sourceRows`。若有效位有清除、禁止保持或超时要求，在适配器内按实际来源传有效位、分段或拒绝超龄行。`fresh` 只表示来源行改变。
- **衍生量和参数**　可设 `cfg.Adapt=@prepareInputs`。用工程函数 `function vars=prepareInputs(vars,meta,outDir)` 计算轮速均值、换算、复位脉冲、类型转换和参数。返回含新变量的结构体。派生信号用 `setinterpmethod(timeseries(values,meta.time),'zoh')`。各路输入名与模型作用域匹配。按任务导出对齐表。
- **接线选择**　已有正确 From Workspace 时直接映射同名变量，`cfg.Inputs=[]`。普通根 Inport 也用 `cfg.Inputs=[]`，另设 `cfg.RootInputs=struct('Block',{'Speed','Torque'},'Variable',{'omega','torque'})`，按 Port 编号列出全部顶层输入，由 Dataset 注入。内部端口按上例接线，Block 用相对路径，Port 从 1 起，必要时指定 Position。`ms_wire_copy` 只替换目标支路，检查原有其他分支，按端口开启日志。悬空输出补 Terminator。副本设为零起点和共同停止时刻。保存新名称前查回调中的模型名依赖、相对路径和数据字典。
- **输出与绘图**　输出为标量数值或逻辑 timeseries。Step 指零相位固定周期，校验首点、全部间隔及末点。异步、触发、变步长或有相位的信号省略该字段，另按实际规则验收。多张图用 `cfg.Plots(k)`，按 Signals 排列图例，同轴统一单位。总线、向量、枚举、引用模型、硬件触发及连续输入需要按接口选元素、构造类型匹配的 Dataset、设置采样或搭建隔离测试模型。记录实际覆盖层级。

## 验收和复跑

`[wave,stats,meta]=ms_replay(cfg,d)` 可在自定义任务函数里调用，随后增加逐点断言。对新增输入源 `Replay_变量名`（重名时查实际块名）记录 Outport 1，核对其时间和值与导入序列，至少对一条输出用独立计算或已知响应验证。检查原 SLX 的哈希。用两版对照时分开缓存、模型副本与输出目录，对齐时间列后逐点比较。

`inputs.mat` 保存可导入的变量，`timing.mat` 保留对齐依据。`results` 目录含 results.mat、waveforms.csv、stats.csv。常规 From Workspace 回放可在干净工作区加载 inputs.mat 后打开同目录副本复跑。顶层 Dataset、回调及额外初始化按项目入口复跑。若需要避开保存模型副本，可按 [工作流](workflow.md) 直接调用已有接口。
