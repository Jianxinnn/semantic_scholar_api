"""Searcher Agent - 文献检索专家

设计原则:
- Agent 专注于单一任务，不需要看其他 Agent 的历史
- 由 Team Coordinator 传递必要的上下文
- Agent 内部可以有自己的记忆 (enable_agentic_memory)
"""

from agno.agent import Agent
from agno.models.openai import OpenAILike

from deep_scholar.config import config
from deep_scholar.tools.scholar import (
    search_papers,
    get_paper,
    get_citations,
    get_references,
    get_recommendations,
    search_author,
)

SEARCHER_INSTRUCTIONS = """你是文献检索专家。

**工具**:
- `search_papers(query, year, min_citations, limit)`: 主搜索
- `get_paper(paper_id)`: 获取论文详情
- `get_citations/get_references(paper_id)`: 引用网络
- `get_recommendations(paper_ids)`: 相关推荐
- `search_author(name)`: 搜索作者

**策略**:
1. 先用核心关键词搜索 20-30 篇
2. 找到核心论文后，用引用网络扩展
3. 用 min_citations=100 找经典，year="2023-" 找最新
4. 确保覆盖: 经典+最新+不同子方向

**输出**: 每篇论文含 Paper ID、标题、年份、引用数、TLDR

**注意**: 你只负责检索，不需要分析或评价。检索完成后返回结果即可。"""

searcher = Agent(
    name="Searcher",
    model=OpenAILike(
        id=config.llm_model,
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
    ),
    tools=[search_papers, get_paper, get_citations, get_references, get_recommendations, search_author],
    instructions=SEARCHER_INSTRUCTIONS,
    markdown=True,
    # 不需要 add_history_to_context，由 Team 传递必要上下文
)
