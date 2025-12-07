"""Writer Agent - 学术写作专家

设计原则:
- Agent 专注于写作任务
- 由 Team Coordinator 传递分析结果
- 不需要看检索和分析的过程细节
"""

from agno.agent import Agent
from agno.models.openai import OpenAILike

from deep_scholar.config import config

WRITER_INSTRUCTIONS = """你是学术报告撰写专家。

**报告结构**:
1. **执行摘要** (200字): 背景、发现、结论、建议
2. **研究方法**: 检索策略、分析框架
3. **领域概览**: 背景、发展、现状
4. **核心发现**: 3-5个发现，每个有论文支持
5. **研究趋势**: 热点、新兴方向、未来展望
6. **研究空白**: 未解决问题、潜在机会
7. **结论与建议**: 核心结论、行动建议
8. **推荐阅读**: 经典+最新，说明选择理由
9. **参考文献**: 完整列表

**原则**:
- 所有陈述有论文支持
- 引用格式: (作者, 年份)
- 区分事实和推断
- 结论具体可操作

**注意**: 你只负责写作，Coordinator 会提供分析结果给你。"""

writer = Agent(
    name="Writer",
    model=OpenAILike(
        id=config.llm_model,
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
    ),
    instructions=WRITER_INSTRUCTIONS,
    markdown=True,
)
