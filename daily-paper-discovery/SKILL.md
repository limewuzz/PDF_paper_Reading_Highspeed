---
name: daily-paper-discovery
description: 每日自动发现AI/大模型/深度学习领域的高热度/高引用论文，记录到文档中并去重。当用户需要每日论文追踪、获取最新AI研究动态、建立论文阅读清单、或需要持续监控特定领域论文时使用。支持定时执行，自动去重，优先高引用和高热度论文，记录来源链接。
---

# Daily Paper Discovery

## Overview

每日自动发现、筛选和记录AI/大模型/深度学习领域的最新论文。从多个来源（arXiv、社交媒体、学术平台）获取论文信息，筛选5篇高质量论文（优先高引用、高热度），记录到指定文档中，自动去重避免重复记录。

## Workflow

### 1. 定时触发

通过 OpenClaw heartbeat 或 cron 机制每日执行。建议配置：
- 执行频率：每日一次（如早上 9:00）
- 执行方式：heartbeat 检查或 cron 定时任务

### 2. 论文搜索（热度优先）

使用搜索工具（`kimi_search`、`web_fetch`）从多个来源搜索高热度论文，而非仅依赖arXiv API。

**来源 1：社交媒体热度（主要信号）**
使用 `kimi_search` 搜索以下查询：
- `trending LLM papers Twitter Reddit 2025 2026`
- `most popular AI papers this week`
- `hot papers arXiv AI deep learning`
- `Hacker News popular AI papers`
- `PapersWithCode trending machine learning`

从搜索结果中提取被多次提及的论文标题和arXiv ID。

**来源 2：学术影响力搜索**
- `highly cited AI papers 2025 2026`
- `top cited papers neural networks 2025`
- `breakthrough AI research 2025 2026`
- `AI research breakthroughs trending`

**来源 3：机构发布追踪**
- `OpenAI latest paper 2025 2026`
- `Anthropic new research 2025 2026`
- `DeepMind Google latest AI paper`
- `Meta AI FAIR latest research`
- `Stanford MIT Berkeley AI papers 2025`

**来源 4：arXiv补充（验证）**
在获取热度论文列表后，使用arXiv API验证论文存在并获取完整元数据（标题、作者、摘要）。

**搜索策略：**
1. 先执行2-3个热度搜索查询（社交媒体+学术影响力）
2. 从搜索结果中提取论文标题和链接
3. 用arXiv API获取完整信息
4. 结合多个来源的信号计算热度分数

### 3. 热度信号提取

从搜索结果中提取以下热度指标：
- **社交媒体提及**：Twitter/X、Reddit、Hacker News上的讨论次数
- **引用增长**：Google Scholar、Semantic Scholar上的近期引用数
- **代码开源**：PapersWithCode上的star数、是否有开源实现
- **机构权重**：OpenAI、Anthropic、DeepMind等顶级机构发布的论文

**热度评分算法：**
```
综合得分 = 社交媒体信号 × 0.35 + 学术引用 × 0.25 + 机构权重 × 0.20 + 时效性 × 0.20

其中：
- 社交媒体信号：提及次数 × 3
- 学术引用：近期引用数 × 0.1
- 机构权重：顶级机构 +15分
- 时效性：7天内发布 +30分，30天内线性衰减
```

### 4. 去重检查

在记录前，检查论文是否已存在于文档中：
- **匹配字段**：arXiv ID（精确匹配）或 标题（模糊匹配，相似度>90%）
- **检查范围**：历史记录中的所有条目（从文档开头到末尾）
- **处理策略**：如果已存在，跳过；如果不存在，追加记录

### 5. 记录格式

每篇论文记录为以下结构：

```markdown
## 2025-01-15 推荐

### 1. 论文标题（保留英文原文）
- **作者**：作者列表（前3位 + et al.）
- **来源**：arXiv:XXXX.XXXXX / Twitter / PapersWithCode / 其他
- **链接**：https://arxiv.org/abs/XXXX.XXXXX
- **发布日期**：YYYY-MM-DD
- **热度指标**：引用数 / 社交媒体提及 / 浏览量
- **核心贡献**：1-2句话概括这篇论文做了什么
- **推荐理由**：为什么今天推荐这篇（高引用、新架构、重要发现等）
- **状态**：已读 / 待读 / 已归档

### 2. ...
```

### 6. 文档管理

**文档位置**：`~/.openclaw/workspace/papers/daily-papers.md`

**文档结构：**
```markdown
# 每日论文追踪

> 自动生成的AI/大模型/深度学习论文推荐列表
> 生成时间：每日更新
> 来源：arXiv、社交媒体、学术平台

---

[日期区块，每个区块包含5篇论文]

## 2025-01-15 推荐
### 1. ...
### 2. ...

## 2025-01-14 推荐
### 1. ...
```

**管理规则：**
- 新推荐追加到文档最前面（逆序排列，最新在最前）
- 保留历史记录，不删除旧条目
- 如果文档过大（>1000篇），可以归档旧记录到 `daily-papers-archive.md`

## Scripts

### scripts/discover_papers.py

核心脚本，执行每日论文发现流程。

**功能：**
1. 从多个来源搜索论文
2. 去重和筛选
3. 追加到Markdown文档

**用法：**
```bash
python3 discover_papers.py \
  --output ~/.openclaw/workspace/papers/daily-papers.md \
  --count 5 \
  --days-back 7 \
  --sources arxiv,social,institution
```

**参数：**
- `--output`：输出文档路径（默认：`~/.openclaw/workspace/papers/daily-papers.md`）
- `--count`：每日推荐数量（默认：5）
- `--days-back`：搜索最近多少天的论文（默认：7）
- `--sources`：搜索来源，逗号分隔（默认：`arxiv,social,institution`）
- `--dry-run`：试运行，不写入文件，只输出结果

**去重逻辑：**
- 读取现有文档，提取已记录的arXiv ID和标题
- 新搜索到的论文如果ID或标题（相似度>90%）已存在，则跳过
- 输出本次新增的数量和跳过的数量

### scripts/paper_search.py

搜索模块，支持多种来源的论文搜索。

**用法：**
```python
from paper_search import search_arxiv, search_social, search_institution

# 搜索arXiv
papers = search_arxiv(
    query="large language model",
    days_back=7,
    categories=["cs.AI", "cs.CL", "cs.LG"]
)

# 搜索社交媒体热度
papers = search_social(
    platform="twitter",
    keywords=["LLM", "GPT", "transformer"],
    days_back=3
)
```

## Error Handling

- **搜索失败**：如果某个来源无法访问，记录错误日志，继续其他来源
- **文档不存在**：自动创建新文档和目录
- **去重误判**：如果标题相似但内容不同，允许用户手动调整
- **网络超时**：设置合理的超时时间（30秒），超时后重试1次

## Notes

- 每日执行时间为早上 9:00（可配置）
- 5篇为固定数量，确保质量而非数量
- 优先高引用、高热度、顶级机构论文
- 记录完整来源，方便追溯
- 支持手动触发：用户可以随时要求"执行一次论文发现"
