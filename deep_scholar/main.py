"""Deep Scholar CLI

Team 自主决策模式:
- Team Coordinator (LLM) 自动调度 Agent
- 不需要外部 workflow 控制
- session_id 用于跨对话记忆
"""

import sys
from pathlib import Path
import argparse
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).parent.parent))

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

console = Console()

# 会话管理
_current_session_id: str = None


def get_session_id(new: bool = False) -> str:
    """获取或创建会话 ID"""
    global _current_session_id
    if new or _current_session_id is None:
        _current_session_id = str(uuid4())[:8]
        console.print(f"[dim]Session: {_current_session_id}[/dim]")
    return _current_session_id


def run_research(query: str, session_id: str = None, stream: bool = True):
    """执行研究 - Team 自主决策"""
    from deep_scholar.agents.team import deep_scholar
    
    session_id = session_id or get_session_id()
    console.print(Panel(f"[bold blue]🔬 研究: {query}[/bold blue]", border_style="blue"))
    
    if stream:
        # 流式输出
        for chunk in deep_scholar.run(query, session_id=session_id, stream=True):
            if hasattr(chunk, 'content') and chunk.content:
                print(chunk.content, end="", flush=True)
            # 显示 Agent 调用
            if hasattr(chunk, 'event') and chunk.event == 'MemberRunStarted':
                if hasattr(chunk, 'member') and chunk.member:
                    console.print(f"\n[dim]📤 委派: {chunk.member.name}[/dim]")
        print()  # 换行
    else:
        # 非流式
        response = deep_scholar.run(query, session_id=session_id)
        content = response.content if hasattr(response, 'content') else str(response)
        console.print(Markdown(content))


def run_search(query: str, limit: int = 20, year: str = None):
    """仅检索"""
    from deep_scholar.tools.scholar import search_papers
    
    console.print(Panel(f"[bold green]检索: {query}[/bold green]", border_style="green"))
    result = search_papers(query, year=year, limit=limit)
    console.print(Markdown(result))


def run_agent_stream(agent_name: str, query: str, session_id: str = None):
    """单独运行某个 Agent (流式输出)"""
    from deep_scholar.agents.searcher import searcher
    from deep_scholar.agents.analyst import analyst
    from deep_scholar.agents.writer import writer
    from deep_scholar.agents.critic import critic
    
    session_id = session_id or get_session_id()
    
    agents = {
        "searcher": searcher,
        "analyst": analyst,
        "writer": writer,
        "critic": critic,
    }
    
    agent = agents.get(agent_name.lower())
    if not agent:
        console.print(f"[red]未知 Agent: {agent_name}[/red]")
        return
    
    console.print(Panel(f"[bold cyan]{agent_name}: {query}[/bold cyan]", border_style="cyan"))
    
    # 流式输出
    for chunk in agent.run(query, session_id=session_id, stream=True):
        if hasattr(chunk, 'content') and chunk.content:
            print(chunk.content, end="", flush=True)
        # 显示工具调用
        if hasattr(chunk, 'tools') and chunk.tools:
            for tool in chunk.tools:
                if hasattr(tool, 'name'):
                    console.print(f"\n[dim]🔧 {tool.name}[/dim]", end="")
    print()  # 换行


def interactive():
    """交互模式 (with session memory)"""
    # 初始化会话
    session_id = get_session_id(new=True)
    
    console.print(Panel(
        "[bold]Deep Scholar 交互模式[/bold]\n\n"
        "命令:\n"
        "  [cyan]<问题>[/cyan]            - Team 模式 (LLM 自主决策)\n"
        "  [cyan]/workflow <问题>[/cyan]  - Workflow 模式 (确定性流程)\n"
        "  [cyan]/search <关键词>[/cyan]  - 仅检索论文\n"
        "  [cyan]/agent <名称> <问题>[/cyan] - 运行单个 Agent\n"
        "  [cyan]/new[/cyan]              - 开始新会话\n"
        "  [cyan]/session[/cyan]          - 显示当前会话 ID\n"
        "  [cyan]quit[/cyan]              - 退出\n\n"
        "Agents: searcher, analyst, writer, critic\n"
        f"[dim]当前会话: {session_id}[/dim]",
        border_style="blue"
    ))
    
    while True:
        try:
            query = console.input("\n[cyan]> [/cyan]").strip()
            if not query:
                continue
            if query.lower() in ['quit', 'exit', 'q']:
                break
            
            # 解析命令
            if query == "/new":
                session_id = get_session_id(new=True)
                console.print(f"[green]新会话已创建: {session_id}[/green]")
            elif query == "/session":
                console.print(f"[blue]当前会话: {session_id}[/blue]")
            elif query.startswith("/workflow "):
                run_workflow(query[10:])
            elif query.startswith("/search "):
                run_search(query[8:])
            elif query.startswith("/agent "):
                parts = query[7:].split(" ", 1)
                if len(parts) == 2:
                    run_agent_stream(parts[0], parts[1], session_id=session_id)
                else:
                    console.print("[red]用法: /agent <名称> <问题>[/red]")
            else:
                run_research(query, session_id=session_id)
                
        except KeyboardInterrupt:
            console.print("\n[dim]中断 (Ctrl+C)[/dim]")
            continue


def run_workflow(query: str, mode: str = "simple"):
    """运行 Workflow 模式 (确定性流程)"""
    from deep_scholar.workflow import simple_workflow, research_workflow
    from agno.utils.pprint import pprint_run_response
    
    console.print(Panel(f"[bold magenta]📋 Workflow 模式: {query}[/bold magenta]", border_style="magenta"))
    console.print(f"[dim]模式: {mode} (确定性流程，非 LLM 自主决策)[/dim]\n")
    
    workflow = simple_workflow if mode == "simple" else research_workflow
    
    # 流式输出
    for event in workflow.run(input=query, stream=True):
        if hasattr(event, 'content') and event.content:
            print(event.content, end="", flush=True)
        # 显示步骤开始
        if hasattr(event, 'step') and hasattr(event, 'event'):
            if event.event == 'StepStarted':
                console.print(f"\n[dim]📍 步骤: {event.step}[/dim]")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="Deep Scholar - AI 文献研究",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
运行模式:
  Team 模式 (默认):  LLM 自主决策调用哪个 Agent
  Workflow 模式:     代码定义确定性流程

示例:
  python -m deep_scholar.main -q "LLM Agent 研究"           # Team 模式
  python -m deep_scholar.main -q "LLM Agent 研究" --workflow # Workflow 模式
  python -m deep_scholar.main -s "transformer"              # 仅检索
  python -m deep_scholar.main                               # 交互模式
        """
    )
    parser.add_argument("-q", "--query", help="研究问题")
    parser.add_argument("-s", "--search", help="仅检索 (不经过 Agent)")
    parser.add_argument("-a", "--agent", help="直接调用单个 Agent")
    parser.add_argument("-l", "--limit", type=int, default=20, help="检索数量")
    parser.add_argument("--year", help="年份过滤 (如 2023-)")
    parser.add_argument("--workflow", action="store_true", help="使用 Workflow 模式 (确定性流程)")
    parser.add_argument("--workflow-mode", choices=["simple", "full"], default="simple",
                        help="Workflow 模式类型: simple(无评估) / full(带评估)")
    
    args = parser.parse_args()
    
    if args.query:
        if args.workflow:
            run_workflow(args.query, mode=args.workflow_mode)
        else:
            run_research(args.query)
    elif args.search:
        run_search(args.search, args.limit, args.year)
    elif args.agent:
        console.print("[yellow]提示: 使用 -a 需要配合 -q 指定问题[/yellow]")
        console.print("[yellow]例如: python -m deep_scholar.main -a searcher -q '搜索 LLM 论文'[/yellow]")
    else:
        interactive()


if __name__ == "__main__":
    main()
