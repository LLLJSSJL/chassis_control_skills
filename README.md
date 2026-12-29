# 底盘控制研究 Skills

两套可单独使用的 Agent Skill。查文献时用合工大图书馆，处理 CAN 记录时用 MATLAB。每个目录都有自己的 `SKILL.md`，只需复制你用得到的目录。

**[下载完整 ZIP](https://github.com/LLLJSSJL/chassis_control_skills/archive/refs/heads/main.zip)** · [合工大查文献](skills/hfut-library/SKILL.md) · [BLF 到 MATLAB 画图](skills/blf-to-matlab-plot/SKILL.md) · [试跑合成报文](skills/blf-to-matlab-plot/references/blf-plot.md)

| 要做的事 | 选择这个目录 | 使用条件 |
| --- | --- | --- |
| 在 IEEE Xplore、ScienceDirect、知网检索文献，核对 DOI、摘要和可下载的全文 | [`skills/hfut-library`](skills/hfut-library) | 本人的合工大访问权限，以及支持后台网页操作的 Agent |
| 按 DBC 解码 BLF，保留报文时间戳，导出 CSV、PNG、PDF 和 FIG | [`skills/blf-to-matlab-plot`](skills/blf-to-matlab-plot) | Windows、MATLAB R2020b 或 R2023b，解码 BLF 需要 Vehicle Network Toolbox |

## 下载后怎么用

1. 解压 ZIP，保留各个 Skill 内部的目录结构。
2. 在能读取本地文件的 Agent 中打开解压目录，复制下面对应的请求。若在其他工作目录中使用，将示例里的相对路径换成解压后的完整路径。
3. 希望 Codex 在其他项目也能识别时，可将所需的整个 Skill 文件夹复制到 `$HOME/.agents/skills/`。若只想在某个项目使用，复制到该项目的 `.agents/skills/`。已有同名 Skill 时先比较差异，保留原版。详见 [Codex Skills 文档](https://developers.openai.com/codex/skills/)。

## 示例一 · 合工大查文献

> 请读取 `skills/hfut-library/SKILL.md`。用合工大图书馆查询近五年关于电动汽车半轴扭矩观测的论文，按 DOI 去重，选出 5 篇。列出题名、来源、年份、观测器输入和验证工况，注明哪些结论只依据摘要。先不下载全文。

需要全文时，给出具体题名或 DOI。使用者在学校或数据库页面完成登录和验证。实际可读范围取决于机构订阅与个人权限。请勿将密码、验证码或带登录票据的链接粘贴到对话或仓库。

## 示例二 · BLF 到 MATLAB 画图

> 请读取 `skills/blf-to-matlab-plot/SKILL.md`。用同一目录里的 BLF 和配套 DBC，在 MATLAB 中找出驱动电机扭矩和转速，保留 CAN 原始到达时间。分图绘制完整曲线，再放大 2 至 4 秒。导出 CSV、PNG、PDF、FIG，并列出使用的通道、帧 ID 和单位。

没有自己的报文时，可以先试下面这条。

> 请读取 `skills/blf-to-matlab-plot/SKILL.md`，在可写工作目录运行 `ms_blf_demo`。检查是否读出了 10 帧、扭矩峰值是否为 17.5 N·m，并打开导出的 PNG 验证。

自测会生成合成 BLF 和 DBC，不需要实车、CAN 硬件或 Simulink。已有解码 CSV 时可直接用 [独立绘图示例](skills/blf-to-matlab-plot/references/workflow.md#独立绘图)。仅在需要 SLX 模型回放或仿真时才需要 Simulink。脚本中的示例信号、缩放和通道只用于演示，请按实际采集配置核实。

## 共享与协作

本仓库只提供使用说明、脚本和合成示例。请把实际论文、实车日志、厂商 DBC、模型、仿真结果和本机配置留在自己的工作目录。反馈问题时可提供软件版本、脱敏后的报错和最小复现步骤。
