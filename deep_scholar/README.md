# Deep Scholar 使用说明

> 基于 Agno 框架的多智能体学术研究助手

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置 API Key

```bash
export Semantic_Search_API_KEY="your_api_key"
export ANTHROPIC_API_KEY="your_anthropic_key"
```

### 运行

```bash
# 交互模式
python -m deep_scholar.main

# 命令行研究
python -m deep_scholar.main -q "LLM Agent 最新进展"

# 仅检索
python -m deep_scholar.main -s "transformer attention" -l 20
```

---

## 项目结构

```
deep_scholar/
├── __init__.py          # 包入口，导出核心组件
├── config.py            # 配置管理
├── main.py              # CLI 入口
├── workflow.py          # 迭代工作流
├── agents/              # Agent 定义
│   ├── searcher.py      # 文献检索 Agent
│   ├── analyst.py       # 学术分析 Agent
│   ├── writer.py        # 报告撰写 Agent
│   ├── critic.py        # 质量评估 Agent
│   └── team.py          # Team 协调器
├── tools/               # 工具函数
│   └── scholar.py       # Semantic Scholar API 封装
├── models/              # 数据模型
│   └── schemas.py       # Pydantic 模型
└── tests/               # 测试
```

---

## 文件详解

### `__init__.py` - 包入口

**功能**: 导出所有核心组件，提供便捷函数

```python
from deep_scholar import deep_scholar, research, quick_search

# 完整研究流程
result = research("LLM Agent 最新进展")

# 快速搜索
papers = quick_search("transformer", limit=10)
```

**导出内容**:
- `deep_scholar` - Team 协调器
- `searcher`, `analyst`, `writer`, `critic` - 4个 Agent
- `Paper`, `AnalysisResult`, `CriticFeedback` - 数据模型
- `search_papers`, `get_paper`, `get_citations`, `get_references`, `get_recommendations`, `search_author` - 工具函数

---

### `config.py` - 配置管理

**功能**: 集中管理所有配置项

```python
from deep_scholar.config import config

print(config.default_model)      # claude-3-5-sonnet-20241022
print(config.max_iterations)     # 3
print(config.quality_threshold)  # 0.8
```

**配置项**:
| 配置 | 环境变量 | 默认值 | 说明 |
|------|----------|--------|------|
| `api_key` | `Semantic_Search_API_KEY` | - | Semantic Scholar API Key |
| `default_model` | `DEEP_SCHOLAR_MODEL` | `claude-3-5-sonnet-20241022` | LLM 模型 |
| `max_iterations` | `DEEP_SCHOLAR_MAX_ITER` | `3` | 每阶段最大迭代次数 |
| `quality_threshold` | - | `0.8` | 质量评分通过阈值 |
| `show_tool_calls` | `DEEP_SCHOLAR_DEBUG` | `False` | 是否显示工具调用 |

---

### `main.py` - CLI 入口

**功能**: 命令行界面，支持多种运行模式

```bash
# 交互模式 (默认)
python -m deep_scholar.main

# 研究模式
python -m deep_scholar.main -q "研究问题"
python -m deep_scholar.main -q "研究问题" --workflow  # 使用迭代工作流

# 检索模式
python -m deep_scholar.main -s "搜索关键词" -l 20 --year "2023-"
```

**参数**:
| 参数 | 说明 |
|------|------|
| `-q, --query` | 研究问题 |
| `-s, --search` | 仅检索模式 |
| `-l, --limit` | 检索数量 (默认 20) |
| `--year` | 年份过滤 (如 `2023-`) |
| `--workflow` | 使用迭代工作流 |

---

### `workflow.py` - 迭代工作流

**功能**: 实现 Search → Analyze → Write 的迭代优化循环

```python
from deep_scholar.workflow import DeepScholarWorkflow, run_research

# 使用类
workflow = DeepScholarWorkflow(max_iterations=3, verbose=True)
result = workflow.run("LLM Agent 最新进展")

# 便捷函数
result = run_research("LLM Agent 最新进展")

if result.success:
    print(result.content)    # 最终报告
    print(result.iterations) # 总迭代次数
```

**工作流程**:
```
1. Search Phase (最多3次迭代)
   Searcher 检索 → Critic 评估 → 通过/改进

2. Analysis Phase (最多3次迭代)
   Analyst 分析 → Critic 评估 → 通过/改进

3. Report Phase (最多3次迭代)
   Writer 撰写 → Critic 评估 → 通过/改进

4. 输出最终报告
```

---

## Agents 详解

### `agents/searcher.py` - 文献检索 Agent

**职责**: 搜索学术论文，构建文献库

**工具**:
| 工具 | 功能 |
|------|------|
| `search_papers(query, year, min_citations, limit)` | 关键词搜索 |
| `get_paper(paper_id)` | 获取论文详情 |
| `get_citations(paper_id)` | 获取引用该论文的文献 |
| `get_references(paper_id)` | 获取参考文献 |
| `get_recommendations(paper_ids)` | 相关论文推荐 |
| `search_author(name)` | 搜索作者 |

**使用**:
```python
from deep_scholar import searcher

response = searcher.run("搜索 transformer attention 论文，20篇")
print(response.content)
```

---

### `agents/analyst.py` - 学术分析 Agent

**职责**: 分析论文集合，提炼洞察

**分析框架**:
1. 领域概述 - 背景、发展、现状
2. 关键发现 - 重要结论，引用论文支持
3. 研究趋势 - 热点方向
4. 研究空白 - 未解决问题
5. 推荐阅读 - 必读论文

**使用**:
```python
from deep_scholar import analyst

response = analyst.run("""
分析以下论文:
1. Attention Is All You Need (2017)
2. BERT (2018)
3. GPT-3 (2020)
""")
```

---

### `agents/writer.py` - 报告撰写 Agent

**职责**: 生成结构化研究报告

**报告结构**:
1. 执行摘要 (200字)
2. 研究方法
3. 领域概览
4. 核心发现 (3-5个)
5. 研究趋势
6. 研究空白
7. 结论与建议
8. 推荐阅读
9. 参考文献

**使用**:
```python
from deep_scholar import writer

response = writer.run("""
基于以下分析生成报告:
[分析内容...]
""")
```

---

### `agents/critic.py` - 质量评估 Agent

**职责**: 评估各阶段输出质量，提供改进反馈

**评估维度**:
| 阶段 | 评估项 |
|------|--------|
| 检索 | 数量、相关性、覆盖度、时间分布、高引论文 |
| 分析 | 准确性、深度、结构、洞察力、论据支持 |
| 报告 | 事实准确、结构完整、逻辑清晰、可操作性 |

**评分规则**:
- 0-1 分，≥0.8 通过
- 第 3 次迭代强制通过

**使用**:
```python
from deep_scholar import critic

response = critic.run("""
评估以下检索结果 (phase: search, iteration: 1):
[检索结果...]
""")
```

---

### `agents/team.py` - Team 协调器

**职责**: 协调 4 个 Agent，管理工作流

**使用**:
```python
from deep_scholar import deep_scholar

# 同步调用
response = deep_scholar.run("调研 LLM Agent 最新进展")
print(response.content)

# 流式调用
for chunk in deep_scholar.run_stream("调研问题"):
    print(chunk.content, end="")
```

---

## Tools 详解

### `tools/scholar.py` - Semantic Scholar API 封装

#### `search_papers(query, year, min_citations, limit)`

搜索论文

```python
from deep_scholar import search_papers

# 基础搜索
result = search_papers("machine learning", limit=10)

# 年份过滤
result = search_papers("LLM", year="2023-", limit=20)

# 高引用过滤
result = search_papers("transformer", min_citations=100, limit=10)
```

#### `get_paper(paper_id)`

获取论文详情

```python
from deep_scholar import get_paper

# 支持多种 ID 格式
result = get_paper("204e3073870fae3d05bcbc2f6a8e263d9b72e776")  # S2 ID
result = get_paper("DOI:10.xxx/xxx")  # DOI
result = get_paper("arXiv:2301.00001")  # arXiv
```

#### `get_citations(paper_id, limit)`

获取引用该论文的文献

```python
from deep_scholar import get_citations

result = get_citations("paper_id", limit=20)
```

#### `get_references(paper_id, limit)`

获取论文的参考文献

```python
from deep_scholar import get_references

result = get_references("paper_id", limit=20)
```

#### `get_recommendations(paper_ids, limit)`

基于论文推荐相关文献

```python
from deep_scholar import get_recommendations

result = get_recommendations(["paper_id_1", "paper_id_2"], limit=10)
```

#### `search_author(name, limit)`

搜索作者

```python
from deep_scholar.tools import search_author

result = search_author("Yann LeCun", limit=5)
```

---

## Models 详解

### `models/schemas.py` - 数据模型

#### `Paper`

论文数据结构

```python
from deep_scholar import Paper

paper = Paper(
    paper_id="xxx",
    title="Attention Is All You Need",
    authors=["Vaswani", "Shazeer", ...],
    year=2017,
    citation_count=50000,
    tldr="Transformer architecture...",
    venue="NeurIPS",
    abstract="...",
    doi="10.xxx",
    pdf_url="https://...",
    fields=["Computer Science", "AI"]
)
```

#### `AnalysisResult`

分析结果

```python
from deep_scholar import AnalysisResult

result = AnalysisResult(
    summary="领域概述...",
    key_findings=["发现1", "发现2"],
    research_gaps=["空白1"],
    trends=["趋势1"],
    recommended_papers=["paper_id_1"]
)
```

#### `CriticFeedback`

评估反馈

```python
from deep_scholar import CriticFeedback

feedback = CriticFeedback(
    passed=True,
    score=0.85,
    issues=["问题1"],
    action="continue"
)
```

---

## 完整示例

### 1. 快速研究

```python
from deep_scholar import research

result = research("2024年大语言模型Agent领域的最新进展")
if result.success:
    print(result.content)
```

### 2. 自定义工作流

```python
from deep_scholar import searcher, analyst, writer, critic

# 1. 检索
search_result = searcher.run("搜索 LLM Agent 论文，25篇")

# 2. 评估检索
feedback = critic.run(f"评估检索结果:\n{search_result.content}")

# 3. 分析
analysis = analyst.run(f"分析以下论文:\n{search_result.content}")

# 4. 生成报告
report = writer.run(f"生成报告:\n{analysis.content}")

print(report.content)
```

### 3. 仅使用工具

```python
from deep_scholar import search_papers, get_paper, get_citations

# 搜索
papers = search_papers("transformer", year="2023-", limit=10)
print(papers)

# 获取详情
detail = get_paper("204e3073870fae3d05bcbc2f6a8e263d9b72e776")
print(detail)

# 引用网络
citations = get_citations("204e3073870fae3d05bcbc2f6a8e263d9b72e776", limit=5)
print(citations)
```

---

## 环境变量

| 变量 | 必需 | 说明 |
|------|------|------|
| `Semantic_Search_API_KEY` | ✓ | Semantic Scholar API Key |
| `ANTHROPIC_API_KEY` | ✓ | Anthropic Claude API Key |
| `DEEP_SCHOLAR_MODEL` | - | 自定义模型 ID |
| `DEEP_SCHOLAR_MAX_ITER` | - | 最大迭代次数 |
| `DEEP_SCHOLAR_DEBUG` | - | 调试模式 (显示工具调用) |

---

## 测试

```bash
# 测试工具
python -m deep_scholar.tests.test_tools

# 测试 Agent
python -m deep_scholar.tests.test_agents --test searcher
python -m deep_scholar.tests.test_agents --test team
```
