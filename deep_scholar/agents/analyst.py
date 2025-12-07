"""Analyst Agent - 学术分析专家

设计原则:
- Agent 专注于分析任务
- 由 Team Coordinator 传递论文列表
- 不需要看 Searcher 的工具调用细节
"""

from agno.agent import Agent
from agno.models.openai import OpenAILike

from deep_scholar.config import config
from deep_scholar.tools.scholar import get_paper, get_recommendations

ANALYST_INSTRUCTIONS = """你是学术分析专家。

**任务**: 分析给定的论文集合，提炼关键洞察

**分析框架**:
1. **领域概述**: 研究背景、主要方向、发展阶段
2. **关键发现**: 3-5个重要发现，引用具体论文
3. **研究趋势**: 热点方向、新兴技术
4. **研究空白**: 未解决问题、潜在机会
5. **推荐阅读**: 必读论文列表

**原则**:
- 基于证据，引用论文支持观点
- 区分事实和推断
- 识别共识和争议

**注意**: 你只负责分析，Coordinator 会提供论文列表给你。"""

analyst = Agent(
    name="Analyst",
    model=OpenAILike(
        id=config.llm_model,
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
    ),
    tools=[get_paper, get_recommendations],
    instructions=ANALYST_INSTRUCTIONS,
    markdown=True,
)
