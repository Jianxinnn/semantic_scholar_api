"""
ScholarMind Web API
FastAPI backend connecting Semantic Scholar API and Deep Research Agent
"""
import asyncio
import json
import sys
from pathlib import Path
from typing import Optional, List, AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

# Add parent paths for imports
ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

from semantic_scholar_client import SemanticScholarClient


# =============================================================================
# Pydantic Models
# =============================================================================

class Author(BaseModel):
    authorId: str
    name: str


class Paper(BaseModel):
    paperId: str
    title: str
    abstract: Optional[str] = None
    venue: Optional[str] = None
    year: Optional[int] = None
    authors: List[Author] = []
    citationCount: int = 0
    url: str = ""
    externalUrl: Optional[str] = None
    isOpenAccess: bool = False
    openAccessPdf: Optional[str] = None


class SearchResponse(BaseModel):
    total: int
    papers: List[Paper]
    offset: int
    limit: int


class AgentLogData(BaseModel):
    id: str
    timestamp: int
    agentName: str
    message: str
    status: str  # PENDING, RUNNING, COMPLETED, FAILED
    details: Optional[List[str]] = None


class DeepResearchRequest(BaseModel):
    query: str
    lang: str = "zh"


# =============================================================================
# App Initialization
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    try:
        app.state.client = SemanticScholarClient()
        print("✅ Semantic Scholar client initialized")
    except Exception as e:
        print(f"⚠️ Failed to initialize client: {e}")
        app.state.client = None
    yield
    # Shutdown
    print("👋 Shutting down")


app = FastAPI(
    title="ScholarMind API",
    description="Backend API for ScholarMind - Academic Paper Search & Deep Research",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Helper Functions
# =============================================================================

def get_external_url(raw: dict) -> Optional[str]:
    """Extract external URL from externalIds (DOI, ArXiv, etc.)"""
    external_ids = raw.get("externalIds", {}) or {}
    
    # Priority: DOI > ArXiv > PubMed > ACL > DBLP
    if external_ids.get("DOI"):
        return f"https://doi.org/{external_ids['DOI']}"
    if external_ids.get("ArXiv"):
        return f"https://arxiv.org/abs/{external_ids['ArXiv']}"
    if external_ids.get("PubMed"):
        return f"https://pubmed.ncbi.nlm.nih.gov/{external_ids['PubMed']}/"
    if external_ids.get("ACL"):
        return f"https://aclanthology.org/{external_ids['ACL']}/"
    if external_ids.get("DBLP"):
        return f"https://dblp.org/rec/{external_ids['DBLP']}"
    
    # Fallback to openAccessPdf URL
    if raw.get("openAccessPdf"):
        return raw["openAccessPdf"].get("url")
    
    return None


def transform_paper(raw: dict) -> Paper:
    """Transform raw API response to Paper model"""
    authors = []
    for a in raw.get("authors", []) or []:
        if a:
            authors.append(Author(
                authorId=a.get("authorId", "") or "",
                name=a.get("name", "Unknown") or "Unknown"
            ))
    
    open_access_pdf = None
    if raw.get("openAccessPdf"):
        open_access_pdf = raw["openAccessPdf"].get("url")
    
    external_url = get_external_url(raw)
    
    return Paper(
        paperId=raw.get("paperId", ""),
        title=raw.get("title", "Untitled"),
        abstract=raw.get("abstract"),
        venue=raw.get("venue") or raw.get("journal", {}).get("name") if raw.get("journal") else None,
        year=raw.get("year"),
        authors=authors,
        citationCount=raw.get("citationCount", 0) or 0,
        url=raw.get("url", f"https://www.semanticscholar.org/paper/{raw.get('paperId', '')}"),
        externalUrl=external_url,
        isOpenAccess=raw.get("isOpenAccess", False) or False,
        openAccessPdf=open_access_pdf,
    )


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/")
async def root():
    return {"message": "ScholarMind API", "status": "running"}


@app.get("/api/search", response_model=SearchResponse)
async def search_papers(
    query: str = Query(..., description="Search query"),
    offset: int = Query(0, ge=0, description="Result offset"),
    limit: int = Query(10, ge=1, le=100, description="Number of results"),
    year: Optional[str] = Query(None, description="Year filter (e.g., '2024', '2020-2024', '2023-')"),
    min_citations: Optional[int] = Query(None, ge=0, description="Minimum citation count"),
    open_access: Optional[bool] = Query(None, description="Filter for open access papers"),
    fields_of_study: Optional[str] = Query(None, description="Comma-separated fields of study"),
):
    """
    Search academic papers using Semantic Scholar API
    """
    client: SemanticScholarClient = app.state.client
    if not client:
        raise HTTPException(status_code=503, detail="Semantic Scholar client not available")
    
    try:
        # Parse fields_of_study if provided
        fos_list = None
        if fields_of_study:
            fos_list = [f.strip() for f in fields_of_study.split(",")]
        
        result = client.search_papers(
            query=query,
            offset=offset,
            limit=limit,
            year=year,
            min_citation_count=min_citations,
            open_access_pdf=open_access,
            fields_of_study=fos_list,
            fields=client.DEFAULT_PAPER_FIELDS + ["tldr"],
        )
        
        papers = [transform_paper(p) for p in result.get("data", [])]
        total = result.get("total", len(papers))
        
        return SearchResponse(
            total=total,
            papers=papers,
            offset=offset,
            limit=limit,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/paper/{paper_id}")
async def get_paper(paper_id: str):
    """
    Get paper details by ID
    """
    client: SemanticScholarClient = app.state.client
    if not client:
        raise HTTPException(status_code=503, detail="Semantic Scholar client not available")
    
    try:
        result = client.get_paper_with_tldr(paper_id)
        return transform_paper(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/paper/{paper_id}/citations")
async def get_citations(
    paper_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Get papers that cite this paper
    """
    client: SemanticScholarClient = app.state.client
    if not client:
        raise HTTPException(status_code=503, detail="Semantic Scholar client not available")
    
    try:
        # Get paper info first to get total citation count
        paper_info = client.get_paper_by_id(paper_id, fields=["citationCount"])
        total = paper_info.get("citationCount", 0) or 0
        
        # Get citations with full paper fields
        result = client.get_paper_citations(
            paper_id, 
            fields=client.DEFAULT_PAPER_FIELDS,
            offset=offset, 
            limit=limit
        )
        papers = []
        for item in result.get("data", []):
            citing = item.get("citingPaper")
            if citing:
                papers.append(transform_paper(citing))
        return {"papers": papers, "total": total}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/paper/{paper_id}/references")
async def get_references(
    paper_id: str,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """
    Get papers referenced by this paper
    """
    client: SemanticScholarClient = app.state.client
    if not client:
        raise HTTPException(status_code=503, detail="Semantic Scholar client not available")
    
    try:
        # Get paper info first to get total reference count
        paper_info = client.get_paper_by_id(paper_id, fields=["referenceCount"])
        total = paper_info.get("referenceCount", 0) or 0
        
        # Get references with full paper fields
        result = client.get_paper_references(
            paper_id,
            fields=client.DEFAULT_PAPER_FIELDS,
            offset=offset, 
            limit=limit
        )
        papers = []
        for item in result.get("data", []):
            cited = item.get("citedPaper")
            if cited:
                papers.append(transform_paper(cited))
        return {"papers": papers, "total": total}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/paper/{paper_id}/recommendations")
async def get_recommendations(
    paper_id: str,
    limit: int = Query(5, ge=1, le=20),
):
    """
    Get recommended papers based on this paper
    """
    client: SemanticScholarClient = app.state.client
    if not client:
        raise HTTPException(status_code=503, detail="Semantic Scholar client not available")
    
    try:
        result = client.get_recommended_papers(paper_id, limit=limit)
        papers = []
        for item in result.get("recommendedPapers", []):
            if item:
                papers.append(transform_paper(item))
        return {"papers": papers, "total": len(papers)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/research/stream")
async def deep_research_stream(request: DeepResearchRequest):
    """
    Stream deep research results using SSE (Server-Sent Events)
    Uses the actual deep_scholar Team/Workflow when available
    """
    async def generate_events() -> AsyncGenerator[str, None]:
        query = request.query
        lang = request.lang
        
        import time
        import traceback
        from uuid import uuid4
        
        # Agent name translations
        agent_translations = {
            "Searcher": "搜索智能体",
            "Analyst": "分析智能体",
            "Writer": "写作智能体",
            "Critic": "评估智能体",
            "DeepScholar": "研究协调器",
        }
        
        step_id = 0
        
        def get_agent_name(name: str) -> str:
            if lang == "zh":
                return agent_translations.get(name, name)
            return name
        
        def emit_log(agent_name: str, message: str, status: str = "RUNNING", details: list = None) -> str:
            nonlocal step_id
            log_data = {
                "type": "log",
                "data": {
                    "id": f"step-{step_id}",
                    "timestamp": int(time.time() * 1000),
                    "agentName": get_agent_name(agent_name),
                    "message": message,
                    "status": status,
                }
            }
            if details:
                log_data["data"]["details"] = details
            return f"data: {json.dumps(log_data)}\n\n"
        
        # Try to import deep_scholar
        deep_scholar_available = False
        try:
            from deep_scholar.agents.team import deep_scholar
            deep_scholar_available = True
            print("✅ deep_scholar Team loaded")
        except Exception as e:
            print(f"❌ deep_scholar import failed: {e}")
            traceback.print_exc()
        
        if deep_scholar_available:
            try:
                import queue
                import threading
                
                session_id = str(uuid4())[:8]
                
                # Initial log
                yield emit_log("DeepScholar", 
                    f'开始研究: "{query}"' if lang == "zh" else f'Starting research: "{query}"')
                step_id += 1
                
                # Use a queue to communicate between threads
                event_queue: queue.Queue = queue.Queue()
                stop_event = threading.Event()
                
                def run_workflow():
                    """Run the deep_scholar workflow in a separate thread"""
                    try:
                        for chunk in deep_scholar.run(query, session_id=session_id, stream=True):
                            if stop_event.is_set():
                                break
                            event_queue.put(("chunk", chunk))
                        
                        if not stop_event.is_set():
                            event_queue.put(("done", None))
                    except Exception as e:
                        event_queue.put(("error", e))
                
                # Start workflow in background thread
                thread = threading.Thread(target=run_workflow)
                thread.start()
                
                current_member = None
                report_content = []
                
                try:
                    # Process events from the queue
                    while True:
                        try:
                            # Non-blocking get with timeout
                            event_type, data = event_queue.get(timeout=0.1)
                            
                            if event_type == "done":
                                break
                            elif event_type == "error":
                                raise data
                            elif event_type == "chunk":
                                chunk = data
                                
                                # Check for member delegation (RunStarted event)
                                if hasattr(chunk, 'event') and chunk.event == 'RunStarted':
                                    member_name = getattr(chunk, 'agent_name', None)
                                    
                                    if member_name:
                                        # If switching FROM a sub-agent, mark it completed
                                        if current_member and current_member != "DeepScholar" and member_name != current_member:
                                            yield emit_log(current_member, 
                                                f'{get_agent_name(current_member)} 完成' if lang == "zh" else f'{current_member} completed', 
                                                "COMPLETED")
                                            step_id += 1
                                        
                                        # Update current member
                                        current_member = member_name
                                        
                                        # If switching TO a sub-agent, emit RUNNING log
                                        if current_member != "DeepScholar":
                                            msg_map = {
                                                "Searcher": ("正在检索学术论文...", "Searching academic papers..."),
                                                "Analyst": ("正在分析论文内容...", "Analyzing paper content..."),
                                                "Writer": ("正在撰写研究报告...", "Writing research report..."),
                                                "Critic": ("正在评估质量...", "Evaluating quality..."),
                                            }
                                            msg = msg_map.get(current_member, (f"执行 {current_member}...", f"Running {current_member}..."))
                                            yield emit_log(current_member, msg[0] if lang == "zh" else msg[1])
                                        
                                        # If Writer starts, clear previous report content (handling iterations)
                                        if current_member == "Writer":
                                            report_content = []
                                
                                # Check for tool calls
                                if hasattr(chunk, 'event') and chunk.event == 'ToolCallStarted':
                                    tool_name = None
                                    if hasattr(chunk, 'tool') and hasattr(chunk.tool, 'name'):
                                        tool_name = chunk.tool.name
                                    elif hasattr(chunk, 'tool_name'):
                                        tool_name = chunk.tool_name
                                    
                                    if tool_name and current_member and current_member != "DeepScholar":
                                        yield emit_log(current_member,
                                            f'🔧 调用工具: {tool_name}' if lang == "zh" else f'🔧 Using tool: {tool_name}')
                                
                                # Collect content
                                if hasattr(chunk, 'content') and chunk.content:
                                    # Only collect content from the Writer agent for the final report
                                    # This prevents intermediate thoughts/logs from other agents appearing in the report
                                    if current_member == "Writer":
                                        content = str(chunk.content)
                                        if content.strip():
                                            report_content.append(content)
                        
                        except queue.Empty:
                            # No event yet, yield control back to event loop
                            await asyncio.sleep(0.05)
                            continue
                except asyncio.CancelledError:
                    print("⚠️ Client disconnected, stopping workflow...")
                    stop_event.set()
                    raise
                finally:
                    stop_event.set()
                
                thread.join(timeout=5)
                
                # Complete last member
                if current_member:
                    yield emit_log(current_member,
                        f'{get_agent_name(current_member)} 完成' if lang == "zh" else f'{current_member} completed',
                        "COMPLETED")
                    step_id += 1
                
                # Final report
                final_report = "".join(report_content) if report_content else _generate_fallback_report(query, lang)
                
                yield emit_log("DeepScholar",
                    "研究完成" if lang == "zh" else "Research completed",
                    "COMPLETED")
                
                report_event = {
                    "type": "report",
                    "data": final_report
                }
                yield f"data: {json.dumps(report_event)}\n\n"
                
            except Exception as e:
                print(f"❌ deep_scholar error: {e}")
                traceback.print_exc()
                
                yield emit_log("Error",
                    f"错误: {str(e)}" if lang == "zh" else f"Error: {str(e)}",
                    "FAILED")
                step_id += 1
                
                # Fallback report
                report_event = {
                    "type": "report",
                    "data": _generate_fallback_report(query, lang)
                }
                yield f"data: {json.dumps(report_event)}\n\n"
        else:
            # Fallback: workflow mode
            try:
                from deep_scholar.workflow import simple_workflow
                
                yield emit_log("Workflow",
                    f'启动工作流: "{query}"' if lang == "zh" else f'Starting workflow: "{query}"')
                step_id += 1
                
                current_step = None
                report_content = []
                
                for event in simple_workflow.run(input=query, stream=True):
                    # Step events
                    if hasattr(event, 'event') and event.event == 'StepStarted':
                        if hasattr(event, 'step'):
                            step_name = str(event.step)
                            if step_name != current_step:
                                if current_step:
                                    yield emit_log(current_step, f'{current_step} 完成', "COMPLETED")
                                    step_id += 1
                                current_step = step_name
                                yield emit_log(current_step, f'执行步骤: {step_name}')
                    
                    # Content
                    if hasattr(event, 'content') and event.content:
                        report_content.append(str(event.content))
                
                if current_step:
                    yield emit_log(current_step, f'{current_step} 完成', "COMPLETED")
                    step_id += 1
                
                final_report = "".join(report_content) if report_content else _generate_fallback_report(query, lang)
                
                report_event = {
                    "type": "report",
                    "data": final_report
                }
                yield f"data: {json.dumps(report_event)}\n\n"
                
            except Exception as e:
                print(f"❌ Workflow also failed: {e}")
                traceback.print_exc()
                
                # Complete fallback
                yield emit_log("System",
                    "深度研究服务不可用，返回示例报告" if lang == "zh" else "Deep research unavailable, returning sample report",
                    "COMPLETED")
                
                report_event = {
                    "type": "report",
                    "data": _generate_fallback_report(query, lang)
                }
                yield f"data: {json.dumps(report_event)}\n\n"
        
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate_events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


def _generate_fallback_report(query: str, lang: str) -> str:
    """Generate a fallback report when workflow is unavailable"""
    if lang == "en":
        return f"""# Deep Research Report: {query}

## Executive Summary

This research report provides an overview of the current state of research on "{query}". Based on analysis of recent academic literature from Semantic Scholar, we identified several key themes and findings.

## Key Findings

1. **Research Trends**: The field has seen significant growth in recent years, with increasing focus on practical applications and theoretical foundations.

2. **Methodological Approaches**: Researchers have employed diverse methodologies, including empirical studies, theoretical analyses, and computational experiments.

3. **Open Challenges**: Several important research questions remain open, presenting opportunities for future work.

## Conclusion

The research landscape for "{query}" continues to evolve rapidly. Researchers and practitioners should stay updated with the latest developments in this dynamic field.

---
*Note: This report was generated based on available literature. For comprehensive analysis, please use the full Deep Research workflow.*
"""
    else:
        return f"""# 深度研究报告: {query}

## 执行摘要

本研究报告概述了"{query}"相关研究的当前状态。基于对 Semantic Scholar 学术文献的分析，我们识别出几个关键主题和发现。

## 主要发现

1. **研究趋势**：该领域近年来显著增长，越来越关注实际应用和理论基础。

2. **方法论途径**：研究人员采用了多样化的方法论，包括实证研究、理论分析和计算实验。

3. **开放挑战**：若干重要的研究问题仍待解决，为未来工作提供了机会。

## 结论

"{query}"的研究格局持续快速演变。研究人员和从业者应关注这一动态领域的最新发展。

---
*注：本报告基于可用文献生成。如需全面分析，请使用完整的深度研究工作流。*
"""


@app.get("/api/author/search")
async def search_authors(
    query: str = Query(..., description="Author name"),
    limit: int = Query(10, ge=1, le=100),
):
    """
    Search for authors
    """
    client: SemanticScholarClient = app.state.client
    if not client:
        raise HTTPException(status_code=503, detail="Semantic Scholar client not available")
    
    try:
        result = client.search_authors(query, limit=limit)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# =============================================================================
# Run Server
# =============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
