# BLF 解码与直接绘图

## 先跑合成样例

在 MATLAB 中进入含本 Skill 的 `SKILL.md` 的文件夹，运行以下命令。示例在当前目录新建一个随机命名的子目录。安装目录只读时，把传给 `ms_blf_demo` 的 `pwd` 换成可写工作目录。

```matlab
addpath(fullfile(pwd,'scripts'));
demoDir = ms_blf_demo(pwd);
disp(fullfile(demoDir,'plots'))
```

脚本生成 10 帧合成 CAN 数据和一份小型 DBC。预期通道 1、标准帧 256、0 至 0.11 秒，最大间隔 0.02 秒。首字节按 `0.5 × 原始值 − 50` 解码，得到峰值 17.5 N·m、谷值 −10 N·m。看到 `BLF_PLOT_OK` 后，打开 `plots/torque.png` 核对曲线。实际报文按下节重新确定通道和定义。

## 选定通道和信号

先设定日志路径 `blfFile`、数据库路径 `dbcFile` 和目录 `workDir`。查看 `info = blfinfo(blfFile)` 的 `info.ChannelList`，根据采集配置选定 `channel`。再用 `db = canDatabase(dbcFile)` 和 `messageInfo(db,messageName)` 核实消息。检查同一 ID 在不同通道、车型和标准帧或扩展帧中的含义。

下面的代码可以在运行合成样例后直接执行。实际使用时按已核对的定义替换文件、消息、信号和单位。

```matlab
blfFile = fullfile(demoDir,'demo.blf');
dbcFile = fullfile(demoDir,'demo.dbc');
workDir = demoDir;
channel = 1;
sel = struct();
sel.Message = 'DriveStatus';
sel.Signals = {'Torque'};
sel.Columns = {'Torque_Nm'};
p = struct();
p.Signals = {'Torque_Nm'};
p.Labels = {'Drive torque'};
p.Unit = 'Torque (N m)';
p.File = 'drive_torque';
p.Mode = 'stairs';
p.Window = [0.01 0.10];
outDir = tempname(workDir);
[frames,report] = ms_blf_plot(blfFile,channel,dbcFile,sel,p,outDir);
disp(outDir)
```

- 一次调用对应一个通道和一份 DBC。多条消息使用 `sel(k)`，每个消息名只写一次。若不同消息带有同名信号，在 `Columns` 里为每列设置唯一的 MATLAB 变量名。后续 `p.Signals` 使用别名。
- 一张图对应一个 `p(k)`。每条曲线都要有图例，且共用同一单位。文件基名用字母开头的英文标识符，不带路径和扩展名。可省略 `Mode` 与 `Window`，默认完整时段和阶梯曲线。窗口使用 BLF 原始秒时间，改变视图时保留完整 CSV。
- 若同一帧含有效位，将该字段也列入 `sel.Signals`，再设 `p.ValidColumn` 与 `p.ValidValue`。此条件会筛选这张图的全部曲线。保留原始 CSV 中的无效数据用于排查。跨帧有效位、超时和复用信号需要按协议处理。
- 不同报文的未出现列在 CSV 中留空。画图只选对应信号有值的原始行，没有按固定周期补帧。阶梯图会跨越相邻样本的空档，出现长时间丢帧时分段绘制并标明缺失区间，避免误读为恒定测量。

## 结果复核

在 `frame_stats.csv` 检查各消息的帧数、拒收数、首末时刻、间隔中位数及最大间隔。对照 `frames.csv` 中的原始时间和 CAN ID。用原始载荷复核 DBC 对应的字节序、有符号位、比例和偏置。图像包括 300 dpi PNG、矢量 PDF 和 MATLAB 可编辑 FIG。仅当需要模型输入时再参考 [回放与接线](replay.md)。
