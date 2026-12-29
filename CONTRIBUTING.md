# 向共享库提交 Skill

一个 Skill 解决一类具体问题。先看 [现有索引](skills-index.json)，相同任务优先完善已有目录。请在单独分支或自己的 fork 中编辑，最后通过 Pull Request 交给组员复核。

## 新建目录

1. 在 `skills/` 下建立目录，例如 `wheel-speed-check`。名称最长 64 个字符，使用小写英文字母和数字，单词用短横线分隔。
2. 从 [模板](templates/skill) 复制两个文件，去掉 `.example` 后缀。将 `SKILL.md` 顶部的 `name` 改成目录名，`description` 用一行写明任务、输入和输出。正文说明操作、可复现的例子、验收办法及适用范围。
3. 在 `skill.json` 填写显示名 `title`、版本 `version`、匹配词 `keywords` 和环境要求 `requires`。匹配词优先使用同学实际会说的中英文短语，避免只写“数据”“处理”等通用词。无额外要求时填 `[]`。
4. 按需增加 `agents/openai.yaml`、`references/` 下的 Markdown 说明和 `scripts/` 下的脚本。引用使用相对路径。每个 Skill 应能单独复制使用。

新 Skill 可从 `1.0.0` 开始。修改已有 Skill 时同步提升版本号。修正说明或错误递增末位，兼容的新功能递增中位，不兼容变更递增首位。每次升级将后续各位置零。

## 生成和检查索引

在仓库根目录使用 Python 3.9 或更高版本运行以下命令。生成器只用标准库，不需要连接 GitHub。

```sh
python tools/build_index.py
python tools/build_index.py --check
python -m unittest discover -s tests
```

第一条命令根据 `skills/` 生成 [skills-index.json](skills-index.json)。第二条命令只读核对元数据和文件摘要，索引过期时会返回非零退出码。请在最终修改后重新生成，并将索引和 Skill 文件放在同一份提交中。

- 索引记录每个文件的相对路径和 SHA-256 摘要。文本使用 UTF-8 无 BOM，计算时统一成 LF 换行。
- 每个 Skill 最多 128 个文件，每个文件和整个索引分别不超过 2 MiB。支持 `.md` 参考文档和 `.m`、`.py`、`.ps1`、`.sh`、`.js` 脚本。
- 路径各段由英文字母或数字开头，可含点、下划线和短横线。避免仅大小写不同的路径、Windows 保留名、隐藏目录、符号链接和运行缓存。测试输出放在 Skill 目录外。

## 发起 Pull Request

在发布前先用本地索引测试。将示例中的文字替换为目标用户的请求，分别验证一个应该命中的任务和一个不应命中的任务。

```sh
python router/chassis-skills/scripts/hub.py --local search "读取 BLF 并绘制电机扭矩曲线"
python router/chassis-skills/scripts/hub.py --local search "帮我翻译一封邮件"
```

再用合成数据或公开样例验证实际工作流程。在 PR 中记录请求、测试结果、依赖和已知限制。

逐项查看新增文件与变更内容。移除个人路径、账号凭据、会话信息、真实车辆日志、厂商 DBC、模型和未获公开授权的论文或项目资料。索引校验只检查结构与文件内容是否一致，公开范围和脚本行为仍需人工复核。

仓库维护者审核并合入 `main` 后，使用者下一次成功刷新在线索引时即可检索到新版本。离线用户继续使用本机已有的缓存。
