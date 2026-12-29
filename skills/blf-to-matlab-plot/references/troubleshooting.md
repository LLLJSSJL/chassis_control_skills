# 常见症状

| 现象 | 先检查和处理 |
|---|---|
| 5001、批处理启动失败、日志为空 | 查 release 专用 exe、同一账号、启动日志及启动器退出码。R2023b 使用已验证的进程级环境。见 [R2023b 指南](R2023b.md)。 |
| 列数或列名不匹配、导入全 NaN | 输出实际表头。核对分隔符、引号、空列和列别名。优先 preserve 加唯一映射，确认错误点是字段匹配还是数值解析。 |
| R2020b 找不到 blfread 或通道为空 | 检查 Vehicle Network Toolbox 与许可，复核 BLF 实际通道、DBC、标准/扩展帧及有效位过滤。从原 BLF 补齐缺列时记录匹配规则；原始文件没有信号时保留缺失。 |
| 工作区找不到变量或参数值不生效 | 看模型 InitFcn、Data Dictionary、Model Workspace 和 which -all。优先 SimulationInput；回调或 Model Workspace 覆盖时用项目对应作用域。 |
| From Workspace 到末尾报外插错误 | 实际查看所有输入的首末时刻、StopTime、Interpolate 和 Output after final data value。离线回放优先缩短到共同覆盖窗口。确需多运行一拍时按物理含义配置保持/停止，或在明示的合成测试中填充明确尾样本。 |
| 输入被误平滑，峰值与相位改变 | 核对源时间清洗、timeseries 方法及 From Workspace 插值设置。模拟 CAN 用因果 ZOH；用于连续测量时由任务决定插值方式。检查模型实际采样时间而非只看 Ts 变量。 |
| 同名模型或函数读错、模型出现未保存修改 | 用 FileName 与 which -all 验证来源。试验用路径明确的副本或 SimulationInput，保留现有编辑。 |
| 修改 MATLAB Function 后端口宽度或类型推断失败 | 按首个诊断检查参数 Scope、外部输入/输出数量、标量向量、变量尺寸、single/boolean/uint16 等。明确每个分支赋值且类型一致；先做模型 update 或隔离 harness，再跑完整任务。 |
| 无法加载旧 MEX、编译器不匹配 | 检查 mexext、架构、依赖 DLL、对应 MATLAB release 和项目要求的编译器。旧 MEX 先用正确版本重建副本。如有 C2000 名义构建任务按工程工具链检查，普通回放优先用正常模式与独立 harness。 |
| 没有 logsout 或指定通道重复 | 确认 SignalLogging、日志对象名称、端口和 DataLoggingName 唯一。查看 getElementNames 和 Values 类型；有效位和状态应与数值一起导出。 |
| 图不显示或缺中文 | figure Visible='off' 后 drawnow 与 exportgraphics，使用本机已有字体。保存可编辑 FIG 及 PNG/PDF 后检查独立文件和图的轴范围。 |
| 一次仿真影响下一个案例 | 检查 persistent、初值、Fast Restart、仿真 callbacks 和上一次修改的参数。先关闭实验自身的 Fast Restart 或重置状态，再验证未修改的工况可复现。 |
