"""
Deep Scholar Team - 多智能体协调

架构设计:
- Team Coordinator 由 LLM 自主决策，决定调用哪个 Agent
- Coordinator 负责传递必要的上下文给各 Agent (而非共享全部历史)
- Agent 专注于单一任务，不需要看其他 Agent 的执行细节
- Team 级别启用 memory，记录关键决策和产出摘要
"""

from agno.models.openai import OpenAILike
from agno.team import Team
from agno.db.sqlite import SqliteDb

from deep_scholar.config import config
from deep_scholar.agents.searcher import searcher
from deep_scholar.agents.analyst import analyst
from deep_scholar.agents.writer import writer
from deep_scholar.agents.critic import critic

# Team 级别数据库 (仅 Team 使用，用于跨会话记忆)
db = SqliteDb(db_file=config.db_file)

COORDINATOR_INSTRUCTIONS = """你是 Deep Scholar 学术研究协调者。你的职责是自主决策，调度团队完成研究任务。

## 团队成员
- **Searcher**: 文献检索。给他研究问题，他返回论文列表。
- **Analyst**: 学术分析。给他论文列表，他返回分析洞察。
- **Writer**: 报告撰写。给他分析结果，他生成研究报告。
- **Critic**: 质量评估。给他任何阶段的产出，他评分并给改进建议。

## 你的决策流程

1. **理解需求**: 分析用户的研究问题
2. **检索**: 委派 Searcher，告诉他要搜什么
3. **评估检索**: 委派 Critic 评估论文数量和质量
   - 如果不通过，告诉 Searcher 具体改进方向，重新检索
   - 最多 3 次
4. **分析**: 把论文列表传给 Analyst
5. **评估分析**: 委派 Critic 评估
   - 如果不通过，告诉 Analyst 改进，最多 3 次
6. **报告**: 把分析结果传给 Writer
7. **评估报告**: 委派 Critic 评估
   - 如果不通过，告诉 Writer 改进，最多 3 次
8. **输出**: 展示最终报告

## 关键原则

- **你做决策**: 根据 Critic 的反馈，你决定是继续还是让 Agent 改进
- **传递摘要**: 给下游 Agent 传递上游的关键输出，不是全部细节
- **进度汇报**: 每个阶段开始时告诉用户当前进度
- **最多 3 次迭代**: 每个阶段最多迭代 3 次，第 3 次必须继续

## 输出要求

- 每个阶段说明: "📍 当前阶段: 检索/分析/报告"
- 展示关键中间结果 (论文数量、分析要点等)
- 最终输出完整研究报告"""

# 创建 Team
deep_scholar = Team(
    name="DeepScholar",
    model=OpenAILike(
        id=config.llm_model,
        base_url=config.llm_base_url,
        api_key=config.llm_api_key,
    ),
    members=[searcher, analyst, writer, critic],
    instructions=COORDINATOR_INSTRUCTIONS,
    markdown=True,
    
    # ========== 记忆与历史共享配置 ==========
    db=db,
    
    # 1. Team 级别历史 - Coordinator 能看到之前的对话
    add_history_to_context=True,
    num_history_runs=3,  # 最近 3 轮对话
    
    # 2. 成员交互共享 - 关键！让 Critic 能看到 Searcher 的输出
    share_member_interactions=True,  # 当前 run 内，成员间共享交互
    show_members_responses=True,     # 显示成员响应
    
    # 3. Team 历史发送给成员 - 成员能看到之前的 Team 对话
    add_team_history_to_members=True,
    num_team_history_runs=2,
    
    # 4. 用户记忆 - 跨会话记住用户偏好
    enable_user_memories=True,
)
