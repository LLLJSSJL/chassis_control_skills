# 底盘控制共享技能库

让 AI 按任务查找课题组共享的 Skill。**初次配置只需安装一个入口**，以后用自然语言提问。入口在本机匹配任务，按需获取对应的说明和脚本。组员发布新 Skill 后，刷新索引即可发现。

[查看技能索引](skills-index.json) · [下载完整 ZIP](https://github.com/LLLJSSJL/chassis_control_skills/archive/refs/heads/main.zip) · [试跑合成 BLF](skills/blf-to-matlab-plot/references/blf-plot.md) · [发布新 Skill](CONTRIBUTING.md)

## 组员怎样发布新 Skill

**选中或附上要分享的 Skill 文件夹，把下面这句话发给 AI 即可。**

```text
把这个 Skill 放进课题组共享库 https://github.com/LLLJSSJL/chassis_control_skills ，按仓库的发布指南直接发布，完成后把链接发给我。
```

已经接入新版共享入口时，可以直接说 **“把这个 Skill 放进课题组共享库。”** 如果 AI 认不出“这个”，附上文件夹路径。第一次使用或入口较旧时，带上仓库链接即可。

- **首次授权**　仓库所有者一次性[邀请组员成为协作者](https://github.com/LLLJSSJL/chassis_control_skills/settings/access)。组员接受邀请，让 AI 使用自己的 Git 登录或有仓库写权限的 GitHub 连接器。阅读和使用公开 Skill 无需写权限。
- **每次发布**　AI 按[发布指南](CONTRIBUTING.md)整理公开副本，补齐关键词和依赖，检查常见敏感信息，把新 Skill 与索引一起提交到 `main`。无需提 PR 或等待仓库所有者审核。相同内容不会重复提交，同名不同内容会保留原件。
- **其他人取用**　发布后说“刷新课题组技能库，使用刚加入的 ××”。默认索引缓存 24 小时，主动刷新可以提前检查更新。

**仓库公开，任何人都可以下载发布的内容。** 只分享有权公开的说明和脚本。GitHub 协作者有整个仓库的写权限，内置发布工具只新增 Skill 和更新索引。

## 复制给 AI 的安装与调用指令

**第一次使用，复制下面整段发给 AI。** 可以直接在末尾加上任务。临时使用时加一句“只在线读取，不安装”。

```text
请把这个公开仓库作为我的课题组共享技能库。
https://github.com/LLLJSSJL/chassis_control_skills

如果支持安装 Skill 和运行 Python 3.9+，请按 README 的混合模式，
只安装 router/chassis-skills 这个完整入口目录。保留现有同名目录和个人 Skill。
用入口的 hub.py list 检查索引，并用 search 分别测试“合工大查文献”和“BLF 画图”。

以后遇到相关任务，先用入口的 resolve 检索，读取返回的 SKILL.md，
按需使用配套脚本并核验结果。多项命中时，结合实际要求选择，必要时分别调用。
不要把我的工程文件、任务原文、账号或登录信息上传到 GitHub。
只有当我明确说“把这个 Skill 放进课题组共享库”等发布请求时，才按 CONTRIBUTING.md 整理公开副本，直接提交新 Skill 和索引，核验后返回链接。

如果只能读取 GitHub，或我要求只在线使用，请直接读取下面的索引。
https://raw.githubusercontent.com/LLLJSSJL/chassis_control_skills/main/skills-index.json
按任务选择条目，再读取仓库中 entry 指向的文件及必要的相对路径依赖。

告诉我实际采用的模式、匹配结果和缺少的条件。有具体任务时继续完成任务。
```

是否能在新对话中自动选用入口，取决于 AI 平台的 Skill 支持和设置。没有自动触发时，在请求开头加 `$chassis-skills`，或直接让 AI 读取[入口说明](router/chassis-skills/SKILL.md)。只能浏览网页的 AI 可以按说明分析任务，执行校内检索和 MATLAB 绘图还需要相应环境。

## 接入后直接这样问

| 发给 AI 的请求 | 会用到的 Skill |
| --- | --- |
| 帮我通过合工大查 5 篇半轴扭矩观测的论文，按 DOI 去重。 | [合工大查文献](skills/hfut-library/SKILL.md) |
| 读取这份 BLF 和配套 DBC，分别画出扭矩和转速。 | [BLF 到 MATLAB 画图](skills/blf-to-matlab-plot/SKILL.md) |
| 查几篇用 MATLAB 做扭矩估计的论文。 | 根据目标只查文献，提到 MATLAB 不需要启动仿真。 |
| 先查文献，再用我的 BLF 验证论文中的曲线。 | 先查论文，核对可复现条件，再处理报文。 |

## 混合模式如何工作

1. **检索**　读取 [skills-index.json](skills-index.json) 中的名称、关键词、用途和运行条件。命令行工具在本地匹配，查询文字不会作为 GitHub 请求参数发送。没有合适的候选时不下载。
2. **调用**　唯一命中时取回该 Skill 的文件，逐个核对 SHA-256。AI 读取已核验的 `SKILL.md`，根据任务选择脚本。匹配到多个时先返回候选。下载成功只表示文件就绪。
3. **复用和更新**　默认 24 小时内复用索引，到期后在下次调用时检查更新。新包放进单独目录，通过校验后才交给 AI。下载失败时可回退到上次核验成功的版本，并在 `warnings` 里说明。初次使用需要联网，已有完整仓库时也可以离线读取。
4. **隐私**　检索与调用时只请求公开索引和选定的文件，不需要 GitHub 令牌。请在校方网站自行完成登录和验证。缓存校验用于确认文件与索引一致，执行新脚本前仍应检查来源、操作范围和权限。

## 手动接入与检查

### 安装共享入口

已用上面的提示完成安装时，跳过此步。Codex 默认环境可使用自带的 Skill 安装器。按本机配置调整 Python 命令和 `CODEX_HOME` 路径。

```sh
python "$HOME/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py" --repo LLLJSSJL/chassis_control_skills --path router/chassis-skills
```

也可下载 ZIP，将 [router/chassis-skills](router/chassis-skills) 整个目录放入平台的技能目录。Codex 可使用 `$HOME/.agents/skills/chassis-skills/`。只选一种安装方式。如果已有同名目录，先比较差异，保留本机版本。索引自动更新业务 Skill，入口程序本身需要单独更新。参见 [Codex Skills 文档](https://developers.openai.com/codex/skills/)。

### 验证检索、缓存和断网复用

以下命令在**入口目录**内执行，即包含 `SKILL.md` 和 `scripts/hub.py` 的 `chassis-skills` 文件夹。只用 Python 标准库，无需安装依赖包。

```sh
python scripts/hub.py list
python scripts/hub.py search "合工大查文献"
python scripts/hub.py resolve "BLF 电机扭矩画图"
python scripts/hub.py --offline get blf-to-matlab-plot
python scripts/hub.py --refresh list
```

| 命令或返回值 | 含义 |
| --- | --- |
| `list` / `search` | 查看版本与运行条件，或搜索候选。仅获取索引。 |
| `resolve` / `get` | 按任务匹配，或按技能名取回完整目录。 |
| `ready` | `entry` 是 AI 接下来应读取的本地文件。`package` 的 `downloaded`、`hit`、`fallback` 分别表示刚下载、命中缓存、回退旧版。 |
| `choose` / `no_match` | 多个候选时先选择合适的再 `get`，未命中时可查看 `list`。 |
| `--refresh` / `--offline` | 立即检查索引更新，或仅使用已有缓存。全局参数放在子命令之前。 |

缓存默认在 `~/.cache/chassis-control-skills/chassis-cache-v1/`。设置环境变量 `CHASSIS_SKILLS_CACHE` 或使用 `--cache-dir` 可以更换缓存根目录。输出另放在自己的项目中，不在缓存内改脚本或保存图表。旧版本保留在独立目录。使用 `--offline` 仅保证入口不联网，校内文献检索仍需网络。

从完整仓库或已解压的 ZIP 直接使用时，在仓库根目录运行下面的命令即可核验本地副本，不会写入缓存。

```sh
python router/chassis-skills/scripts/hub.py --local resolve "从 BLF 画图"
```

<details>
<summary>其他方式 · 直接安装两个独立 Skill，或使用在线文件链接</summary>

如果只需要目前这两项功能，可使用下面的旧版接入方式。独立安装的副本不会跟随入口的缓存一起更新。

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

</details>

## 两个 Skill 的使用条件

| 要做的事 | 选择这个目录 | 使用条件 |
| --- | --- | --- |
| 在 IEEE Xplore、ScienceDirect、知网检索文献，核对 DOI、摘要和可下载的全文 | [`skills/hfut-library`](skills/hfut-library) | 本人的合工大访问权限，以及支持后台网页操作的 Agent |
| 按 DBC 解码 BLF，保留报文时间戳，导出 CSV、PNG、PDF 和 FIG | [`skills/blf-to-matlab-plot`](skills/blf-to-matlab-plot) | Windows、MATLAB R2020b 或 R2023b，解码 BLF 需要 Vehicle Network Toolbox |

## 直接使用下载好的两个 Skill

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

组员可直接[发布新 Skill](CONTRIBUTING.md)。日常检索、调用、预览和安装都不会触发发布。

本仓库只提供使用说明、脚本和合成示例。请把实际论文、实车日志、厂商 DBC、模型、仿真结果和本机配置留在自己的工作目录。反馈问题时可提供软件版本、脱敏后的报错和最小复现步骤。
