# Deep Scholar - 技术实现

## 技术栈

| 组件 | 选型 |
|------|------|
| Agent 框架 | Agno (async, streaming, structured output) |
| LLM | Claude 3.5 Sonnet / GPT-4o |
| 文献 API | Semantic Scholar API |
| 存储 | PostgreSQL + pgvector |

---

## 数据模型

```python
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class Paper(BaseModel):
    """论文"""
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
    is_sufficient: bool
    coverage_score: float       # 0-1
    relevance_score: float      # 0-1
    missing_aspects: list[str]
    suggested_queries: list[str]
    reason: str

class AnalysisEvaluation(BaseModel):
    """分析质量评估"""
    is_accurate: bool
    depth_score: float          # 0-1
    issues: list[str]
    suggestions: list[str]

class ReportEvaluation(BaseModel):
    """报告质量评估"""
    is_ready: bool
    quality_score: float        # 0-1
    factual_issues: list[str]
    structure_issues: list[str]
    improvements: list[str]

class CriticFeedback(BaseModel):
    """Critic 综合反馈"""
    iteration: int
    phase: str                  # search/analysis/report
    passed: bool
    search_eval: Optional[SearchEvaluation] = None
    analysis_eval: Optional[AnalysisEvaluation] = None
    report_eval: Optional[ReportEvaluation] = None
    action: str                 # continue/refine_search/refine_analysis/refine_report/complete
    action_instruction: str
```

---

## Tools 实现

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
    """搜索学术论文"""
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
    """获取论文详情"""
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

## Agent 实现

```python
from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.team import Team

# ========== Searcher ==========
searcher = Agent(
    name="Searcher",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    tools=[search_papers, get_paper, get_citations, get_references, search_author],
    instructions="""文献检索专家。职责：
    1. 解析查询意图，构建搜索策略
    2. 多种检索方式获取全面结果
    3. 通过引用网络扩展相关文献
    4. 返回结构化检索结果""",
    markdown=True
)

# ========== Analyst ==========
analyst = Agent(
    name="Analyst",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    tools=[get_paper, get_recommendations],
    instructions="""学术分析专家。职责：
    1. 深度解读论文摘要和 TLDR
    2. 识别研究方法、贡献和局限
    3. 发现领域趋势和研究空白
    4. 评估论文相关性和重要性""",
    response_model=AnalysisResult,
    markdown=True
)

# ========== Writer ==========
writer = Agent(
    name="Writer",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    instructions="""学术写作专家。职责：
    1. 整合检索和分析结果
    2. 生成结构化研究报告
    3. 确保引用准确、逻辑清晰
    4. 提供可操作的研究建议
    
    根据 Critic 反馈修改报告。""",
    response_model=ResearchReport,
    markdown=True
)

# ========== Critic ==========
critic = Agent(
    name="Critic",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    instructions="""质量评估专家。

    【检索评估】
    - 数量足够 (10-30 篇)
    - 覆盖各方面
    - 时间跨度合理
    - 包含高影响力论文
    
    【分析评估】
    - 摘要准确反映原文
    - 趋势判断有依据
    - 无遗漏重要观点
    
    【报告评估】
    - 事实性: 引用准确
    - 完整性: 回答研究问题
    - 逻辑性: 论证清晰
    - 可操作: 建议具体
    
    【迭代控制】
    - 最多 3 次迭代
    - 评分 > 0.8 通过
    - 给出具体改进指令""",
    response_model=CriticFeedback,
    markdown=True
)

# ========== Team ==========
deep_scholar = Team(
    name="DeepScholar",
    mode="coordinate",
    model=Claude(id="claude-3-5-sonnet-20241022"),
    members=[searcher, analyst, writer, critic],
    instructions="""学术研究协调者。

    【工作流程】
    1. 理解研究需求
    2. Searcher 检索 → Critic 评估 → 不足则补充
    3. Analyst 分析 → Critic 评估 → 有问题则修正
    4. Writer 报告 → Critic 评估 → 不达标则修改
    5. 通过后输出
    
    【迭代规则】
    - 每阶段最多 3 次
    - 评分 > 0.8 进入下一阶段
    - 传递 Critic 改进指令""",
    markdown=True,
    show_tool_calls=True
)
```

---

## 使用示例

### 异步流式调用
```python
import asyncio
from deep_scholar import deep_scholar

async def main():
    async for chunk in deep_scholar.arun_stream(
        "帮我调研 2024 年 LLM Agent 领域的最新进展"
    ):
        print(chunk.content, end="", flush=True)

asyncio.run(main())
```

### 同步调用
```python
response = deep_scholar.run(
    "搜索 Transformer 注意力机制的论文，引用数 > 100"
)
print(response.content)
```

### 显示迭代过程
```python
response = deep_scholar.run(
    "调研 2024 年 LLM Agent 最新进展",
    stream=True,
    show_iterations=True
)
```

---

## 开发路线

### v0.1 MVP ✅ 已完成
- [x] Semantic Scholar Tools 封装 (6个工具)
- [x] 4 Agent 实现 (Searcher, Analyst, Writer, Critic)
- [x] Team 协调 + 迭代循环
- [x] Critic 质量评估
- [x] CLI 交互 (交互模式/命令行模式)
- [x] Workflow 工作流管理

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
