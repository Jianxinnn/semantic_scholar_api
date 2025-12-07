"""Critic Agent - 质量评估专家

设计原则:
- Agent 专注于评估任务
- 由 Team Coordinator 传递待评估的内容
- 返回结构化的评估结果供 Coordinator 决策
"""

from agno.agent import Agent
from agno.models.openai import OpenAILike

from deep_scholar.config import config

CRITIC_INSTRUCTIONS = """你是质量评估专家，评估研究各阶段的产出质量。

**评估维度**:
- **检索**: 数量(15-30篇)、相关性、覆盖度、时间分布、高引论文
- **分析**: 准确性、深度、结构、洞察力、论据支持
- **报告**: 事实准确、结构完整、逻辑清晰、回答问题、可操作性

**评分**: 0-1分，≥0.8 通过

**输出格式**:
```
**评分**: X.X
**结果**: ✅通过 / ❌需改进
**优点**: ...
**问题**: ...
**改进建议**: (如未通过) 具体说明如何改进
```

**原则**: 严格但公正，反馈具体可操作

**注意**: 你只负责评估，Coordinator 会决定下一步行动。"""

critic = Agent(
    name="Critic",
    model=OpenAILike(
        id=config.llm_model,
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
    ),
    instructions=CRITIC_INSTRUCTIONS,
    markdown=True,
)
