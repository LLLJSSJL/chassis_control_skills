# 底盘控制研究 Skills

两套可单独使用的 Agent Skill。查文献时用合工大图书馆，处理 CAN 记录时用 MATLAB。每个目录都有自己的 `SKILL.md`，只需复制你用得到的目录。

**[下载完整 ZIP](https://github.com/LLLJSSJL/chassis_control_skills/archive/refs/heads/main.zip)** · [合工大查文献](skills/hfut-library/SKILL.md) · [BLF 到 MATLAB 画图](skills/blf-to-matlab-plot/SKILL.md) · [试跑合成报文](skills/blf-to-matlab-plot/references/blf-plot.md)

## 复制给 AI 的安装与调用指令

**复制下面整个代码块，粘贴到你的 AI 助手里发送。** 想直接开始查文献或画图，可以在末尾加上具体任务。只想临时使用时，补一句“仅在线读取，不安装”。

```text
请访问以下 GitHub 公开仓库，按你的实际能力安装或在线调用两个独立的 Skill。
https://github.com/LLLJSSJL/chassis_control_skills

【Skill 1】hfut-library · 合工大查文献
路径：skills/hfut-library/
用于通过合肥工业大学图书馆检索 IEEE Xplore、ScienceDirect 和知网，
核对论文信息、阅读正文及下载获授权的 PDF。

【Skill 2】blf-to-matlab-plot · BLF 到 MATLAB 画图
路径：skills/blf-to-matlab-plot/
用于读取 BLF、按 DBC 解码 CAN 报文、提取 CSV 数据，
在 MATLAB R2020b 或 R2023b 中绘图，按需进行 Simulink 离线回放。

【方式一】支持本地安装
先检查是否已有同名 Skill。只安装缺少的，保留已有版本。
请复制完整目录，保留 SKILL.md、agents/ 和随附的 scripts/、references/。

如果你是 Codex，两个 Skill 都未安装时可使用内置安装器执行以下命令。
按实际环境选择 Python 和 CODEX_HOME 路径。若已安装其中一个，
请在 --path 后只保留缺少的目录。如果两个都已安装，直接核验即可。

python "$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py" --repo LLLJSSJL/chassis_control_skills --path skills/hfut-library skills/blf-to-matlab-plot

其他支持 Skill 的平台请使用各自的安装方式。安装后检查文件完整性，
分别报告两个 Skill 的实际安装路径、可用状态和缺少的依赖。

【方式二】只能读取 GitHub，或我要求仅在线使用
无需安装。根据当前任务读取对应的 SKILL.md，
并按相对路径获取需要的参考文档和脚本。

合工大查文献
https://raw.githubusercontent.com/LLLJSSJL/chassis_control_skills/main/skills/hfut-library/SKILL.md

BLF 到 MATLAB 画图
https://raw.githubusercontent.com/LLLJSSJL/chassis_control_skills/main/skills/blf-to-matlab-plot/SKILL.md

【调用规则】
1. 合工大图书馆检索、查论文或下载全文时，使用 hfut-library。
2. 分析 BLF、DBC、CAN 报文或用 MATLAB 画图时，使用 blf-to-matlab-plot。
3. 默认优先使用 MATLAB R2020b，用户或工程指定其他版本时按实际要求选择。
4. 优先复用随附脚本。直接出图时无需启动 Simulink。
5. 学校登录和验证由我在官网完成，请勿在聊天中索取密码或验证码。
6. 如果缺少访问权限、工具箱或运行环境，请说明限制，区分已读取、已安装和已执行。

请现在完成安装或确认在线入口可读。有具体任务时继续处理，否则等我发任务。
```

## 两个 Skill 的使用条件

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
