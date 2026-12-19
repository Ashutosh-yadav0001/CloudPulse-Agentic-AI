import React, { useState, useEffect } from 'react';
import {
  AlertOctagon, Clock, ShieldAlert, CheckCircle2, AlertTriangle,
  Sparkles, RefreshCw, ChevronRight, FileText, X, Copy, Check,
  Search, ArrowRight, Activity, Laptop, ExternalLink, Plus
} from 'lucide-react';
import { api } from '../services/api';

interface IncidentItem {
  case_id: string;
  servicenow_id: string;
  severity: string;
  status: string;
  lifecycle_stage: string;
  target_label: string;
  target_resolve_sec: number;
  elapsed_sec: number;
  remaining_sec: number;
  percentage_consumed: number;
  sla_health: 'HEALTHY' | 'AT_RISK' | 'BREACHED' | 'MET';
  is_closed: boolean;
  product: string;
  summary: string;
  human_owner: string;
  created_at: string;
  closed_at?: string;
}

interface IncidentSummary {
  total_incidents: number;
  active_incidents: number;
  breached_count: number;
  at_risk_count: number;
  sev1_active: number;
  stages: Array<{ key: string; label: string; desc: string }>;
}

export const IncidentTracker: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [incidents, setIncidents] = useState<IncidentItem[]>([]);
  const [summary, setSummary] = useState<IncidentSummary | null>(null);
  const [filterSev, setFilterSev] = useState('ALL');
  const [filterHealth, setFilterHealth] = useState('ALL');
  const [searchQuery, setSearchQuery] = useState('');

  // RCA Modal state
  const [selectedCaseId, setSelectedCaseId] = useState<string | null>(null);
  const [rcaLoading, setRcaLoading] = useState(false);
  const [rcaContent, setRcaContent] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  // Transition Note Modal state
  const [advanceModalCase, setAdvanceModalCase] = useState<IncidentItem | null>(null);
  const [targetStage, setTargetStage] = useState('');
  const [advanceNote, setAdvanceNote] = useState('');
  const [advanceLoading, setAdvanceLoading] = useState(false);
  const [advanceError, setAdvanceError] = useState<string | null>(null);

  // Manual Create Incident Modal state
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [createSummary, setCreateSummary] = useState('');
  const [createDesc, setCreateDesc] = useState('');
  const [createProduct, setCreateProduct] = useState('Kubernetes');
  const [createSeverity, setCreateSeverity] = useState('Sev 1');
  const [createOwner, setCreateOwner] = useState('On-Call SRE Lead');
  const [createLoading, setCreateLoading] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);

  const handleCreateIncident = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!createSummary.trim() || !createDesc.trim()) return;
    setCreateLoading(true);
    setCreateError(null);
    try {
      await api.createIncident({
        summary: createSummary.trim(),
        user_description: createDesc.trim(),
        product: createProduct,
        severity: createSeverity,
        human_owner: createOwner,
      });
      setShowCreateModal(false);
      setCreateSummary('');
      setCreateDesc('');
      await fetchTrackerData();
    } catch (err: any) {
      console.error('Failed to create incident:', err);
      setCreateError(err?.message || 'Failed to provision incident.');
    } finally {
      setCreateLoading(false);
    }
  };

  const fetchTrackerData = async () => {
    try {
      const data = await api.getIncidentsTracker();
      setSummary(data.summary);
      setIncidents(data.incidents || []);
    } catch (err) {
      console.error('Failed to load incident tracker data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTrackerData();
    const interval = setInterval(fetchTrackerData, 10000);
    return () => clearInterval(interval);
  }, []);

  const formatSeconds = (sec: number) => {
    if (sec <= 0) return '0m';
    const hrs = Math.floor(sec / 3600);
    const mins = Math.floor((sec % 3600) / 60);
    if (hrs > 0) return `${hrs}h ${mins}m`;
    return `${mins}m ${sec % 60}s`;
  };

  const handleGenerateRCA = async (caseId: string) => {
    setSelectedCaseId(caseId);
    setRcaLoading(true);
    setRcaContent(null);
    try {
      const res = await api.generateIncidentRCA(caseId);
      setRcaContent(res.rca_markdown);
    } catch (e) {
      console.error(e);
      setRcaContent('Failed to synthesize AI Root Cause Analysis.');
    } finally {
      setRcaLoading(false);
    }
  };

  const handleOpenAdvanceModal = (inc: IncidentItem, nextStageKey: string) => {
    setAdvanceModalCase(inc);
    setTargetStage(nextStageKey);
    setAdvanceNote('');
    setAdvanceError(null);
  };

  const handleConfirmAdvance = async () => {
    if (!advanceModalCase || !targetStage) return;
    setAdvanceLoading(true);
    setAdvanceError(null);
    try {
      await api.advanceIncidentLifecycle(advanceModalCase.case_id, targetStage, advanceNote);
      setAdvanceModalCase(null);
      await fetchTrackerData();
    } catch (e: any) {
      console.error(e);
      setAdvanceError(e?.message || 'Failed to transition incident lifecycle.');
    } finally {
      setAdvanceLoading(false);
    }
  };

  const handleCopyRCA = () => {
    if (!rcaContent) return;
    navigator.clipboard.writeText(rcaContent);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const stagesList = summary?.stages || [
    { key: 'REPORTED', label: 'Reported' },
    { key: 'INVESTIGATING', label: 'Investigating' },
    { key: 'MITIGATING', label: 'Mitigating' },
    { key: 'RESOLVED', label: 'Resolved' },
    { key: 'POSTMORTEM_READY', label: 'Postmortem' },
  ];

  const getNextStage = (currentKey: string) => {
    const idx = stagesList.findIndex(s => s.key === currentKey);
    if (idx >= 0 && idx < stagesList.length - 1) {
      return stagesList[idx + 1];
    }
    return null;
  };

  const filtered = incidents.filter(inc => {
    if (filterSev !== 'ALL' && inc.severity !== filterSev) return false;
    if (filterHealth !== 'ALL' && inc.sla_health !== filterHealth) return false;
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const match =
        inc.case_id.toLowerCase().includes(q) ||
        inc.servicenow_id.toLowerCase().includes(q) ||
        inc.summary.toLowerCase().includes(q) ||
        inc.product.toLowerCase().includes(q);
      if (!match) return false;
    }
    return true;
  });

  return (
    <div className="max-w-7xl mx-auto p-4 sm:p-6 space-y-6">
      {/* Top Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-800">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-xl font-bold text-white flex items-center gap-2">
              <AlertOctagon className="w-5 h-5 text-rose-400" />
              Autonomous Incident & Live SLA Tracker
            </h1>
            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-purple-900/40 text-purple-300 border border-purple-700/50">
              Phase 2 ServiceNow & MCP
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-1">
            Real-time incident response SLA timers, automated root cause analysis, and lifecycle progression.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white font-medium text-xs shadow-lg shadow-rose-600/25 transition-all active:scale-95"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Log Incident</span>
          </button>
          <button
            onClick={fetchTrackerData}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 border border-white/[0.08] hover:border-white/[0.18] text-xs text-slate-300 transition-colors shadow-sm"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh</span>
          </button>
        </div>
      </div>

      {/* KPI Counters */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3.5">
          <div className="p-4 rounded-2xl bg-slate-900/60 backdrop-blur-md border border-white/[0.08] shadow-lg shadow-black/20 hover:border-white/[0.15] transition-all">
            <span className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block">Active Incidents</span>
            <div className="flex items-baseline gap-2 mt-1.5">
              <span className="text-2xl font-bold text-white tracking-tight">{summary.active_incidents}</span>
              <span className="text-[11px] text-slate-500 font-medium">/ {summary.total_incidents} total</span>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-gradient-to-br from-rose-950/40 to-slate-900/60 backdrop-blur-md border border-rose-500/30 shadow-lg shadow-rose-950/20 hover:border-rose-500/50 transition-all">
            <span className="text-[11px] font-semibold text-rose-300 uppercase tracking-wider block flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping" />
              Critical Sev-1 Active
            </span>
            <span className="text-2xl font-bold text-rose-400 mt-1.5 block tracking-tight">{summary.sev1_active}</span>
          </div>

          <div className="p-4 rounded-2xl bg-gradient-to-br from-amber-950/40 to-slate-900/60 backdrop-blur-md border border-amber-500/30 shadow-lg shadow-amber-950/20 hover:border-amber-500/50 transition-all">
            <span className="text-[11px] font-semibold text-amber-300 uppercase tracking-wider block">At-Risk SLA (&lt;25%)</span>
            <span className="text-2xl font-bold text-amber-400 mt-1.5 block tracking-tight">{summary.at_risk_count}</span>
          </div>

          <div className="p-4 rounded-2xl bg-gradient-to-br from-red-950/40 to-slate-900/60 backdrop-blur-md border border-red-500/30 shadow-lg shadow-red-950/20 hover:border-red-500/50 transition-all">
            <span className="text-[11px] font-semibold text-red-300 uppercase tracking-wider block">Breached SLAs</span>
            <span className="text-2xl font-bold text-red-400 mt-1.5 block tracking-tight">{summary.breached_count}</span>
          </div>

          <div className="p-4 rounded-2xl bg-gradient-to-br from-emerald-950/40 to-slate-900/60 backdrop-blur-md border border-emerald-500/30 shadow-lg shadow-emerald-950/20 hover:border-emerald-500/50 transition-all">
            <span className="text-[11px] font-semibold text-emerald-300 uppercase tracking-wider block">Resolved / Compliant</span>
            <span className="text-2xl font-bold text-emerald-400 mt-1.5 block tracking-tight">
              {summary.total_incidents - summary.active_incidents}
            </span>
          </div>
        </div>
      )}

      {/* Filter & Search Bar */}
      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 p-3 rounded-xl bg-slate-900/50 border border-slate-800">
        <div className="flex items-center gap-2 flex-1">
          <div className="relative flex-1 max-w-md">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-slate-500" />
            <input
              type="text"
              placeholder="Search by Case ID, ServiceNow INC, product, or summary..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full pl-9 pr-3 py-1.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
            />
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs">
            <span className="text-[10px] text-slate-400 px-1 font-semibold">SEV:</span>
            {['ALL', 'Sev 1', 'Sev 2', 'Sev 3'].map(s => (
              <button
                key={s}
                onClick={() => setFilterSev(s)}
                className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors ${
                  filterSev === s ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                {s}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-1 bg-slate-950 p-1 rounded-lg border border-slate-800 text-xs">
            <span className="text-[10px] text-slate-400 px-1 font-semibold">SLA:</span>
            {['ALL', 'BREACHED', 'AT_RISK', 'HEALTHY'].map(h => (
              <button
                key={h}
                onClick={() => setFilterHealth(h)}
                className={`px-2 py-0.5 rounded text-[11px] font-medium transition-colors ${
                  filterHealth === h ? 'bg-purple-600 text-white' : 'text-slate-400 hover:text-white'
                }`}
              >
                {h}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Incident List */}
      <div className="space-y-3">
        {filtered.length === 0 ? (
          <div className="text-center py-12 rounded-xl bg-slate-900/30 border border-slate-800">
            <CheckCircle2 className="w-8 h-8 text-emerald-500 mx-auto mb-2 opacity-50" />
            <p className="text-sm text-slate-400">No matching incidents found.</p>
          </div>
        ) : (
          filtered.map(inc => {
            const nextStage = getNextStage(inc.lifecycle_stage);
            const isBreached = inc.sla_health === 'BREACHED';
            const isAtRisk = inc.sla_health === 'AT_RISK';

            return (
              <div
                key={inc.case_id}
                className={`p-5 rounded-2xl border transition-all backdrop-blur-md shadow-lg ${
                  isBreached && !inc.is_closed
                    ? 'bg-red-950/20 border-red-500/40 shadow-red-950/30'
                    : isAtRisk && !inc.is_closed
                    ? 'bg-amber-950/20 border-amber-500/40 shadow-amber-950/30'
                    : 'bg-slate-900/60 border-white/[0.08] hover:border-white/[0.18] shadow-black/20'
                }`}
              >
                <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  {/* Left Metadata */}
                  <div className="space-y-2 flex-1">
                    <div className="flex items-center gap-2.5 flex-wrap">
                      <span className={`px-2.5 py-0.5 rounded-md text-[11px] font-bold ${
                        inc.severity === 'Sev 1'
                          ? 'bg-rose-500/20 text-rose-300 border border-rose-500/40'
                          : inc.severity === 'Sev 2'
                          ? 'bg-amber-500/20 text-amber-300 border border-amber-500/40'
                          : 'bg-blue-500/20 text-blue-300 border border-blue-500/40'
                      }`}>
                        {inc.severity}
                      </span>

                      <span className="font-mono text-xs font-semibold text-white">
                        {inc.case_id}
                      </span>

                      <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-purple-900/30 text-purple-300 border border-purple-700/40 flex items-center gap-1">
                        <ExternalLink className="w-2.5 h-2.5" />
                        {inc.servicenow_id}
                      </span>

                      <span className="text-xs text-slate-400">
                        • {inc.product}
                      </span>

                      {/* SLA Health Badge */}
                      <span className={`ml-auto sm:ml-0 px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${
                        inc.sla_health === 'BREACHED'
                          ? 'bg-red-500/20 text-red-400 border border-red-500/40'
                          : inc.sla_health === 'AT_RISK'
                          ? 'bg-amber-500/20 text-amber-400 border border-amber-500/40 animate-pulse'
                          : inc.sla_health === 'MET'
                          ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/40'
                          : 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/40'
                      }`}>
                        SLA: {inc.sla_health}
                      </span>
                    </div>

                    <p className="text-xs text-slate-200 font-medium">
                      {inc.summary}
                    </p>

                    <div className="flex items-center gap-4 text-[11px] text-slate-400 pt-1">
                      <span>Owner: <strong className="text-slate-300">{inc.human_owner}</strong></span>
                      <span>Target: <strong className="text-slate-300">{inc.target_label}</strong></span>
                    </div>
                  </div>

                  {/* SLA Countdown & Progress Bar */}
                  <div className="w-full lg:w-64 space-y-1.5 bg-slate-950/60 p-2.5 rounded-lg border border-slate-800">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-400 flex items-center gap-1">
                        <Clock className="w-3.5 h-3.5" />
                        {inc.is_closed ? 'Duration:' : 'Remaining:'}
                      </span>
                      <span className={`font-mono font-bold ${
                        isBreached ? 'text-red-400' : isAtRisk ? 'text-amber-400' : 'text-emerald-400'
                      }`}>
                        {inc.is_closed ? formatSeconds(inc.elapsed_sec) : formatSeconds(inc.remaining_sec)}
                      </span>
                    </div>

                    <div className="w-full bg-slate-800 rounded-full h-1.5 overflow-hidden">
                      <div
                        className={`h-full rounded-full transition-all duration-500 ${
                          isBreached
                            ? 'bg-red-500 w-full'
                            : isAtRisk
                            ? 'bg-amber-500'
                            : 'bg-emerald-500'
                        }`}
                        style={{ width: `${Math.min(100, inc.percentage_consumed)}%` }}
                      />
                    </div>
                    <div className="flex justify-between text-[10px] text-slate-500">
                      <span>{inc.percentage_consumed}% elapsed</span>
                      <span>{inc.is_closed ? 'Closed' : 'Active'}</span>
                    </div>
                  </div>

                  {/* Actions & Lifecycle Progression */}
                  <div className="flex items-center gap-2 shrink-0">
                    {/* Stepper indicator */}
                    <div className="hidden xl:flex items-center gap-1 text-[10px] text-slate-400">
                      <span className="px-2 py-0.5 rounded bg-slate-800 text-cyan-300 font-mono font-semibold">
                        {inc.lifecycle_stage}
                      </span>
                    </div>

                    {nextStage && !inc.is_closed && (
                      <button
                        onClick={() => handleOpenAdvanceModal(inc, nextStage.key)}
                        className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 border border-blue-500/40 text-blue-300 text-xs font-medium transition-colors"
                        title={`Advance to ${nextStage.label}`}
                      >
                        <span>{nextStage.label}</span>
                        <ChevronRight className="w-3.5 h-3.5" />
                      </button>
                    )}

                    <button
                      onClick={() => handleGenerateRCA(inc.case_id)}
                      className="flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-purple-600/20 hover:bg-purple-600/30 border border-purple-500/40 text-purple-300 text-xs font-medium transition-colors"
                      title="Generate AI Root Cause Analysis Postmortem"
                    >
                      <Sparkles className="w-3.5 h-3.5" />
                      <span>AI Postmortem</span>
                    </button>
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {/* Advance Stage Modal */}
      {advanceModalCase && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-md p-5 rounded-xl bg-slate-900 border border-slate-700 shadow-2xl space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <ArrowRight className="w-4 h-4 text-blue-400" />
                Advance Incident Lifecycle
              </h3>
              <button
                onClick={() => setAdvanceModalCase(null)}
                className="text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-slate-300">
              Moving incident <strong>{advanceModalCase.case_id}</strong> from{' '}
              <code className="text-cyan-400">{advanceModalCase.lifecycle_stage}</code> to{' '}
              <code className="text-emerald-400">{targetStage}</code>.
            </p>

            <div>
              <label className="text-[11px] font-semibold text-slate-400 uppercase tracking-wider block mb-1">
                Resolution / Progress Notes (Optional)
              </label>
              <textarea
                value={advanceNote}
                onChange={(e) => setAdvanceNote(e.target.value)}
                placeholder="E.g., Applied kubernetes rolling restart; verified socket connectivity on engineer workstation..."
                rows={3}
                className="w-full p-2.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
            </div>

            {advanceError && (
              <div className="p-2.5 rounded-lg bg-rose-950/60 border border-rose-500/40 text-xs text-rose-300">
                {advanceError}
              </div>
            )}

            <div className="flex items-center justify-end gap-2 pt-2">
              <button
                onClick={() => setAdvanceModalCase(null)}
                className="px-3 py-1.5 rounded-lg bg-slate-800 text-xs text-slate-300 hover:bg-slate-700"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmAdvance}
                disabled={advanceLoading}
                className="px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white flex items-center gap-1.5"
              >
                {advanceLoading ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : null}
                Confirm Transition
              </button>
            </div>
          </div>
        </div>
      )}

      {/* AI Postmortem / RCA Modal */}
      {selectedCaseId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm">
          <div className="w-full max-w-3xl max-h-[85vh] p-6 rounded-2xl bg-slate-900 border border-slate-700 shadow-2xl flex flex-col">
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div className="flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-purple-400" />
                <h3 className="text-base font-bold text-white">
                  AI Root Cause Analysis & Blameless Postmortem
                </h3>
                <span className="font-mono text-xs text-slate-400">({selectedCaseId})</span>
              </div>
              <div className="flex items-center gap-2">
                {rcaContent && (
                  <button
                    onClick={handleCopyRCA}
                    className="flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 border border-slate-600 transition-colors"
                  >
                    {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
                    <span>{copied ? 'Copied!' : 'Copy RCA'}</span>
                  </button>
                )}
                <button
                  onClick={() => setSelectedCaseId(null)}
                  className="p-1 rounded-lg text-slate-400 hover:text-white"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
            </div>

            <div className="flex-1 overflow-y-auto py-4 text-xs text-slate-200 leading-relaxed font-sans">
              {rcaLoading ? (
                <div className="py-20 text-center space-y-3">
                  <RefreshCw className="w-8 h-8 text-purple-400 animate-spin mx-auto" />
                  <p className="text-sm font-semibold text-slate-300">
                    Synthesizing Blameless Postmortem via Groq LPU...
                  </p>
                  <p className="text-xs text-slate-500">
                    Correlating incident timeline, telemetry spans, and root-cause factors.
                  </p>
                </div>
              ) : rcaContent ? (
                <div className="prose prose-invert max-w-none whitespace-pre-wrap font-sans text-slate-200">
                  {rcaContent}
                </div>
              ) : (
                <p className="text-slate-400">No RCA available.</p>
              )}
            </div>
          </div>
        </div>
      )}
      {/* ── MANUAL LOG INCIDENT MODAL ── */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-md">
          <div className="w-full max-w-lg rounded-3xl bg-slate-950/95 border border-white/[0.1] shadow-2xl shadow-black/80 p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-white/[0.08]">
              <div className="flex items-center gap-2">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-rose-600 to-red-600 flex items-center justify-center text-white shadow-md shadow-rose-600/30">
                  <AlertOctagon className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white tracking-tight">Log Technical Outage / Incident</h3>
                  <p className="text-[10px] text-slate-400">Provisions ticket with SLA timer & ServiceNow INC mapping</p>
                </div>
              </div>
              <button
                onClick={() => setShowCreateModal(false)}
                className="p-1 rounded-lg text-slate-400 hover:text-white transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleCreateIncident} className="space-y-4">
              <div>
                <label className="block text-[11px] font-semibold text-slate-300 uppercase tracking-wider mb-1">
                  Incident Title / Short Summary *
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Production Redis Cluster OOMKilled & API Latency Spike"
                  value={createSummary}
                  onChange={e => setCreateSummary(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-white/[0.08] focus:border-rose-500/50 text-xs text-white placeholder-slate-500 focus:outline-none"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] font-semibold text-slate-300 uppercase tracking-wider mb-1">
                    Severity Level
                  </label>
                  <select
                    value={createSeverity}
                    onChange={e => setCreateSeverity(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-white/[0.08] text-xs text-white focus:outline-none"
                  >
                    <option value="Sev 1">Sev 1 (60m Resolve SLA)</option>
                    <option value="Sev 2">Sev 2 (4h Resolve SLA)</option>
                    <option value="Sev 3">Sev 3 (24h Resolve SLA)</option>
                    <option value="Sev 4">Sev 4 (72h Resolve SLA)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-[11px] font-semibold text-slate-300 uppercase tracking-wider mb-1">
                    Impacted Product / Tech
                  </label>
                  <select
                    value={createProduct}
                    onChange={e => setCreateProduct(e.target.value)}
                    className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-white/[0.08] text-xs text-white focus:outline-none"
                  >
                    <option value="Kubernetes">Kubernetes Cluster</option>
                    <option value="Docker">Docker Containers</option>
                    <option value="AWS Cloud">AWS Cloud / STS</option>
                    <option value="Azure DevOps">Azure DevOps</option>
                    <option value="Terraform">Terraform State</option>
                    <option value="GitHub Actions">GitHub Actions CI/CD</option>
                    <option value="Developer Tools">Developer Tooling</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-slate-300 uppercase tracking-wider mb-1">
                  Incident Description & Symptoms *
                </label>
                <textarea
                  required
                  rows={3}
                  placeholder="Detail error logs, stack traces, impacted endpoints, customer impact..."
                  value={createDesc}
                  onChange={e => setCreateDesc(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-white/[0.08] focus:border-rose-500/50 text-xs text-white placeholder-slate-500 focus:outline-none resize-none leading-relaxed"
                />
              </div>

              <div>
                <label className="block text-[11px] font-semibold text-slate-300 uppercase tracking-wider mb-1">
                  Incident Commander / Owner
                </label>
                <input
                  type="text"
                  value={createOwner}
                  onChange={e => setCreateOwner(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl bg-slate-900 border border-white/[0.08] text-xs text-white placeholder-slate-500 focus:outline-none"
                />
              </div>

              {createError && (
                <div className="p-2.5 rounded-xl bg-rose-950/60 border border-rose-500/40 text-xs text-rose-300">
                  {createError}
                </div>
              )}

              <div className="flex items-center justify-end gap-2.5 pt-3 border-t border-white/[0.08]">
                <button
                  type="button"
                  onClick={() => setShowCreateModal(false)}
                  className="px-3.5 py-1.5 rounded-xl text-xs font-medium text-slate-400 hover:text-white transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createLoading || !createSummary.trim() || !createDesc.trim()}
                  className="flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-rose-600 to-red-600 hover:from-rose-500 hover:to-red-500 text-white font-semibold text-xs shadow-lg shadow-rose-600/30 transition-all disabled:opacity-50"
                >
                  {createLoading ? (
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <AlertOctagon className="w-3.5 h-3.5" />
                  )}
                  <span>{createLoading ? 'Logging Incident...' : 'Provision Incident'}</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
