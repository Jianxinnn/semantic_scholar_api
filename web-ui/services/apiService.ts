/**
 * API Service - Connect to ScholarMind Backend
 * Replaces mock service with real API calls
 */

import { Paper, AgentLog, AgentStatus } from '../types';

// API Base URL - use environment variable or default to localhost
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// =============================================================================
// Paper Search API
// =============================================================================

export interface SearchParams {
  query: string;
  offset?: number;
  limit?: number;
  year?: string;
  minCitations?: number;
  openAccess?: boolean;
  fieldsOfStudy?: string[];
}

export interface SearchResponse {
  total: number;
  papers: Paper[];
  offset: number;
  limit: number;
}

export interface SearchFilters {
  year?: string;
  minCitations?: number;
  openAccess?: boolean;
  fieldsOfStudy?: string[];
  sort?: 'relevance' | 'citationCount' | 'publicationDate';
}

/**
 * Search papers using Semantic Scholar API - returns full response with total
 */
export const searchPapersWithTotal = async (
  query: string,
  offset: number = 0,
  limit: number = 20,
  filters: SearchFilters = {}
): Promise<SearchResponse> => {
  const searchParams = new URLSearchParams({
    query,
    offset: String(offset),
    limit: String(limit),
  });

  if (filters.year) searchParams.set('year', filters.year);
  if (filters.minCitations) searchParams.set('min_citations', String(filters.minCitations));
  if (filters.openAccess !== undefined) searchParams.set('open_access', String(filters.openAccess));
  if (filters.fieldsOfStudy?.length) {
    searchParams.set('fields_of_study', filters.fieldsOfStudy.join(','));
  }
  if (filters.sort && filters.sort !== 'relevance') {
    searchParams.set('sort', `${filters.sort}:desc`);
  }

  const response = await fetch(`${API_BASE_URL}/api/search?${searchParams}`);
  
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Search failed' }));
    throw new Error(error.detail || 'Search failed');
  }

  return response.json();
};

/**
 * Search papers - simple version returning just papers
 */
export const searchPapers = async (
  query: string,
  params: Partial<SearchParams> = {}
): Promise<Paper[]> => {
  const result = await searchPapersWithTotal(
    query, 
    params.offset || 0, 
    params.limit || 20,
    { year: params.year, minCitations: params.minCitations, openAccess: params.openAccess, fieldsOfStudy: params.fieldsOfStudy }
  );
  return result.papers;
};

/**
 * Get paper details by ID
 */
export const getPaper = async (paperId: string): Promise<Paper> => {
  const response = await fetch(`${API_BASE_URL}/api/paper/${encodeURIComponent(paperId)}`);
  
  if (!response.ok) {
    throw new Error('Failed to get paper details');
  }

  return response.json();
};

/**
 * Get papers that cite this paper
 */
export const getCitations = async (
  paperId: string,
  offset = 0,
  limit = 20
): Promise<{ papers: Paper[]; total: number }> => {
  const response = await fetch(
    `${API_BASE_URL}/api/paper/${encodeURIComponent(paperId)}/citations?offset=${offset}&limit=${limit}`
  );
  
  if (!response.ok) {
    throw new Error('Failed to get citations');
  }

  return response.json();
};

/**
 * Get papers referenced by this paper
 */
export const getReferences = async (
  paperId: string,
  offset = 0,
  limit = 20
): Promise<{ papers: Paper[]; total: number }> => {
  const response = await fetch(
    `${API_BASE_URL}/api/paper/${encodeURIComponent(paperId)}/references?offset=${offset}&limit=${limit}`
  );
  
  if (!response.ok) {
    throw new Error('Failed to get references');
  }

  return response.json();
};

/**
 * Get recommended papers based on a paper ID
 */
export const getRecommendations = async (
  paperId: string,
  limit = 5
): Promise<Paper[]> => {
  const response = await fetch(
    `${API_BASE_URL}/api/paper/${encodeURIComponent(paperId)}/recommendations?limit=${limit}`
  );
  
  if (!response.ok) {
    throw new Error('Failed to get recommendations');
  }

  const data = await response.json();
  return data.papers || [];
};

// =============================================================================
// Deep Research API (SSE Stream)
// =============================================================================

export interface StreamChunk {
  type: 'log' | 'report';
  data: AgentLog | string;
}

/**
 * Stream deep research results using Server-Sent Events
 */
export async function* deepResearchStream(
  query: string,
  lang: 'en' | 'zh' = 'zh',
  signal?: AbortSignal
): AsyncGenerator<StreamChunk | null, void, unknown> {
  const response = await fetch(`${API_BASE_URL}/api/research/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ query, lang }),
    signal,
  });

  if (!response.ok) {
    throw new Error('Failed to start deep research');
  }

  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error('No response body');
  }

  const decoder = new TextDecoder();
  let buffer = '';

  try {
    while (true) {
      const { done, value } = await reader.read();
      
      if (done) break;

      buffer += decoder.decode(value, { stream: true });
      
      // Process complete SSE messages
      const lines = buffer.split('\n');
      buffer = lines.pop() || ''; // Keep incomplete line in buffer

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          
          if (data === '[DONE]') {
            return;
          }

          try {
            const parsed = JSON.parse(data);
            yield parsed as StreamChunk;
          } catch {
            // Skip invalid JSON
            console.warn('Invalid SSE data:', data);
          }
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

/**
 * Simulated deep research stream (fallback for when backend is unavailable)
 */
export async function* simulateDeepResearchStream(
  query: string,
  lang: 'en' | 'zh',
  signal?: AbortSignal
): AsyncGenerator<StreamChunk | null, void, unknown> {
  const steps = lang === 'en' ? [
    { name: "Orchestrator", msg: "Analyzing intent and decomposing query..." },
    { name: "SearchAgent", msg: `Querying Semantic Scholar for: "${query}"...` },
    { name: "SearchAgent", msg: "Found 24 relevant candidates. Filtering by citation velocity..." },
    { name: "ReaderAgent", msg: "Reading abstracts and methodology sections..." },
    { name: "AnalysisAgent", msg: "Identifying common patterns and contradictions..." },
    { name: "WriterAgent", msg: "Synthesizing final comprehensive report..." },
  ] : [
    { name: "总控智能体", msg: "分析用户意图并拆解查询任务..." },
    { name: "搜索智能体", msg: `正在 Semantic Scholar 查询: "${query}"...` },
    { name: "搜索智能体", msg: "发现 24 篇相关文献。正在按引用趋势过滤..." },
    { name: "阅读智能体", msg: "正在阅读摘要及方法论部分..." },
    { name: "分析智能体", msg: "识别共同模式与矛盾点..." },
    { name: "写作智能体", msg: "正在合成最终综合报告..." },
  ];

  for (let i = 0; i < steps.length; i++) {
    if (signal?.aborted) {
      throw new DOMException('Aborted', 'AbortError');
    }

    const step = steps[i];
    
    // Emit "RUNNING" state
    yield {
      type: 'log',
      data: {
        id: `step-${i}`,
        timestamp: Date.now(),
        agentName: step.name,
        message: step.msg,
        status: AgentStatus.RUNNING,
      } as AgentLog
    };

    // Simulate work time
    await new Promise((resolve, reject) => {
      const timeout = setTimeout(resolve, 1500);
      if (signal) {
        signal.addEventListener('abort', () => {
          clearTimeout(timeout);
          reject(new DOMException('Aborted', 'AbortError'));
        });
      }
    });

    if (signal?.aborted) {
      throw new DOMException('Aborted', 'AbortError');
    }

    // Emit "COMPLETED" state
    yield {
      type: 'log',
      data: {
        id: `step-${i}`,
        timestamp: Date.now(),
        agentName: step.name,
        message: step.msg,
        status: AgentStatus.COMPLETED,
        details: i === 1 ? ["Paper A: 98% Relevance", "Paper B: 92% Relevance"] : undefined
      } as AgentLog
    };
  }

  // Final Report Generation
  const report = lang === 'en' 
    ? `# Deep Research Report: ${query}\n\n## Executive Summary\nBased on the analysis of recent literature, the field has shifted significantly towards transformer-based architectures. Key findings include:\n\n1. **Model Efficiency**: Newer models prioritize inference speed without sacrificing accuracy.\n2. **Reasoning Capabilities**: Chain-of-Thought prompting has emerged as a critical technique.\n\n## Key References\n- *Attention Is All You Need* (2017)\n- *BERT* (2019)\n\n## Conclusion\nThe trajectory suggests a move towards smaller, more specialized models that can reason effectively.`
    : `# 深度研究报告: ${query}\n\n## 执行摘要\n基于对近期文献的分析，该领域已显著转向基于 Transformer 的架构。主要发现包括：\n\n1. **模型效率**：较新的模型在不牺牲准确性的情况下优先考虑推理速度。\n2. **推理能力**：思维链（Chain-of-Thought）提示已成为一项关键技术。\n\n## 关键参考文献\n- *Attention Is All You Need* (2017)\n- *BERT* (2019)\n\n## 结论\n发展轨迹表明，通过专门化训练的小型模型正在成为趋势，它们能够进行有效的推理。`;

  yield {
    type: 'report',
    data: report
  };
}

// =============================================================================
// Utility: Check API availability
// =============================================================================

export const checkApiHealth = async (): Promise<boolean> => {
  try {
    const response = await fetch(`${API_BASE_URL}/`, { 
      method: 'GET',
      signal: AbortSignal.timeout(3000),
    });
    return response.ok;
  } catch {
    return false;
  }
};
