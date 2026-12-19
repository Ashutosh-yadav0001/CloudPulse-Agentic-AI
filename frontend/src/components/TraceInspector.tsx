import React from 'react';
import {
  Cpu, ShieldCheck, CheckCircle2, AlertTriangle,
  Search, Wrench, ArrowRight, UserCheck
} from 'lucide-react';
import { AgentTraceStep } from '../types';

interface TraceInspectorProps {
  traces: AgentTraceStep[];
  activeCaseId: string | null;
}

export const TraceInspector: React.FC<TraceInspectorProps> = ({ traces, activeCaseId }) => {
  const getAgentIcon = (agentName: string) => {
    switch (agentName) {
      case 'SecurityGuardrailAgent':
        return <ShieldCheck className="w-5 h-5 text-emerald-400" />;
      case 'EntitlementRoutingAgent':
        return <UserCheck className="w-5 h-5 text-sky-400" />;
      case 'SupervisorAgent':
        return <Cpu className="w-5 h-5 text-purple-400" />;
      case 'KnowledgeRetrievalAgent':
        return <Search className="w-5 h-5 text-blue-400" />;
      case 'DiagnosticAgent':
        return <Wrench className="w-5 h-5 text-amber-400" />;
      default:
        return <CheckCircle2 className="w-5 h-5 text-indigo-400" />;
    }
  };

  const getAgentBadgeColor = (agentName: string) => {
    switch (agentName) {
      case 'SecurityGuardrailAgent':
        return 'bg-emerald-950/60 text-emerald-300 border-emerald-500/30';
      case 'EntitlementRoutingAgent':
        return 'bg-sky-950/60 text-sky-300 border-sky-500/30';
      case 'SupervisorAgent':
        return 'bg-purple-950/60 text-purple-300 border-purple-500/30';
      case 'KnowledgeRetrievalAgent':
        return 'bg-blue-950/60 text-blue-300 border-blue-500/30';
      case 'DiagnosticAgent':
        return 'bg-amber-950/60 text-amber-300 border-amber-500/30';
      default:
        return 'bg-slate-800 text-slate-300 border-slate-700';
    }
  };

  return (
    <div className="max-w-5xl mx-auto p-4 sm:p-6">
      {/* Header */}
      <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-5 mb-6 shadow-md flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Cpu className="w-5 h-5 text-blue-400" />
            <span>Live Multi-Agent Reasoning & Execution Traces</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Real-time observability into agent handoffs, guardrail decisions, RAG retrieval scores, and diagnostic probes.
          </p>
        </div>
        <div className="flex items-center space-x-2 text-xs font-mono">
          <span className="text-slate-400">Current Case:</span>
          <span className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-blue-400 font-bold">
            {activeCaseId || 'No active case selected'}
          </span>
        </div>
      </div>

      {/* Traces Timeline */}
      {traces.length === 0 ? (
        <div className="bg-slate-900/60 border border-slate-800 rounded-xl p-12 text-center text-slate-500">
          <Cpu className="w-12 h-12 mx-auto mb-3 opacity-30 text-slate-400" />
          <p className="text-base font-medium text-slate-300">No agent traces recorded yet</p>
          <p className="text-xs text-slate-400 mt-1">
            Send a message in the <strong>Support Chat</strong> tab to see the multi-agent orchestration pipeline in action!
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {traces.map((step, idx) => (
            <div
              key={idx}
              className="bg-slate-800/90 border border-slate-700/80 rounded-xl p-4 shadow-sm hover:border-slate-600 transition-all"
            >
              {/* Step Header */}
              <div className="flex items-center justify-between flex-wrap gap-2 mb-3">
                <div className="flex items-center space-x-2.5">
                  <div className="w-8 h-8 rounded-lg bg-slate-900 flex items-center justify-center border border-slate-700">
                    {getAgentIcon(step.agent)}
                  </div>
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className={`text-xs font-semibold px-2 py-0.5 rounded-full border ${getAgentBadgeColor(step.agent)}`}>
                        {step.agent}
                      </span>
                      <span className="text-xs text-slate-400 font-medium flex items-center gap-1">
                        <ArrowRight className="w-3 h-3 text-slate-500" />
                        {step.action}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center space-x-3 text-xs">
                  {step.confidence !== undefined && step.confidence !== null && (
                    <div className="flex items-center space-x-1 font-mono">
                      <span className="text-slate-400">Confidence:</span>
                      <span className={`font-bold ${step.confidence >= 0.85 ? 'text-emerald-400' : 'text-amber-400'}`}>
                        {(step.confidence * 100).toFixed(0)}%
                      </span>
                    </div>
                  )}
                  <span className="text-slate-500 font-mono text-[11px]">{step.timestamp.split('T')[1]?.slice(0, 8)}</span>
                </div>
              </div>

              {/* Step Payload Inspector */}
              <div className="bg-slate-950/80 rounded-lg p-3 font-mono text-xs text-slate-300 border border-slate-800/80 overflow-x-auto">
                <pre className="text-[11px] leading-relaxed text-slate-300">
                  {JSON.stringify(step.details, null, 2)}
                </pre>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
