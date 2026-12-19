import React, { useState, useEffect } from 'react';
import {
  Headphones, AlertCircle, CheckCircle2, Send,
  FileText, ShieldCheck, Sparkles, Filter
} from 'lucide-react';
import { api } from '../services/api';
import { SupportCase, CaseEvent } from '../types';

interface ResolverWorkbenchProps {
  onCaseResolved: () => void;
}

export const ResolverWorkbench: React.FC<ResolverWorkbenchProps> = ({ onCaseResolved }) => {
  const [cases, setCases] = useState<SupportCase[]>([]);
  const [selectedCase, setSelectedCase] = useState<SupportCase | null>(null);
  const [events, setEvents] = useState<CaseEvent[]>([]);
  const [activeQueue, setActiveQueue] = useState<string>('All');
  const [replyText, setReplyText] = useState('');
  const [isResolving, setIsResolving] = useState(false);
  
  // Resolution Form
  const [resType, setResType] = useState('Resolved by Human');
  const [resNotes, setResNotes] = useState('');
  const [rootCause, setRootCause] = useState('');
  const [createKbDraft, setCreateKbDraft] = useState(true);

  const loadCases = async () => {
    try {
      const data = await api.getCases();
      // Filter for escalated or human handling cases
      const escalated = data.filter(c => 
        c.status === 'Human Handling' || c.status === 'Escalated' || c.status === 'New' || c.severity === 'Sev 1'
      );
      setCases(escalated);
      if (!selectedCase && escalated.length > 0) {
        handleSelectCase(escalated[0]);
      }
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadCases();
  }, []);

  const handleSelectCase = async (c: SupportCase) => {
    setSelectedCase(c);
    try {
      const evts = await api.getCaseEvents(c.case_id);
      setEvents(evts);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSendResolverReply = async () => {
    if (!selectedCase || !replyText.trim()) return;
    try {
      await api.triggerHandoff(
        selectedCase.case_id,
        "Senior Resolver",
        replyText
      );
      setReplyText('');
      // Reload events
      const evts = await api.getCaseEvents(selectedCase.case_id);
      setEvents(evts);
    } catch (e) {
      console.error(e);
    }
  };

  const handleConfirmResolve = async () => {
    if (!selectedCase || !resNotes.trim()) return;
    try {
      await api.resolveCase(
        selectedCase.case_id,
        resType,
        resNotes,
        createKbDraft,
        rootCause
      );
      setIsResolving(false);
      setResNotes('');
      setRootCause('');
      onCaseResolved();
      await loadCases();
    } catch (e) {
      console.error(e);
    }
  };

  const filteredCases = activeQueue === 'All'
    ? cases
    : cases.filter(c => c.target_queue.toLowerCase().includes(activeQueue.toLowerCase()));

  return (
    <div className="max-w-7xl mx-auto p-4 sm:p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <Headphones className="w-5 h-5 text-blue-400" />
            <span>Human Resolver Workbench & Queue Management</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Section 11 Escalation Desk: Context-preserved takeover with auto-generated triage packets and resolution flywheel.
          </p>
        </div>

        {/* Queue Filter */}
        <div className="flex items-center space-x-2 bg-slate-800 p-1 rounded-lg border border-slate-700">
          <Filter className="w-3.5 h-3.5 text-slate-400 ml-1.5" />
          <select
            value={activeQueue}
            onChange={(e) => setActiveQueue(e.target.value)}
            className="bg-transparent text-xs text-slate-200 focus:outline-none cursor-pointer pr-2 font-medium"
          >
            <option value="All" className="bg-slate-900 text-white">All Queues</option>
            <option value="Platform Ops" className="bg-slate-900 text-white">Platform Ops</option>
            <option value="IAM Provisioning" className="bg-slate-900 text-white">IAM Provisioning</option>
            <option value="Security & Privacy" className="bg-slate-900 text-white">Security & Privacy</option>
            <option value="API FinOps" className="bg-slate-900 text-white">API FinOps</option>
            <option value="DevOps Platform" className="bg-slate-900 text-white">DevOps Platform</option>
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left Column: Case Queue List */}
        <div className="lg:col-span-4 bg-slate-800/80 border border-slate-700/60 rounded-xl p-3 shadow-md flex flex-col h-[700px]">
          <div className="text-xs font-semibold text-slate-400 px-2 py-1.5 uppercase tracking-wider border-b border-slate-700/60 flex items-center justify-between">
            <span>Escalation Queue ({filteredCases.length})</span>
            <button onClick={loadCases} className="text-blue-400 hover:underline text-[11px] normal-case">Refresh</button>
          </div>
          <div className="flex-1 overflow-y-auto space-y-2 mt-2 pr-1 custom-scrollbar">
            {filteredCases.length === 0 ? (
              <div className="text-center py-12 text-slate-500 text-xs">
                No active escalations in this queue.
              </div>
            ) : (
              filteredCases.map(c => (
                <div
                  key={c.case_id}
                  onClick={() => handleSelectCase(c)}
                  className={`p-3 rounded-lg border cursor-pointer transition-all ${
                    selectedCase?.case_id === c.case_id
                      ? 'bg-blue-900/30 border-blue-500/60 shadow-sm'
                      : 'bg-slate-900/60 border-slate-700/60 hover:border-slate-600'
                  }`}
                >
                  <div className="flex items-center justify-between text-xs mb-1.5">
                    <span className="font-mono text-blue-400 font-bold">{c.case_id}</span>
                    <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                      c.severity === 'Sev 1' ? 'bg-rose-950 text-rose-300 border border-rose-500/30' :
                      c.severity === 'Sev 2' ? 'bg-amber-950 text-amber-300 border border-amber-500/30' :
                      'bg-slate-800 text-slate-300'
                    }`}>
                      {c.severity}
                    </span>
                  </div>
                  <div className="text-xs font-medium text-white line-clamp-1 mb-1">{c.summary || c.user_description}</div>
                  <div className="flex items-center justify-between text-[11px] text-slate-400">
                    <span>{c.product}</span>
                    <span className="px-1.5 py-0.2 rounded bg-slate-800 text-slate-400 text-[10px] font-mono">
                      {c.target_queue || 'COE Queue'}
                    </span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Column: Case Details & Resolver Action */}
        <div className="lg:col-span-8 bg-slate-800/80 border border-slate-700/60 rounded-xl p-5 shadow-md flex flex-col h-[700px]">
          {selectedCase ? (
            <div className="flex flex-col h-full">
              {/* Header Info */}
              <div className="border-b border-slate-700/60 pb-3 mb-3 flex items-start justify-between">
                <div>
                  <div className="flex items-center space-x-2">
                    <h3 className="text-base font-bold text-white">{selectedCase.summary || selectedCase.user_description}</h3>
                    <span className="text-xs px-2 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-500/30 font-mono">
                      {selectedCase.case_id}
                    </span>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    Requester: <span className="text-slate-200">{selectedCase.user_email}</span> ({selectedCase.user_id}) • Product: <span className="text-slate-200">{selectedCase.product}</span> • Category: <span className="text-slate-200">{selectedCase.category}</span>
                  </p>
                </div>
                <button
                  onClick={() => setIsResolving(true)}
                  className="px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-md shadow-emerald-600/20 transition-all flex items-center gap-1.5"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Resolve & Close</span>
                </button>
              </div>

              {/* Auto-Generated Resolver Triage Card (Section 11) */}
              <div className="bg-gradient-to-r from-blue-950/40 to-slate-900/60 border border-blue-500/20 rounded-lg p-3 mb-3 text-xs">
                <div className="font-semibold text-blue-400 mb-1 flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>AI-Generated Resolver Handoff Packet:</span>
                </div>
                <div className="grid grid-cols-2 gap-2 text-slate-300">
                  <div>• <strong>Assigned Queue</strong>: {selectedCase.target_queue}</div>
                  <div>• <strong>Identified Severity</strong>: {selectedCase.severity}</div>
                  <div>• <strong>SLA Clock</strong>: Active (&lt;8h target)</div>
                  <div>• <strong>Consulted SOPs</strong>: {selectedCase.knowledge_ids?.join(', ') || 'None'}</div>
                </div>
              </div>

              {/* Thread History */}
              <div className="flex-1 overflow-y-auto space-y-3 pr-2 mb-3 custom-scrollbar border border-slate-700/40 rounded-lg p-3 bg-slate-900/40">
                {events.length === 0 ? (
                  <div className="text-slate-400 text-xs">Initial case created. Awaiting resolver notes.</div>
                ) : (
                  events.map((evt, i) => (
                    <div
                      key={i}
                      className={`p-3 rounded-lg text-xs ${
                        evt.sender === 'user' ? 'bg-blue-950/40 border border-blue-500/20' :
                        evt.sender === 'ai' ? 'bg-slate-800/80 border border-slate-700' :
                        'bg-emerald-950/40 border border-emerald-500/20'
                      }`}
                    >
                      <div className="flex items-center justify-between font-semibold text-slate-400 mb-1">
                        <span className="uppercase tracking-wider text-[10px]">{evt.sender}</span>
                        <span className="font-mono text-[10px]">{evt.timestamp.split('T')[1]?.slice(0, 8)}</span>
                      </div>
                      <div className="text-slate-200 whitespace-pre-wrap">{evt.content}</div>
                    </div>
                  ))
                )}
              </div>

              {/* Resolver In-Thread Response */}
              <div className="flex items-center space-x-2 pt-2 border-t border-slate-700/60">
                <input
                  type="text"
                  value={replyText}
                  onChange={(e) => setReplyText(e.target.value)}
                  placeholder="Type resolver message to employee in this thread..."
                  className="flex-1 bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-xs text-white focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
                <button
                  onClick={handleSendResolverReply}
                  disabled={!replyText.trim()}
                  className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white px-3.5 py-2 rounded-lg text-xs font-semibold flex items-center gap-1"
                >
                  <span>Send</span>
                  <Send className="w-3 h-3" />
                </button>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-slate-500 text-xs">
              Select a case from the queue to view details and take action.
            </div>
          )}
        </div>
      </div>

      {/* Resolution Modal */}
      {isResolving && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4 z-50">
          <div className="bg-slate-800 border border-slate-700 rounded-xl p-6 max-w-lg w-full shadow-2xl">
            <h3 className="text-base font-bold text-white mb-2 flex items-center gap-2">
              <CheckCircle2 className="w-5 h-5 text-emerald-400" />
              <span>Complete Support Obligation & Close Case</span>
            </h3>
            <p className="text-xs text-slate-400 mb-4">
              Specify the official resolution classification and trigger the Knowledge Flywheel if new learning was established.
            </p>

            <div className="space-y-3 text-xs">
              <div>
                <label className="block text-slate-300 font-semibold mb-1">Resolution Classification:</label>
                <select
                  value={resType}
                  onChange={(e) => setResType(e.target.value)}
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2 text-slate-200"
                >
                  <option value="Resolved by Human">Resolved by Human</option>
                  <option value="Guidance Provided">Guidance Provided / External Action Required</option>
                  <option value="Knowledge Gap">Knowledge Gap</option>
                  <option value="Unable to Resolve">Unable to Resolve</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Root Cause (if known):</label>
                <input
                  type="text"
                  value={rootCause}
                  onChange={(e) => setRootCause(e.target.value)}
                  placeholder="e.g. Workstation proxy variable unset, expired Entra token..."
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2 text-slate-200"
                />
              </div>

              <div>
                <label className="block text-slate-300 font-semibold mb-1">Resolution Summary / Steps Confirmed:</label>
                <textarea
                  value={resNotes}
                  onChange={(e) => setResNotes(e.target.value)}
                  rows={3}
                  placeholder="Document the exact technical fix or guidance provided to the user..."
                  className="w-full bg-slate-900 border border-slate-700 rounded-lg p-2 text-slate-200"
                />
              </div>

              {/* Flywheel Checkbox */}
              <div className="flex items-center space-x-2 pt-1">
                <input
                  type="checkbox"
                  id="flywheel"
                  checked={createKbDraft}
                  onChange={(e) => setCreateKbDraft(e.target.checked)}
                  className="rounded bg-slate-900 border-slate-700 text-blue-600 focus:ring-blue-500"
                />
                <label htmlFor="flywheel" className="text-slate-300 font-medium cursor-pointer flex items-center gap-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-amber-400" />
                  <span>Trigger Knowledge Flywheel (Auto-synthesize draft KB article for review)</span>
                </label>
              </div>
            </div>

            <div className="flex items-center justify-end space-x-2 mt-5">
              <button
                onClick={() => setIsResolving(false)}
                className="px-4 py-2 rounded-lg bg-slate-700 hover:bg-slate-600 text-slate-200 text-xs font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmResolve}
                disabled={!resNotes.trim()}
                className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-semibold shadow-md"
              >
                Confirm Resolution & Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
