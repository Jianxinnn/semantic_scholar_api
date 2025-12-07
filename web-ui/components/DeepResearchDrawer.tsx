import React, { useEffect, useRef } from 'react';
import { ResearchState, Language } from '../types';
import { TEXTS } from '../constants';
import AgentStep from './AgentStep';
import { X, Download, Sparkles } from 'lucide-react';
import ReactMarkdown from 'react-markdown';

interface DeepResearchDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  state: ResearchState;
  onStop: () => void;
  lang: Language;
}

const DeepResearchDrawer: React.FC<DeepResearchDrawerProps> = ({ isOpen, onClose, state, onStop, lang }) => {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [state.logs]);

  return (
    <>
      {/* Backdrop */}
      <div 
        className={`fixed inset-0 bg-black/10 backdrop-blur-sm z-40 transition-opacity duration-500 ${isOpen ? 'opacity-100' : 'opacity-0 pointer-events-none'}`}
        onClick={onClose}
      />

      {/* Drawer */}
      <div 
        className={`fixed inset-y-4 right-4 z-50 w-full md:w-[600px] bg-white/90 backdrop-blur-2xl rounded-[2.5rem] shadow-2xl border border-white/20 transform transition-all duration-500 cubic-bezier(0.32, 0.72, 0, 1) flex flex-col overflow-hidden ${
          isOpen ? 'translate-x-0 opacity-100' : 'translate-x-[120%] opacity-0'
        }`}
      >
        {/* Header */}
        <div className="px-8 py-6 border-b border-black/5 flex items-center justify-between shrink-0 bg-white/50 backdrop-blur-sm">
           <div className="flex items-center gap-3">
             <div className={`w-8 h-8 rounded-full flex items-center justify-center ${state.isActive ? 'bg-blue-500 text-white animate-pulse' : 'bg-neutral-100 text-neutral-400'}`}>
                <Sparkles size={16} fill="currentColor" />
             </div>
             <div>
               <h2 className="text-lg font-bold text-neutral-900 tracking-tight">
                 {TEXTS[lang].agentPanelTitle}
               </h2>
               <p className="text-xs text-neutral-500 font-medium">
                 {state.isActive ? 'Agent Active' : 'Idle'}
               </p>
             </div>
           </div>
           
           <div className="flex items-center gap-3">
             {state.isActive && (
               <button 
                 onClick={onStop}
                 className="px-4 py-1.5 rounded-full bg-neutral-100 text-neutral-600 text-xs font-bold hover:bg-neutral-200 transition-colors"
               >
                 {TEXTS[lang].cancel}
               </button>
             )}
             <button 
               onClick={onClose}
               className="p-2 rounded-full hover:bg-black/5 text-neutral-400 hover:text-neutral-900 transition-colors"
             >
               <X size={20} />
             </button>
           </div>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-y-auto p-8" ref={scrollRef}>
           {/* Agent Timeline */}
           <div className="relative pl-2 space-y-8 mb-12">
             {/* Timeline Line */}
             <div className="absolute left-[19px] top-2 bottom-4 w-0.5 bg-neutral-100" />
             
             {state.logs.map((log, index) => (
               <AgentStep 
                 key={log.id} 
                 log={log} 
                 isLast={index === state.logs.length - 1} 
               />
             ))}
           </div>

           {/* Final Report Card */}
           {state.report && (
             <div className="animate-slide-up bg-white rounded-3xl p-8 shadow-sm border border-neutral-100">
               <div className="flex items-center justify-between mb-6">
                 <h3 className="text-sm font-bold text-neutral-900 uppercase tracking-wide">
                   {TEXTS[lang].finalReport}
                 </h3>
                 <button className="p-2 text-blue-600 hover:bg-blue-50 rounded-full transition-colors">
                   <Download size={18} />
                 </button>
               </div>
               
               <article className="prose prose-sm prose-neutral max-w-none font-sans">
                 <ReactMarkdown 
                   components={{
                     h1: ({node, ...props}) => <h1 className="text-2xl font-bold text-neutral-900 mb-4" {...props} />,
                     h2: ({node, ...props}) => <h2 className="text-lg font-bold text-neutral-900 mt-6 mb-3" {...props} />,
                     p: ({node, ...props}) => <p className="text-neutral-600 leading-relaxed mb-4" {...props} />,
                     li: ({node, ...props}) => <li className="text-neutral-600 mb-1" {...props} />,
                     strong: ({node, ...props}) => <strong className="font-semibold text-neutral-900" {...props} />
                   }}
                 >
                   {state.report}
                 </ReactMarkdown>
               </article>
             </div>
           )}
        </div>
      </div>
    </>
  );
};

export default DeepResearchDrawer;