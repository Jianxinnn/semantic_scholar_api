"""
Deep Scholar Workflow - 确定性工作流模式

与 Team 模式对比:
- Team: LLM 自主决策调用哪个 Agent (灵活但不可预测)
- Workflow: 代码定义步骤顺序 (确定性，可预测)

历史共享:
- add_workflow_history_to_steps=True: 每个 Step 能看到之前 Step 的输出
"""

from agno.workflow import Workflow, Step
from agno.db.sqlite import SqliteDb

from deep_scholar.config import config
from deep_scholar.agents.searcher import searcher
from deep_scholar.agents.analyst import analyst
from deep_scholar.agents.writer import writer
from deep_scholar.agents.critic import critic


# =============================================================================
# 定义 Steps
# =============================================================================

search_step = Step(
    name="search",
    description="检索学术论文",
    agent=searcher,
)

analysis_step = Step(
    name="analysis",
    description="分析论文内容",
    agent=analyst,
)

report_step = Step(
    name="report",
    description="撰写研究报告",
    agent=writer,
)

critic_step = Step(
    name="critic",
    description="评估质量",
    agent=critic,
)


# =============================================================================
# 简单线性 Workflow
# =============================================================================

simple_workflow = Workflow(
    name="SimpleResearchWorkflow",
    description="简单线性研究流程: 检索 → 分析 → 报告",
    db=SqliteDb(db_file=config.db_file),
    steps=[
        search_step,
        analysis_step,
        report_step,
    ],
    # 关键：让每个 Step 能看到之前 Step 的输出
    add_workflow_history_to_steps=True,
)


# =============================================================================
# 带评估的 Workflow
# =============================================================================

research_workflow = Workflow(
    name="ResearchWorkflow",
    description="带质量评估的研究流程: 检索 → 评估 → 分析 → 评估 → 报告 → 评估",
    db=SqliteDb(db_file=config.db_file),
    steps=[
        Step(name="search", agent=searcher),
        Step(name="search_review", agent=critic),
        Step(name="analysis", agent=analyst),
        Step(name="analysis_review", agent=critic),
        Step(name="report", agent=writer),
        Step(name="report_review", agent=critic),
    ],
    # 关键：让每个 Step 能看到之前 Step 的输出
    add_workflow_history_to_steps=True,
)


# =============================================================================
# 便捷函数
# =============================================================================

def run_simple(query: str, stream: bool = True):
    """运行简单工作流"""
    if stream:
        for event in simple_workflow.run(input=query, stream=True):
            yield event
    else:
        return simple_workflow.run(input=query)


def run_research(query: str, stream: bool = True):
    """运行带评估的工作流"""
    if stream:
        for event in research_workflow.run(input=query, stream=True):
            yield event
    else:
        return research_workflow.run(input=query)


# =============================================================================
# CLI 测试
# =============================================================================

if __name__ == "__main__":
    import sys
    from agno.utils.pprint import pprint_run_response
    
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "LLM Agent 最新进展"
    
    print(f"🔬 Workflow 模式研究: {query}\n")
    response = simple_workflow.run(input=query, markdown=True)
    pprint_run_response(response, markdown=True)
