import React from 'react';
import { AgentLog, AgentStatus } from '../types';
import { Loader2, Check, Circle } from 'lucide-react';

interface AgentStepProps {
  log: AgentLog;
  isLast: boolean;
}

const AgentStep: React.FC<AgentStepProps> = ({ log }) => {
  return (
    <div className="relative pl-10 group animate-fade-in">
      {/* Icon Node */}
      <div className={`absolute left-0 top-0 w-10 h-10 flex items-center justify-center rounded-full bg-white z-10 border-4 border-[#F5F5F7]`}>
         {log.status === AgentStatus.RUNNING ? (
           <Loader2 size={16} className="text-blue-600 animate-spin" strokeWidth={2.5} />
         ) : log.status === AgentStatus.COMPLETED ? (
           <Check size={16} className="text-green-500" strokeWidth={3} />
         ) : (
           <div className="w-2 h-2 rounded-full bg-neutral-300" />
         )}
      </div>

      {/* Content */}
      <div className="pt-2">
        <div className="flex items-center gap-3 mb-1">
          <span className="text-xs font-bold text-neutral-400 uppercase tracking-wider">
            {log.agentName}
          </span>
          <span className="text-[10px] font-medium text-neutral-300 bg-neutral-100 px-1.5 py-0.5 rounded-md">
            {new Date(log.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit', second:'2-digit'})}
          </span>
        </div>
        
        <p className={`text-sm font-medium leading-relaxed ${log.status === AgentStatus.RUNNING ? 'text-neutral-900' : 'text-neutral-600'}`}>
          {log.message}
        </p>

        {log.details && log.details.length > 0 && (
          <div className="mt-3 bg-neutral-50 rounded-xl p-3 space-y-1.5 border border-neutral-100">
            {log.details.map((detail, idx) => (
              <div key={idx} className="flex items-start gap-2 text-xs text-neutral-500 font-medium">
                <span className="mt-1.5 w-1 h-1 rounded-full bg-neutral-300 shrink-0" />
                <span>{detail}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default AgentStep;