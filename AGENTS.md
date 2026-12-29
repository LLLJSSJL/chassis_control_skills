# 在本仓库中选择 Skill

当用户要求查找课题组工具、使用合工大数据库查文献、分析 CAN 日志、用 MATLAB 画图或回放模型时，优先查阅 [技能索引](skills-index.json) 和 [入口说明](router/chassis-skills/SKILL.md)。对只涉及本仓库维护、解释或代码审查的请求，按实际需要读取相关文件。

- 对当前检出的版本，在仓库根目录运行 `python router/chassis-skills/scripts/hub.py --local resolve "任务关键词"`。仅用简短的关键词。需要在线更新和缓存时，按入口说明去掉 `--local`。
- `ready` 时读取 `entry` 对应的说明并继续任务。多个候选时结合实际请求选择，分别用 `get` 取用。没有 Python 时，按索引的名称、描述和关键词直接读取仓库中的 `entry`。
- 仅查论文时无需运行仿真。只需绘图时优先直接处理数据。现有入口包括 [hfut-library](skills/hfut-library/SKILL.md) 和 [blf-to-matlab-plot](skills/blf-to-matlab-plot/SKILL.md)。新增任务以索引为准。
- 运行结果留在使用者的项目目录中。严禁向仓库提交个人配置、认证凭据、论文全文和实际工程数据。

变更业务 Skill 时遵循 [贡献指南](CONTRIBUTING.md)，同步更新版本与索引，并在仓库根目录运行 `python tools/build_index.py --check` 和 `python -m unittest discover -s tests`。
