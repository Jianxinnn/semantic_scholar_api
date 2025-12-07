import React, { useEffect, useRef, useState } from 'react';
import { ResearchState, Language, AgentStatus } from '../types';
import { TEXTS } from '../constants';
import { Loader2, ChevronDown, ChevronRight, CheckCircle2, FileText, BrainCircuit } from 'lucide-react';
import ReactMarkdown from 'react-markdown';

interface DeepResearchViewProps {
  query: string;
  state: ResearchState;
  onStop: () => void;
  lang: Language;
}

const DeepResearchView: React.FC<DeepResearchViewProps> = ({ query, state, onStop, lang }) => {
  const bottomRef = useRef<HTMLDivElement>(null);
  const [showProcess, setShowProcess] = useState(true);

  // Auto-expand process when active, collapse when done (optional, but good UX)
  useEffect(() => {
    if (state.report && !state.isActive) {
      setShowProcess(false);
    }
  }, [state.report, state.isActive]);

  return (
    <div className="w-full max-w-[800px] mx-auto pb-20 animate-fade-in">
      
      {/* 1. AGENT PROCESS (Gemini "Thinking" Style) */}
      <div className="mb-8 rounded-lg border border-notion-border bg-notion-sidebar overflow-hidden">
        <button 
          onClick={() => setShowProcess(!showProcess)}
          className="w-full flex items-center justify-between px-4 py-3 bg-notion-sidebar hover:bg-notion-hover transition-colors"
        >
          <div className="flex items-center gap-2 text-sm font-medium text-notion-text">
            {state.isActive ? (
               <Loader2 size={16} className="animate-spin text-notion-blue" />
            ) : (
               <BrainCircuit size={16} className="text-notion-gray" />
            )}
            <span>
              {state.isActive 
                ? (lang === 'en' ? 'Deep Research in progress...' : '深度研究进行中...') 
                : (lang === 'en' ? 'Research Complete' : '研究已完成')}
            </span>
          </div>
          {showProcess ? <ChevronDown size={16} className="text-notion-gray" /> : <ChevronRight size={16} className="text-notion-gray" />}
        </button>

        {showProcess && (
          <div className="px-4 pb-4 pt-1 border-t border-notion-border/50 bg-white">
            <div className="space-y-3 mt-3">
              {state.logs.map((log) => (
                <div key={log.id} className="flex gap-3 text-sm animate-fade-in">
                  <div className="mt-0.5 shrink-0">
                    {log.status === AgentStatus.RUNNING ? (
                      <div className="w-4 h-4 rounded-full border-2 border-notion-blue border-t-transparent animate-spin" />
                    ) : log.status === AgentStatus.COMPLETED ? (
                      <CheckCircle2 size={18} className="text-notion-green" />
                    ) : (
                      <div className="w-4 h-4 rounded-full border-2 border-notion-border" />
                    )}
                  </div>
                  <div>
                    <div className="text-notion-text font-medium">{log.message}</div>
                    <div className="text-xs text-notion-lightText mt-0.5 font-mono bg-notion-sidebar inline-block px-1 rounded">
                       {log.agentName}
                    </div>
                  </div>
                </div>
              ))}
              {state.isActive && <div ref={bottomRef} className="h-2" />}
            </div>
          </div>
        )}
      </div>

      {/* 2. REPORT (Notion Document Style) */}
      <div className="min-h-[500px] bg-white rounded-xl shadow-sm border border-notion-border p-8 md:p-12">
        {/* Document Header */}
        <div className="mb-8 pb-6 border-b border-notion-border">
          <div className="flex items-center gap-2 text-notion-lightText text-sm mb-4">
             <FileText size={16} />
             <span className="uppercase tracking-wide text-xs font-semibold">Generated Report</span>
          </div>
          <h1 className="text-3xl md:text-4xl font-serif font-bold text-notion-text leading-tight">
            {query}
          </h1>
        </div>

        {/* Content */}
        {state.report ? (
           <article className="prose prose-lg prose-gray max-w-none">
             <ReactMarkdown 
               components={{
                 h1: ({node, ...props}) => <h1 className="font-serif text-2xl font-bold text-notion-text mt-8 mb-4 border-b border-notion-border pb-2" {...props} />,
                 h2: ({node, ...props}) => <h2 className="font-serif text-xl font-bold text-notion-text mt-6 mb-3" {...props} />,
                 h3: ({node, ...props}) => <h3 className="font-serif text-lg font-bold text-notion-text mt-4 mb-2" {...props} />,
                 p: ({node, ...props}) => <p className="font-serif text-notion-text leading-loose mb-4" {...props} />,
                 li: ({node, ...props}) => <li className="font-serif text-notion-text mb-1 list-disc" {...props} />,
                 strong: ({node, ...props}) => <strong className="font-semibold text-notion-text bg-notion-sidebar px-1 rounded-sm" {...props} />,
                 blockquote: ({node, ...props}) => <blockquote className="border-l-4 border-notion-text pl-4 italic text-notion-lightText my-4" {...props} />
               }}
             >
               {state.report}
             </ReactMarkdown>
           </article>
        ) : (
          <div className="space-y-6 opacity-40 select-none">
             <div className="h-4 bg-notion-gray rounded w-full animate-pulse" />
             <div className="h-4 bg-notion-gray rounded w-5/6 animate-pulse" />
             <div className="h-4 bg-notion-gray rounded w-4/6 animate-pulse" />
             <div className="h-32 bg-notion-sidebar rounded w-full animate-pulse mt-8" />
          </div>
        )}
      </div>
      
      {state.isActive && (
        <div className="fixed bottom-8 left-1/2 -translate-x-1/2">
           <button 
             onClick={onStop} 
             className="shadow-lg bg-white border border-notion-border text-notion-red px-6 py-2 rounded-full text-sm font-medium hover:bg-notion-hover transition-colors"
           >
             Stop Generation
           </button>
        </div>
      )}

    </div>
  );
};

export default DeepResearchView;