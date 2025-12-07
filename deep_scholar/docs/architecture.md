# Deep Scholar 架构设计文档

> 基于 Agno 框架的多智能体学术研究系统

## 1. 设计理念

### 1.1 核心原则

| 原则 | 说明 |
|------|------|
| **LLM 自主决策** | Team Coordinator 由 LLM 决定调用哪个 Agent，而非程序硬编码流程 |
| **Agent 职责单一** | 每个 Agent 专注于单一任务，不需要了解其他 Agent 的内部细节 |
| **上下文精简** | Coordinator 只传递必要的摘要信息，避免上下文冗余 |
| **记忆分层** | Team 级别记忆用于跨会话，Agent 无独立记忆 |

### 1.2 与传统设计的对比

```
┌─────────────────────────────────────────────────────────────────────┐
│                     传统设计 (有问题)                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   workflow.py ──程序控制──> Agent1 ──> Agent2 ──> Agent3            │
│        ↑                                                            │
│        │ 代码决定流程，LLM 只是执行者                                │
│        │                                                            │
│   问题:                                                             │
│   1. 所有 Agent 共享 session history (冗余)                         │
│   2. 流程固定，无法动态调整                                          │
│   3. LLM 无法发挥自主决策能力                                        │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

                              ↓ 重构

┌─────────────────────────────────────────────────────────────────────┐
│                     新设计 (Team 自主决策)                           │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│                  ┌──────────────────────┐                           │
│                  │  Team Coordinator    │                           │
│                  │  (LLM 自主决策)       │                           │
│                  │  enable_user_memories│  ← 只有 Team 有记忆        │
│                  └──────────┬───────────┘                           │
│                             │                                       │
│         ┌──────────┬────────┼────────┬──────────┐                   │
│         ↓          ↓        ↓        ↓          ↓                   │
│   ┌──────────┐ ┌────────┐ ┌──────┐ ┌──────┐                         │
│   │ Searcher │ │Analyst │ │Writer│ │Critic│                         │
│   │ 无记忆   │ │ 无记忆 │ │无记忆│ │无记忆│  ← Agent 专注单任务      │
│   └──────────┘ └────────┘ └──────┘ └──────┘                         │
│         ↑          ↑        ↑        ↑                              │
│         └──────────┴────────┴────────┘                              │
│                     │                                               │
│          Coordinator 传递必要上下文                                  │
│          (只传摘要，不传全部历史)                                    │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 2. 系统架构

### 2.1 组件结构

```
deep_scholar/
├── agents/
│   ├── team.py          # Team Coordinator (核心)
│   ├── searcher.py      # 文献检索 Agent
│   ├── analyst.py       # 学术分析 Agent
│   ├── writer.py        # 报告撰写 Agent
│   └── critic.py        # 质量评估 Agent
├── tools/
│   └── scholar.py       # Semantic Scholar API 工具
├── models/
│   └── schemas.py       # Pydantic 数据模型
├── config.py            # 配置管理
├── main.py              # CLI 入口
└── data/
    └── deep_scholar.db  # SQLite 记忆存储
```

### 2.2 Agent 定义

#### Searcher (文献检索)
```python
searcher = Agent(
    name="Searcher",
    model=OpenAILike(...),
    tools=[search_papers, get_paper, get_citations, get_references, get_recommendations, search_author],
    instructions="...",
    markdown=True,
    # 无 db, 无 add_history_to_context
)
```

**职责**: 接收检索任务，调用工具搜索论文，返回论文列表  
**输入**: 研究问题或检索指令  
**输出**: 论文列表 (ID, 标题, 年份, 引用数, TLDR)

#### Analyst (学术分析)
```python
analyst = Agent(
    name="Analyst",
    model=OpenAILike(...),
    tools=[get_paper, get_recommendations],
    instructions="...",
    markdown=True,
)
```

**职责**: 分析论文集合，提炼关键洞察  
**输入**: 论文列表 (由 Coordinator 传递)  
**输出**: 分析结果 (领域概述、关键发现、趋势、空白)

#### Writer (报告撰写)
```python
writer = Agent(
    name="Writer",
    model=OpenAILike(...),
    instructions="...",
    markdown=True,
)
```

**职责**: 生成结构化研究报告  
**输入**: 分析结果 (由 Coordinator 传递)  
**输出**: 完整研究报告

#### Critic (质量评估)
```python
critic = Agent(
    name="Critic",
    model=OpenAILike(...),
    instructions="...",
    markdown=True,
)
```

**职责**: 评估各阶段产出质量  
**输入**: 任何阶段的输出  
**输出**: 评分 (0-1) + 反馈 + 改进建议

### 2.3 Team Coordinator

```python
deep_scholar = Team(
    name="DeepScholar",
    model=OpenAILike(...),
    members=[searcher, analyst, writer, critic],
    instructions=COORDINATOR_INSTRUCTIONS,
    markdown=True,
    db=SqliteDb(db_file="deep_scholar.db"),
    enable_user_memories=True,  # Team 级别记忆
)
```

**核心职责**:
1. 理解用户研究需求
2. 自主决定调用哪个 Agent
3. 传递必要的上下文给 Agent (摘要，非全部历史)
4. 根据 Critic 反馈决定是否迭代
5. 记录关键决策到 Team 记忆

---

## 3. 记忆与历史共享系统

### 3.1 关键配置

| 配置 | 作用 | 使用场景 |
|------|------|----------|
| `share_member_interactions=True` | **当前 run 内**，成员间共享交互 | Critic 需要看到 Searcher 的输出 |
| `add_history_to_context=True` | Team 能看到之前的对话 | 多轮对话保持上下文 |
| `add_team_history_to_members=True` | 成员能看到 Team 历史 | 成员需要了解整体进度 |
| `enable_user_memories=True` | 跨会话记住用户偏好 | 长期用户记忆 |
| `show_members_responses=True` | 显示成员响应 | 调试和透明度 |

### 3.2 Team 配置示例

```python
deep_scholar = Team(
    name="DeepScholar",
    members=[searcher, analyst, writer, critic],
    db=SqliteDb(db_file="deep_scholar.db"),
    
    # 1. Team 历史 - Coordinator 看到之前对话
    add_history_to_context=True,
    num_history_runs=3,
    
    # 2. 成员交互共享 - 关键！让 Critic 看到 Searcher 输出
    share_member_interactions=True,
    show_members_responses=True,
    
    # 3. Team 历史发送给成员
    add_team_history_to_members=True,
    num_team_history_runs=2,
    
    # 4. 用户记忆 - 跨会话
    enable_user_memories=True,
)
```

### 3.3 信息流 (share_member_interactions=True)

```
用户输入 "研究 LLM Agent 进展"
         │
         ↓
┌─────────────────────────────────────────────────────────────┐
│ Team Coordinator                                            │
│ 决策: 委派 Searcher 检索论文                                 │
└─────────────────────────────────────────────────────────────┘
         │
         ↓
┌─────────────────────────────────────────────────────────────┐
│ Searcher Agent                                              │
│ 调用 search_papers, get_paper 等工具                        │
│ 返回: 25 篇论文列表 (带详细信息)                             │
└─────────────────────────────────────────────────────────────┘
         │
         │  ┌──────────────────────────────────────────────┐
         │  │ share_member_interactions=True               │
         │  │                                              │
         │  │ <member_interaction_context>                 │
         │  │ - Member: Searcher                           │
         │  │ - Task: 检索论文                              │
         │  │ - Response: [25篇论文列表...]                 │
         │  │ </member_interaction_context>                │
         │  └──────────────────────────────────────────────┘
         │       ↓ (自动共享给后续成员)
         ↓
┌─────────────────────────────────────────────────────────────┐
│ Critic Agent                                                │
│                                                             │
│ 收到上下文:                                                 │
│ - 原始任务                                                  │
│ - Searcher 的完整输出 (25篇论文)  ← 通过 member_interaction │
│                                                             │
│ 可以准确评估论文数量、质量、覆盖度                            │
└─────────────────────────────────────────────────────────────┘
         │
         ↓
     (继续流程，Analyst 也能看到 Searcher 和 Critic 的输出)
```

### 3.4 避免上下文冗余

**错误做法**:
```python
# 所有 Agent 共享全部历史 (不推荐)
agent = Agent(
    db=shared_db,
    add_history_to_context=True,  # ❌ Agent 级别会导致冗余
    num_history_runs=5,
)
```

**正确做法**:
```python
# Agent 无历史，由 Coordinator 传递必要信息
agent = Agent(
    # 无 db
    # 无 add_history_to_context
)

# Team 有记忆
team = Team(
    db=db,
    enable_user_memories=True,  # ✅ 只有 Team 有记忆
)
```

### 3.5 存储架构

```
deep_scholar/data/deep_scholar.db (SQLite)
├── agno_sessions        # 会话历史表
│   ├── session_id       # 会话标识
│   ├── team_id          # Team 标识
│   ├── created_at       # 创建时间
│   └── session_data     # 完整会话数据 (JSON)
│       ├── messages     # 消息历史
│       ├── member_runs  # 成员执行记录
│       └── metadata     # 元数据
│
└── agno_memories        # 用户记忆表
    ├── memory_id        # 记忆 ID
    ├── memory           # 记忆内容
    ├── topics           # 相关主题
    ├── user_id          # 用户标识
    ├── team_id          # Team 标识
    └── updated_at       # 更新时间
```

### 3.6 各组件信息可见性详解

#### Team Coordinator 能看到的信息

| 信息类型 | 来源 | 配置 |
|----------|------|------|
| 用户当前输入 | 直接接收 | - |
| 历史对话 (最近 3 轮) | `agno_sessions` | `add_history_to_context=True` |
| 成员交互 (当前 run) | 实时 | `share_member_interactions=True` |
| 用户长期记忆 | `agno_memories` | `enable_user_memories=True` |
| 成员响应 | 实时 | `show_members_responses=True` |

```
Coordinator 的上下文构成:
┌────────────────────────────────────────────────────────────────┐
│ <system_prompt>                                                │
│   你是 Deep Scholar 学术研究协调者...                           │
│ </system_prompt>                                               │
│                                                                │
│ <user_memories>                                                │
│   - 用户偏好中文输出                                            │
│   - 用户关注蛋白质设计领域                                       │
│ </user_memories>                                               │
│                                                                │
│ <team_history_context>                                         │
│   [run-1] input: 搜索 LLM 论文                                 │
│   [run-1] response: 找到 20 篇论文...                          │
│ </team_history_context>                                        │
│                                                                │
│ <member_interaction_context>                                   │
│   - Member: Searcher                                           │
│   - Task: 检索 protein de novo design 论文                     │
│   - Response: [25 篇论文列表...]                               │
│ </member_interaction_context>                                  │
│                                                                │
│ <current_input>                                                │
│   研究 protein 从头设计最新进展                                 │
│ </current_input>                                               │
└────────────────────────────────────────────────────────────────┘
```

#### Agent (Searcher/Analyst/Writer/Critic) 能看到的信息

| 信息类型 | 来源 | 配置 |
|----------|------|------|
| 当前任务 | Coordinator 委派 | - |
| Team 历史 (最近 2 轮) | `agno_sessions` | `add_team_history_to_members=True` |
| 其他成员交互 (当前 run) | 实时 | `share_member_interactions=True` |
| 自己的工具调用结果 | 实时 | - |

```
Agent (如 Critic) 的上下文构成:
┌────────────────────────────────────────────────────────────────┐
│ <system_prompt>                                                │
│   你是质量评估专家...                                           │
│ </system_prompt>                                               │
│                                                                │
│ <team_history_context>                                         │
│   [run-1] 用户问: 搜索 LLM 论文                                │
│   [run-1] 结果: 完成检索并生成报告                              │
│ </team_history_context>                                        │
│                                                                │
│ <member_interaction_context>                                   │
│   - Member: Searcher                                           │
│   - Task: 检索 protein de novo design 论文                     │
│   - Response:                                                  │
│     1. RFdiffusion (Watson, 2023) - 440 citations              │
│     2. ProtGPT2 (Ferruz, 2022) - 666 citations                 │
│     ... (共 25 篇)                                              │
│ </member_interaction_context>                                  │
│                                                                │
│ <current_task>                                                 │
│   评估以上检索结果的质量                                        │
│ </current_task>                                                │
└────────────────────────────────────────────────────────────────┘
```

### 3.7 信息共享模式对比

| 共享模式 | 范围 | 时效性 | 用途 |
|----------|------|--------|------|
| `share_member_interactions` | 当前 run 内所有成员 | 实时 | Critic 看 Searcher 输出 |
| `add_team_history_to_members` | Team → 成员 | 跨 run | 成员了解历史进度 |
| `add_history_to_context` | Team 自身 | 跨 run | 多轮对话上下文 |
| `enable_user_memories` | Team 级别 | 跨 session | 用户偏好记忆 |

### 3.8 Session 与 Memory 的区别

```
┌─────────────────────────────────────────────────────────────────────┐
│                        存储层次结构                                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   Session (会话)                    Memory (记忆)                   │
│   ─────────────                    ────────────                    │
│   - 单次对话的完整记录               - 提取的关键信息                 │
│   - 包含所有消息                    - 用户偏好、重要结论              │
│   - 按 session_id 隔离              - 跨 session 共享                │
│   - 用于: 多轮对话上下文             - 用于: 长期个性化               │
│                                                                     │
│   示例:                             示例:                           │
│   session_id="abc123"               memory:                         │
│   messages=[                          "用户偏好中文输出"              │
│     "用户: 搜索蛋白质设计论文",        "用户关注 AI+生物 交叉领域"      │
│     "助手: 找到 25 篇...",            "用户是研究生"                  │
│     "用户: 分析这些论文",                                            │
│     "助手: 分析结果..."                                              │
│   ]                                                                 │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### 3.9 Workflow 模式的历史共享

Workflow 模式使用不同的配置:

```python
workflow = Workflow(
    name="ResearchWorkflow",
    db=SqliteDb(db_file="deep_scholar.db"),
    steps=[search_step, analysis_step, report_step],
    
    # 关键：让每个 Step 能看到之前 Step 的输出
    add_workflow_history_to_steps=True,
)
```

```
Workflow 信息流:
┌────────────────────────────────────────────────────────────────┐
│ Step 1: Searcher                                               │
│   输入: 用户问题                                                │
│   输出: 25 篇论文                                               │
└────────────────────────────────────────────────────────────────┘
         │
         ↓ <workflow_history_context>
┌────────────────────────────────────────────────────────────────┐
│ Step 2: Analyst                                                │
│   输入:                                                        │
│     - 用户问题                                                  │
│     - <workflow_history_context>                               │
│         Step 1 (Searcher) 输出: 25 篇论文...                   │
│       </workflow_history_context>                              │
│   输出: 分析结果                                                │
└────────────────────────────────────────────────────────────────┘
         │
         ↓ <workflow_history_context>
┌────────────────────────────────────────────────────────────────┐
│ Step 3: Writer                                                 │
│   输入:                                                        │
│     - 用户问题                                                  │
│     - <workflow_history_context>                               │
│         Step 1 (Searcher) 输出: 25 篇论文...                   │
│         Step 2 (Analyst) 输出: 分析结果...                     │
│       </workflow_history_context>                              │
│   输出: 研究报告                                                │
└────────────────────────────────────────────────────────────────┘
```

### 3.10 信息可见性总结表

| 组件 | 用户输入 | 当前 run 成员交互 | 历史对话 | 用户记忆 | 工具调用 |
|------|---------|------------------|----------|----------|----------|
| **Team Coordinator** | ✅ | ✅ (share_member_interactions) | ✅ (最近3轮) | ✅ | ❌ |
| **Searcher** | ✅ (任务) | ✅ | ✅ (Team历史2轮) | ❌ | ✅ (自己的) |
| **Analyst** | ✅ (任务) | ✅ (看到Searcher输出) | ✅ (Team历史2轮) | ❌ | ✅ (自己的) |
| **Writer** | ✅ (任务) | ✅ (看到Searcher+Analyst) | ✅ (Team历史2轮) | ❌ | ❌ |
| **Critic** | ✅ (任务) | ✅ (看到待评估内容) | ✅ (Team历史2轮) | ❌ | ❌ |

### 3.11 配置速查

```python
# Team 完整配置
Team(
    db=SqliteDb(db_file="deep_scholar.db"),  # 必须：存储后端
    
    # 当前 run 内共享
    share_member_interactions=True,  # 成员间共享交互 (关键!)
    show_members_responses=True,     # 显示成员响应
    
    # 跨 run 历史
    add_history_to_context=True,     # Team 看历史
    num_history_runs=3,              # 保留轮数
    
    # Team 历史给成员
    add_team_history_to_members=True,
    num_team_history_runs=2,
    
    # 跨 session 记忆
    enable_user_memories=True,
)

# Workflow 完整配置
Workflow(
    db=SqliteDb(db_file="deep_scholar.db"),
    
    # Step 间共享
    add_workflow_history_to_steps=True,  # 关键!
)
```

---

## 4. 工作流程

### 4.1 LLM 自主决策流程

```
用户: "研究 protein 从头设计最新进展"
         │
         ↓
┌─────────────────────────────────────────────────────────────┐
│ Team Coordinator 决策                                       │
│                                                             │
│ 思考: 这是一个研究任务，需要:                                │
│ 1. 先检索论文 → 委派 Searcher                               │
│ 2. 检索完成后评估 → 委派 Critic                             │
│ 3. 如果通过，分析 → 委派 Analyst                            │
│ 4. 分析完成后评估 → 委派 Critic                             │
│ 5. 如果通过，写报告 → 委派 Writer                           │
│ 6. 报告完成后评估 → 委派 Critic                             │
│ 7. 输出最终报告                                             │
└─────────────────────────────────────────────────────────────┘
```

### 4.2 迭代优化

```
Searcher 返回 10 篇论文
         │
         ↓
Critic 评估: 0.6 分，不通过
反馈: "论文数量不足，缺少经典论文"
         │
         ↓
Coordinator 决策: 让 Searcher 重新检索
传递: "补充检索，增加高引论文，目标 25 篇"
         │
         ↓
Searcher 返回 28 篇论文
         │
         ↓
Critic 评估: 0.85 分，通过
         │
         ↓
Coordinator 决策: 进入分析阶段
```

---

## 5. 使用方式

### 5.1 命令行

```bash
# Team 自主决策
python -m deep_scholar.main -q "LLM Agent 研究进展"

# 仅检索
python -m deep_scholar.main -s "transformer attention"

# 交互模式
python -m deep_scholar.main
```

### 5.2 代码调用

```python
from deep_scholar import research, deep_scholar

# 便捷函数
result = research("LLM Agent 最新进展")
print(result)

# 直接使用 Team (流式)
for chunk in deep_scholar.run("研究问题", stream=True):
    if chunk.content:
        print(chunk.content, end="", flush=True)
```

### 5.3 交互模式命令

```
> 研究 protein 设计        # Team 自主决策
> /search transformer      # 仅检索
> /agent searcher 搜索10篇 # 直接调用 Agent
> /new                     # 新会话
> /session                 # 显示会话 ID
> quit                     # 退出
```

---

## 6. 配置说明

### 6.1 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_BASE_URL` | LLM API 地址 | - |
| `LLM_API_KEY` | LLM API Key | - |
| `LLM_MODEL` | 模型 ID | `qwen3-coder-plus` |
| `Semantic_Search_API_KEY` | Semantic Scholar API Key | - |
| `DB_FILE` | SQLite 数据库路径 | `data/deep_scholar.db` |

### 6.2 config.py

```python
@dataclass
class Config:
    # LLM
    llm_base_url: str = os.getenv("LLM_BASE_URL", "...")
    llm_api_key: str = os.getenv("LLM_API_KEY", "...")
    llm_model: str = os.getenv("LLM_MODEL", "qwen3-coder-plus")
    
    # Database
    db_file: str = os.getenv("DB_FILE", "data/deep_scholar.db")
    
    # Iteration
    max_iterations: int = 3
    quality_threshold: float = 0.8
```

---

## 7. 双模式架构

Deep Scholar 同时支持两种运行模式，用户可根据需求选择。

### 7.1 Team 模式 (默认)

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Team 模式 (LLM 自主决策)                         │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   用户输入 → Team Coordinator (LLM) → 自主决定调用 Agent             │
│                     ↓                                               │
│              Searcher / Analyst / Writer / Critic                   │
│                     ↓                                               │
│              LLM 评估结果，决定下一步                                 │
│                     ↓                                               │
│              输出最终报告                                            │
│                                                                     │
│   特点: 灵活、智能、但不可预测                                       │
└─────────────────────────────────────────────────────────────────────┘
```

### 7.2 Workflow 模式 (可选)

```
┌─────────────────────────────────────────────────────────────────────┐
│                  Workflow 模式 (确定性流程)                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   用户输入 → Step 1: Searcher → Step 2: Analyst → Step 3: Writer    │
│                                                                     │
│   或带评估:                                                         │
│   用户输入 → Searcher → Critic → Analyst → Critic → Writer → Critic │
│                                                                     │
│   或带迭代:                                                         │
│   用户输入 → Loop[Searcher + Critic] → Loop[Analyst + Critic] → ... │
│                                                                     │
│   特点: 可预测、可重复、有审计轨迹                                   │
└─────────────────────────────────────────────────────────────────────┘
```

### 7.3 Workflow 实现

```python
from agno.workflow import Workflow, Step, Loop

# 简单线性流程
simple_workflow = Workflow(
    name="SimpleResearchWorkflow",
    steps=[
        Step(agent=searcher),
        Step(agent=analyst),
        Step(agent=writer),
    ],
)

# 带评估的流程
research_workflow = Workflow(
    name="ResearchWorkflow",
    steps=[
        Step(agent=searcher),
        Step(agent=critic),   # 评估检索
        Step(agent=analyst),
        Step(agent=critic),   # 评估分析
        Step(agent=writer),
        Step(agent=critic),   # 评估报告
    ],
)

# 带迭代的流程 (每阶段最多 3 次)
iterative_workflow = Workflow(
    name="IterativeWorkflow",
    steps=[
        Loop(steps=[searcher, critic], max_iterations=3, condition=is_passed),
        Loop(steps=[analyst, critic], max_iterations=3, condition=is_passed),
        Loop(steps=[writer, critic], max_iterations=3, condition=is_passed),
    ],
)
```

### 7.4 两种模式对比

| 特性 | Team 模式 | Workflow 模式 |
|------|-----------|---------------|
| **流程控制** | LLM 自主决策 | 代码预定义 |
| **灵活性** | 高 (可动态调整) | 低 (固定流程) |
| **可预测性** | 低 | 高 |
| **可重复性** | 不确定 | 确定 |
| **审计轨迹** | 依赖 LLM 输出 | 清晰的步骤记录 |
| **适用场景** | 探索性研究 | 标准化流程 |
| **错误处理** | LLM 决定重试 | 代码控制重试 |

### 7.5 使用方式

```bash
# Team 模式 (默认)
python -m deep_scholar.main -q "LLM Agent 研究"

# Workflow 模式
python -m deep_scholar.main -q "LLM Agent 研究" --workflow

# Workflow 带评估
python -m deep_scholar.main -q "LLM Agent 研究" --workflow --workflow-mode full

# 交互模式
> 研究 protein 设计        # Team 模式
> /workflow 研究 protein   # Workflow 模式
```

---

## 8. 版本历史

| 版本 | 日期 | 变更 |
|------|------|------|
| v0.1 | 2024-12 | 初始版本，基础 Agent 实现 |
| v0.2 | 2024-12 | 重构为 Team 自主决策架构，移除冗余 |
| v0.3 | 2024-12 | 新增 Workflow 模式，支持双模式运行 |
| v0.4 | 2024-12 | 完善记忆共享机制，添加 share_member_interactions |
