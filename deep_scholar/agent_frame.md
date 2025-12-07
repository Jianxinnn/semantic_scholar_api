# Deep Scholar - AI 文献深度研究系统

> 基于 Agno 框架的现代化多智能体学术研究助手

## 文档索引

| 文档 | 内容 |
|------|------|
| [architecture.md](./architecture.md) | 系统架构、Agent 职责、迭代流程、项目结构 |
| [implementation.md](./implementation.md) | 技术栈、数据模型、Tools/Agent 代码、开发路线 |

---

## 技术栈

| 组件 | 选型 |
|------|------|
| Agent 框架 | Agno (async, streaming, structured output) |
| LLM | Claude 3.5 Sonnet / GPT-4o |
| 文献 API | Semantic Scholar API |
| 存储 | PostgreSQL + pgvector |

---

## 架构设计

```
┌─────────────────────────────────────────────────────────────────────┐
│                        DeepScholar Team                              │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                 Coordinator (Team Leader)                      │  │
│  │         意图解析 → 任务分发 → 循环优化 → 流式输出              │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                              │                                       │
│        ┌─────────────────────┼─────────────────────┐                │
│        ▼                     ▼                     ▼                │
│  ┌───────────┐        ┌───────────┐        ┌───────────┐           │
│  │  Searcher │◄──────►│  Analyst  │◄──────►│  Writer   │           │
│  │  文献检索  │        │  深度分析  │        │  报告生成  │           │
│  └─────┬─────┘        └─────┬─────┘        └─────┬─────┘           │
│        │                    │                    │                  │
│        └────────────────────┼────────────────────┘                  │
│                             ▼                                       │
│                    ┌─────────────────┐                              │
│                    │    Critic       │                              │
│                    │  质量评估与反馈  │                              │
│                    │  ┌───────────┐  │                              │
│                    │  │ 充分性检查 │  │                              │
│                    │  │ 准确性验证 │  │                              │
│                    │  │ 改进建议  │  │                              │
│                    │  └───────────┘  │                              │
│                    └────────┬────────┘                              │
│                             │                                       │
│                    ┌────────▼────────┐                              │
│                    │  通过? ──► 输出  │                              │
│                    │    │            │                              │
│                    │    ▼            │                              │
│                    │  迭代优化 ◄─────┘                              │
│                    └─────────────────┘                              │
└─────────────────────────────────────────────────────────────────────┘
```

### 循环优化流程

```
┌─────────────────────────────────────────────────────────────┐
│                     迭代优化循环                             │
│                                                             │
│   ┌─────────┐    ┌─────────┐    ┌─────────┐    ┌─────────┐ │
│   │ Search  │───►│ Analyze │───►│  Write  │───►│ Critic  │ │
│   └─────────┘    └─────────┘    └─────────┘    └────┬────┘ │
│        ▲                                            │      │
│        │         ┌──────────────────────────────────┘      │
│        │         ▼                                         │
│        │   ┌──────────┐                                    │
│        │   │ 评估结果  │                                    │
│        │   └────┬─────┘                                    │
│        │        │                                          │
│        │   ┌────▼─────┐    ┌─────────────┐                 │
│        │   │ 需要改进? │───►│ 生成改进指令 │                 │
│        │   └────┬─────┘ Y  └──────┬──────┘                 │
│        │        │ N               │                        │
│        │        ▼                 │                        │
│        │   ┌─────────┐            │                        │
│        │   │  输出    │◄───────────┘                        │
│        │   └─────────┘   (max 3 iterations)                │
│        │                                                   │
│        └───────────────────────────────────────────────────┘
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 数据模型

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class Paper(BaseModel):
    """论文结构化数据"""
    paper_id: str
    title: str
    authors: list[str]
    year: int
    venue: Optional[str] = None
    abstract: Optional[str] = None
    citation_count: int = 0
    tldr: Optional[str] = None
    doi: Optional[str] = None
    pdf_url: Optional[str] = None
    fields: list[str] = Field(default_factory=list)

class SearchResult(BaseModel):
    """检索结果"""
    query: str
    total: int
    papers: list[Paper]

class AnalysisResult(BaseModel):
    """分析结果"""
    summary: str
    key_findings: list[str]
    research_gaps: list[str]
    trends: list[str]
    recommended_papers: list[str]

class ResearchReport(BaseModel):
    """研究报告"""
    title: str
    executive_summary: str
    methodology: str
    findings: list[str]
    conclusions: str
    references: list[Paper]
    generated_at: datetime = Field(default_factory=datetime.now)

# ========== Critic 评估模型 ==========

class SearchEvaluation(BaseModel):
    """检索质量评估"""
    is_sufficient: bool              # 检索结果是否充分
    coverage_score: float            # 覆盖度 0-1
    relevance_score: float           # 相关性 0-1
    missing_aspects: list[str]       # 缺失的方面
    suggested_queries: list[str]     # 建议补充的搜索词
    reason: str                      # 评估理由

class AnalysisEvaluation(BaseModel):
    """分析质量评估"""
    is_accurate: bool                # 分析是否准确
    depth_score: float               # 深度 0-1
    issues: list[str]                # 发现的问题
    suggestions: list[str]           # 改进建议

class ReportEvaluation(BaseModel):
    """报告质量评估"""
    is_ready: bool                   # 是否可以输出
    quality_score: float             # 质量评分 0-1
    factual_issues: list[str]        # 事实性问题
    structure_issues: list[str]      # 结构问题
    improvements: list[str]          # 改进建议
    
class CriticFeedback(BaseModel):
    """Critic 综合反馈"""
    iteration: int                   # 当前迭代次数
    phase: str                       # 评估阶段: search/analysis/report
    passed: bool                     # 是否通过
    search_eval: Optional[SearchEvaluation] = None
    analysis_eval: Optional[AnalysisEvaluation] = None
    report_eval: Optional[ReportEvaluation] = None
    action: str                      # 下一步: continue/refine_search/refine_analysis/refine_report/complete
    action_instruction: str          # 具体改进指令
```

---

## Tools 定义

```python
from agno.tools import tool
from semantic_scholar_client import SemanticScholarClient

client = SemanticScholarClient()

@tool
async def search_papers(
    query: str,
    year: str | None = None,
    fields: list[str] | None = None,
    limit: int = 20,
    min_citations: int | None = None
) -> SearchResult:
    """
    搜索学术论文
    
    Args:
        query: 搜索关键词，支持布尔运算 (AND, OR, NOT)
        year: 年份范围，如 "2023-2024" 或 "2020-"
        fields: 研究领域，如 ["Computer Science", "Medicine"]
        limit: 返回数量 (max 100)
        min_citations: 最小引用数过滤
    """
    result = client.search_papers(
        query=query, year=year, 
        fields_of_study=fields,
        limit=limit, 
        min_citation_count=min_citations
    )
    return SearchResult(
        query=query,
        total=result.get("total", 0),
        papers=[Paper(**p) for p in result.get("data", [])]
    )

@tool
async def get_paper(paper_id: str) -> Paper:
    """获取论文详情，支持 DOI/ArXiv/S2 ID"""
    data = client.get_paper_with_tldr(paper_id)
    return Paper(**data)

@tool
async def get_citations(paper_id: str, limit: int = 50) -> list[Paper]:
    """获取引用该论文的文献"""
    result = client.get_paper_citations(paper_id, limit=limit)
    return [Paper(**p["citingPaper"]) for p in result.get("data", [])]

@tool
async def get_references(paper_id: str, limit: int = 50) -> list[Paper]:
    """获取论文的参考文献"""
    result = client.get_paper_references(paper_id, limit=limit)
    return [Paper(**p["citedPaper"]) for p in result.get("data", [])]

@tool
async def get_recommendations(paper_ids: list[str], limit: int = 10) -> list[Paper]:
    """基于论文列表推荐相关文献"""
    result = client.get_recommended_papers_from_list(paper_ids, limit=limit)
    return [Paper(**p) for p in result.get("recommendedPapers", [])]

@tool
async def search_author(name: str, limit: int = 5) -> list[dict]:
    """搜索作者信息"""
    result = client.search_authors(name, limit=limit)
    return result.get("data", [])
```

---

## Agent 定义

```python
from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.models.openai import OpenAIChat
from agno.team import Team

# ========== Searcher Agent ==========
searcher = Agent(
    name="Searcher",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    tools=[search_papers, get_paper, get_citations, get_references, search_author],
    instructions="""你是文献检索专家。职责：
    1. 解析用户查询意图，构建有效搜索策略
    2. 使用多种检索方式获取全面结果
    3. 通过引用网络扩展相关文献
    4. 返回结构化的检索结果""",
    markdown=True
)

# ========== Analyst Agent ==========
analyst = Agent(
    name="Analyst",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    tools=[get_paper, get_recommendations],
    instructions="""你是学术分析专家。职责：
    1. 深度解读论文摘要和TLDR
    2. 识别研究方法、贡献和局限
    3. 发现领域趋势和研究空白
    4. 评估论文相关性和重要性""",
    response_model=AnalysisResult,  # 结构化输出
    markdown=True
)

# ========== Writer Agent ==========
writer = Agent(
    name="Writer",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    instructions="""你是学术写作专家。职责：
    1. 整合检索和分析结果
    2. 生成结构化研究报告
    3. 确保引用准确、逻辑清晰
    4. 提供可操作的研究建议
    
    当收到 Critic 反馈时，根据具体指令修改报告。""",
    response_model=ResearchReport,
    markdown=True
)

# ========== Critic Agent (质量评估) ==========
critic = Agent(
    name="Critic",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    instructions="""你是学术研究质量评估专家。职责：

    【检索评估】评估检索结果是否充分:
    - 数量是否足够 (通常需要 10-30 篇相关论文)
    - 是否覆盖研究问题的各个方面
    - 时间跨度是否合理
    - 是否包含高影响力论文
    - 如不足，提供补充搜索建议
    
    【分析评估】评估分析质量:
    - 论文摘要是否准确反映原文
    - 趋势判断是否有依据
    - 是否遗漏重要观点
    
    【报告评估】评估最终报告:
    - 事实性: 引用是否准确、数据是否正确
    - 完整性: 是否回答了研究问题
    - 逻辑性: 论证是否清晰
    - 可操作性: 建议是否具体
    
    【迭代控制】
    - 最多迭代 3 次
    - 评分 > 0.8 可通过
    - 每次反馈必须给出具体改进指令""",
    response_model=CriticFeedback,
    markdown=True
)

# ========== Coordinator (Team Leader) ==========
deep_scholar = Team(
    name="DeepScholar",
    mode="coordinate",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    members=[searcher, analyst, writer, critic],
    instructions="""你是学术研究协调者，负责调度团队并管理迭代优化流程。

    【标准工作流程】
    1. 理解用户研究需求，确定研究范围
    2. 委派 Searcher 检索文献
    3. 委派 Critic 评估检索结果 → 不足则要求 Searcher 补充
    4. 委派 Analyst 分析论文
    5. 委派 Critic 评估分析质量 → 有问题则要求 Analyst 修正
    6. 委派 Writer 生成报告
    7. 委派 Critic 评估报告质量 → 不达标则要求 Writer 修改
    8. Critic 通过后输出最终报告
    
    【迭代规则】
    - 每个阶段最多迭代 3 次
    - Critic 评分 > 0.8 即可进入下一阶段
    - 迭代时传递 Critic 的具体改进指令给对应 Agent
    
    【上下文管理】
    - 保持对话连贯，支持用户追问
    - 记录迭代历史，避免重复错误""",
    markdown=True,
    show_tool_calls=True
)
```

---

## 使用方式

### 异步流式调用
```python
import asyncio
from deep_scholar import deep_scholar

async def main():
    # 流式输出
    async for chunk in deep_scholar.arun_stream(
        "帮我调研 2024 年 LLM Agent 领域的最新进展，重点关注多智能体协作"
    ):
        print(chunk.content, end="", flush=True)

asyncio.run(main())
```

### 同步调用
```python
from deep_scholar import deep_scholar

response = deep_scholar.run(
    "搜索 Transformer 注意力机制的论文，要求引用数 > 100"
)
print(response.content)
```

### 结构化输出
```python
from deep_scholar import analyst, Paper

# 直接获取结构化分析结果
papers = [Paper(paper_id="...", title="...", ...)]
result: AnalysisResult = analyst.run(
    f"分析以下论文: {papers}",
    response_model=AnalysisResult
)

print(result.key_findings)
print(result.research_gaps)
```

### 迭代过程示例
```python
from deep_scholar import deep_scholar

# 运行时会自动进行迭代优化
# 输出示例:
# 
# [Searcher] 检索 "LLM Agent" 相关论文...
# [Searcher] 找到 25 篇论文
# 
# [Critic] 评估检索结果:
#   - 覆盖度: 0.6 ❌
#   - 缺失: multi-agent cooperation, tool use
#   - 建议: 补充搜索 "multi-agent system" "tool learning"
# 
# [Searcher] 补充检索...
# [Searcher] 新增 12 篇论文
# 
# [Critic] 评估检索结果:
#   - 覆盖度: 0.85 ✓
#   - 进入分析阶段
# 
# [Analyst] 分析 37 篇论文...
# 
# [Critic] 评估分析质量:
#   - 准确性: 0.9 ✓
#   - 进入报告阶段
# 
# [Writer] 生成研究报告...
# 
# [Critic] 评估报告质量:
#   - 质量评分: 0.75 ❌
#   - 问题: 缺少具体数据支撑
#   - 建议: 补充引用统计和关键论文对比
# 
# [Writer] 修改报告...
# 
# [Critic] 评估报告质量:
#   - 质量评分: 0.88 ✓
#   - 通过，输出最终报告

response = deep_scholar.run(
    "调研 2024 年 LLM Agent 最新进展",
    stream=True,
    show_iterations=True  # 显示迭代过程
)
```

---

## 项目结构

```
deep_scholar/
├── __init__.py
├── main.py              # 入口 & CLI
├── config.py            # 配置 (API keys, models)
├── agents/
│   ├── __init__.py
│   ├── searcher.py      # 检索 Agent
│   ├── analyst.py       # 分析 Agent
│   ├── writer.py        # 写作 Agent
│   ├── critic.py        # 质量评估 Agent
│   └── team.py          # Team 组装 + 迭代控制
├── tools/
│   ├── __init__.py
│   └── scholar.py       # Semantic Scholar Tools
├── models/
│   ├── __init__.py
│   └── schemas.py       # Pydantic 数据模型 (含评估模型)
└── tests/
    └── test_agents.py
```

---

## 开发路线

### v0.1 MVP
- [x] Semantic Scholar Tools 封装
- [ ] 4 Agent (Searcher + Analyst + Writer + Critic) 实现
- [ ] Team 协调 + 迭代循环控制
- [ ] 质量评估结构化输出
- [ ] CLI 交互 + 流式输出

### v0.2 增强
- [ ] 会话记忆 (Agno Memory)
- [ ] 迭代历史可视化
- [ ] PDF 全文解析
- [ ] 向量检索增强

### v0.3 完善
- [ ] Web UI (FastAPI + React)
- [ ] 实时迭代进度展示
- [ ] 报告导出 (MD/PDF)
- [ ] 用户反馈干预迭代