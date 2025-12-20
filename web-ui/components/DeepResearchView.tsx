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
  const [expandedAgents, setExpandedAgents] = useState<Record<string, boolean>>({});

  // Group logs by agent
  const groupedLogs = React.useMemo(() => {
    const groups: { agentName: string; logs: typeof state.logs; status: string }[] = [];
    let currentGroup: { agentName: string; logs: typeof state.logs; status: string } | null = null;

    state.logs.forEach((log) => {
      if (!currentGroup || currentGroup.agentName !== log.agentName) {
        if (currentGroup) groups.push(currentGroup);
        currentGroup = { agentName: log.agentName, logs: [log], status: log.status };
      } else {
        currentGroup.logs.push(log);
        currentGroup.status = log.status; // Update status to latest
      }
    });
    if (currentGroup) groups.push(currentGroup);
    return groups;
  }, [state.logs]);

  // Auto-expand new agents
  useEffect(() => {
    if (groupedLogs.length > 0) {
      const lastGroup = groupedLogs[groupedLogs.length - 1];
      setExpandedAgents(prev => ({
        ...prev,
        [`${lastGroup.agentName}-${groupedLogs.length - 1}`]: true
      }));
    }
  }, [groupedLogs.length]);

  // Auto-scroll to bottom of logs
  useEffect(() => {
    if (showProcess && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [state.logs, showProcess]);

  // Auto-expand process when active
  useEffect(() => {
    if (state.isActive) {
      setShowProcess(true);
    }
  }, [state.isActive]);

  return (
    <div className="w-full max-w-[800px] mx-auto pb-20 animate-fade-in">
      
      {/* 1. AGENT PROCESS (Gemini "Thinking" Style) */}
      <div className={`mb-8 rounded-lg border border-notion-border bg-notion-sidebar overflow-hidden transition-all duration-300 ${state.isActive ? 'shadow-md' : ''}`}>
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
                : (lang === 'en' ? 'Research Process' : '研究过程')}
            </span>
          </div>
          {showProcess ? <ChevronDown size={16} className="text-notion-gray" /> : <ChevronRight size={16} className="text-notion-gray" />}
        </button>

        {showProcess && (
          <div className="px-4 pb-4 pt-1 border-t border-notion-border/50 bg-white">
            <div className="space-y-3 mt-3 max-h-[400px] overflow-y-auto pr-2 custom-scrollbar">
              
              {groupedLogs.map((group, idx) => {
                const groupId = `${group.agentName}-${idx}`;
                const isExpanded = expandedAgents[groupId];
                
                return (
                  <div key={groupId} className="border border-notion-border rounded-md overflow-hidden">
                    <button 
                      onClick={() => setExpandedAgents(prev => ({ ...prev, [groupId]: !prev[groupId] }))}
                      className="w-full flex items-center justify-between px-3 py-2 bg-notion-sidebar/50 hover:bg-notion-sidebar transition-colors text-xs font-medium text-notion-text"
                    >
                      <div className="flex items-center gap-2">
                        {group.status === AgentStatus.RUNNING ? (
                          <div className="w-3 h-3 rounded-full border-2 border-notion-blue border-t-transparent animate-spin" />
                        ) : (
                          <CheckCircle2 size={14} className="text-notion-green" />
                        )}
                        <span>{group.agentName}</span>
                      </div>
                      {isExpanded ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
                    </button>
                    
                    {isExpanded && (
                      <div className="px-3 py-2 bg-white space-y-2">
                        {group.logs.map((log) => (
                          <div key={log.id} className="text-sm text-notion-text pl-5 relative">
                            <div className="absolute left-1.5 top-2 w-1.5 h-1.5 rounded-full bg-notion-border" />
                            {log.message}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}

              {state.isActive && (
                 <div className="flex gap-3 text-sm animate-pulse opacity-60 px-2">
                    <div className="w-4 h-4 rounded-full border-2 border-notion-border" />
                    <div className="h-4 bg-notion-sidebar rounded w-1/2" />
                 </div>
              )}
              <div ref={bottomRef} />
            </div>
          </div>
        )}
      </div>

      {/* 2. REPORT (Notion Document Style) */}
      {!state.isActive && state.report && (
        <div className="min-h-[500px] bg-white rounded-xl shadow-sm border border-notion-border p-8 md:p-12 animate-fade-in-up">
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
        </div>
      )}
      
      {state.isActive && (
        <div className="fixed bottom-8 left-1/2 -translate-x-1/2 z-50">
           <button 
             onClick={onStop} 
             className="shadow-lg bg-white border border-notion-border text-notion-red px-6 py-2 rounded-full text-sm font-medium hover:bg-notion-hover transition-colors flex items-center gap-2"
           >
             <div className="w-2 h-2 bg-notion-red rounded-sm" />
             Stop Generation
           </button>
        </div>
      )}

    </div>
  );
};

export default DeepResearchView;