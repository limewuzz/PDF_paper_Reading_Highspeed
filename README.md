# Daily Paper Discovery Skill

每日自动发现、筛选并记录 AI、大模型、深度学习方向的论文推荐。该 skill 面向 Codex / OpenClaw 等 AI agent 使用，适合建立每日论文阅读清单、持续追踪热门研究动态，并把结果追加到 Markdown 文档中。

## 功能特点

- 每日发现近期 AI / LLM / deep learning 论文
- 优先推荐高热度、高时效性、顶级机构相关论文
- 自动读取历史记录并按 arXiv ID 去重
- 默认生成 5 篇论文推荐
- 输出为 Markdown，便于长期归档和人工编辑
- 支持 dry run，方便先预览结果再写入文件

当前脚本已内置 arXiv 检索与排序流程；社交媒体热度、机构发布、PapersWithCode 等信号由 `SKILL.md` 中的工作流指导 agent 使用外部搜索工具补充。

## 目录结构

```text
daily-paper-discovery/
├── SKILL.md
└── scripts/
    ├── discover_papers.py
    └── paper_search.py
```

## 安装

将整个 `daily-paper-discovery` 目录复制到你的 skills 目录。

Codex 示例：

```bash
mkdir -p ~/.codex/skills
cp -R daily-paper-discovery ~/.codex/skills/
```

如果你使用 OpenClaw 或其他兼容 skill 目录结构的 agent，请复制到对应的 skills 目录中。

## 使用方式

### 通过 Agent 使用

安装后，可以直接向 agent 发出类似请求：

```text
执行一次每日论文发现
```

或：

```text
帮我找今天值得读的 5 篇大模型论文，并写入每日论文追踪文档
```

skill 会指导 agent 按照热度搜索、arXiv 验证、去重、排序和 Markdown 记录的流程执行。

### 直接运行脚本

也可以手动运行脚本：

```bash
python3 daily-paper-discovery/scripts/discover_papers.py \
  --output ~/.openclaw/workspace/papers/daily-papers.md \
  --count 5 \
  --days-back 7 \
  --sources arxiv \
  --query "large language model"
```

试运行，不写入文件：

```bash
python3 daily-paper-discovery/scripts/discover_papers.py --dry-run
```

## 常用参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--output`, `-o` | `~/.openclaw/workspace/papers/daily-papers.md` | 输出 Markdown 文档路径 |
| `--count`, `-n` | `5` | 每次推荐论文数量 |
| `--days-back`, `-d` | `7` | 搜索最近多少天的论文 |
| `--sources`, `-s` | `arxiv` | 检索来源，当前脚本内置 arXiv |
| `--query`, `-q` | `large language model` | arXiv 搜索关键词 |
| `--dry-run` | `false` | 只预览结果，不写入文档 |

## 输出格式

默认写入：

```text
~/.openclaw/workspace/papers/daily-papers.md
```

生成内容示例：

```markdown
## 2026-06-16 推荐

本次发现 5 篇新论文

### 1. Paper Title
- **作者**：Author A, Author B, Author C, et al.
- **来源**：arXiv:2501.00000
- **链接**：https://arxiv.org/abs/2501.00000
- **PDF**：https://arxiv.org/pdf/2501.00000
- **发布日期**：2026-06-15
- **热度评分**：29.0
- **核心贡献**：Brief summary.
- **状态**：待读
```

## 工作流

1. 搜索近期论文，默认从 arXiv 获取候选论文。
2. 读取现有 Markdown 文档，提取已记录的 arXiv ID。
3. 过滤重复论文。
4. 根据时效性、机构信号、代码信号和可用热度信号计算分数。
5. 选择排名靠前的论文。
6. 将新推荐插入到文档最前面的日期区块。

## 定时执行

可以使用 cron 每天执行一次：

```cron
0 9 * * * /usr/bin/python3 /path/to/daily-paper-discovery/scripts/discover_papers.py --output ~/.openclaw/workspace/papers/daily-papers.md
```

也可以交给支持 heartbeat / scheduled task 的 agent 定时触发。

## 依赖

脚本仅使用 Python 标准库，无需额外安装第三方依赖。

需要网络访问 arXiv API：

```text
http://export.arxiv.org/api/query
```

## 发布到 GitHub 前建议

- 不要提交 `__pycache__/`、`.pyc` 等缓存文件
- 保留 `daily-paper-discovery/SKILL.md` 作为 skill 入口
- 保持 `scripts/` 目录随 skill 一起发布
- 如需开源，建议添加合适的 `LICENSE`

## License

请根据你的发布计划添加许可证文件，例如 MIT、Apache-2.0 或其他许可证。
