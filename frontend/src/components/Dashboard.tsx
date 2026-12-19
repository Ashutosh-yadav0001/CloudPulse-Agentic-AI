import React, { useState, useEffect } from 'react';
import {
  LayoutDashboard, TrendingUp, CheckCircle2, AlertTriangle,
  Clock, ShieldAlert, Sparkles, HelpCircle, Layers, ArrowRight
} from 'lucide-react';
import { api } from '../services/api';
import { DashboardMetrics, CodexManagementSummary } from '../types';

export const Dashboard: React.FC = () => {
  const [metrics, setMetrics] = useState<DashboardMetrics | null>(null);
  const [codexSummary, setCodexSummary] = useState<CodexManagementSummary | null>(null);
  const [showCodexModal, setShowCodexModal] = useState(false);
  const [codexLoading, setCodexLoading] = useState(false);
  const [codexError, setCodexError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const loadData = async () => {
    setIsLoading(true);
    try {
      const data = await api.getDashboardMetrics();
      setMetrics(data);
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  const handleRunCodexQuery = async () => {
    setCodexLoading(true);
    setCodexError(null);
    try {
      const summary = await api.getCodexManagementSummary();
      setCodexSummary(summary);
      setShowCodexModal(true);
    } catch (e: any) {
      console.error(e);
      setCodexError(e?.message || 'Failed to run Section 13 Codex query.');
    } finally {
      setCodexLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (!metrics) {
    return (
      <div className="flex items-center justify-center p-20 text-slate-400 text-sm">
        Loading operational analytics from relational case store...
      </div>
    );
  }

  const { overview, pipeline_funnel, product_breakdown, category_breakdown } = metrics;

  return (
    <div className="max-w-7xl mx-auto p-4 sm:p-6 space-y-6">
      {/* Top Banner with Section 13 Executive Query Button */}
      <div className="bg-gradient-to-r from-blue-900/50 via-slate-800 to-indigo-950/60 border border-blue-500/30 rounded-2xl p-6 shadow-xl flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <LayoutDashboard className="w-6 h-6 text-blue-400" />
            <span>Operational Analytics & Demand Intelligence</span>
          </h2>
          <p className="text-xs text-slate-300 mt-1 max-w-2xl">
            Derived directly from immutable case events (Section 13). Replaces manual spreadsheet tracking with live multi-agent operational telemetry.
          </p>
        </div>

        {/* The Killer Executive Demo Button */}
        <button
          type="button"
          onClick={handleRunCodexQuery}
          disabled={codexLoading}
          className="px-5 py-3 rounded-xl bg-gradient-to-r from-blue-600 to-cyan-500 hover:from-blue-500 hover:to-cyan-400 text-white font-bold text-xs shadow-lg shadow-blue-600/30 transition-all flex items-center gap-2 disabled:opacity-60"
        >
          <Sparkles className={`w-4 h-4 text-amber-300 ${codexLoading ? 'animate-spin' : ''}`} />
          <span>{codexLoading ? 'Running Section 13 Query…' : 'Run Section 13 Codex Management Query'}</span>
        </button>
      </div>

      {codexError && (
        <div className="p-3 rounded-xl bg-rose-950/50 border border-rose-500/40 text-xs text-rose-300">
          {codexError}
        </div>
      )}

      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-4 shadow-sm">
          <div className="text-xs text-slate-400 font-medium">Total Support Cases</div>
          <div className="text-2xl font-extrabold text-white mt-1">{overview.total_cases}</div>
          <div className="text-[11px] text-emerald-400 mt-1 flex items-center gap-1 font-medium">
            <TrendingUp className="w-3 h-3" />
            <span>100% Captured via Application Store</span>
          </div>
        </div>

        <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-4 shadow-sm">
          <div className="text-xs text-slate-400 font-medium">AI Resolution Rate</div>
          <div className="text-2xl font-extrabold text-emerald-400 mt-1">{overview.ai_resolution_rate}%</div>
          <div className="text-[11px] text-slate-400 mt-1">
            Target: &gt;75% (Guidance + AI Solved)
          </div>
        </div>

        <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-4 shadow-sm">
          <div className="text-xs text-slate-400 font-medium">Human Escalation Rate</div>
          <div className="text-2xl font-extrabold text-amber-400 mt-1">{overview.human_escalation_rate}%</div>
          <div className="text-[11px] text-slate-400 mt-1">
            Exception handlers only
          </div>
        </div>

        <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-4 shadow-sm">
          <div className="text-xs text-slate-400 font-medium">Mean Time to Resolve (AI)</div>
          <div className="text-2xl font-extrabold text-sky-400 mt-1">{overview.avg_resolution_time_ai}</div>
          <div className="text-[11px] text-slate-400 mt-1">
            Human MTTR: {overview.avg_resolution_time_human}
          </div>
        </div>
      </div>

      {/* Pipeline Funnel Section */}
      <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-5 shadow-md">
        <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider mb-4 flex items-center gap-2">
          <Layers className="w-4 h-4 text-blue-400" />
          <span>Support Pipeline Funnel (Section 13 Specification)</span>
        </h3>
        <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
          <div className="bg-slate-900/80 border border-slate-700/60 rounded-lg p-3 text-center">
            <div className="text-xs text-slate-400">1. Total Received</div>
            <div className="text-xl font-bold text-white mt-1">{pipeline_funnel.total_received}</div>
          </div>
          <div className="bg-blue-950/40 border border-blue-500/30 rounded-lg p-3 text-center">
            <div className="text-xs text-blue-300">2. AI Resolved</div>
            <div className="text-xl font-bold text-blue-400 mt-1">{pipeline_funnel.ai_resolved}</div>
          </div>
          <div className="bg-sky-950/40 border border-sky-500/30 rounded-lg p-3 text-center">
            <div className="text-xs text-sky-300">3. Guidance Provided</div>
            <div className="text-xl font-bold text-sky-400 mt-1">{pipeline_funnel.guidance_provided}</div>
          </div>
          <div className="bg-amber-950/40 border border-amber-500/30 rounded-lg p-3 text-center">
            <div className="text-xs text-amber-300">4. Human Escalated</div>
            <div className="text-xl font-bold text-amber-400 mt-1">{pipeline_funnel.human_escalated}</div>
          </div>
          <div className="bg-emerald-950/40 border border-emerald-500/30 rounded-lg p-3 text-center">
            <div className="text-xs text-emerald-300">5. Closed Cases</div>
            <div className="text-xl font-bold text-emerald-400 mt-1">{pipeline_funnel.closed}</div>
          </div>
        </div>
      </div>

      {/* Breakdowns Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Product Demand Breakdown */}
        <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-5 shadow-md">
          <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider mb-3">
            Demand by OpenAI Product
          </h3>
          <div className="space-y-2.5">
            {product_breakdown.map((p, i) => {
              const pct = Math.round((p.count / (overview.total_cases || 1)) * 100);
              return (
                <div key={i} className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-300">
                    <span className="font-medium">{p.product}</span>
                    <span className="font-mono text-slate-400">{p.count} cases ({pct}%)</span>
                  </div>
                  <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-blue-500 to-cyan-400 rounded-full"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Category Breakdown */}
        <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-5 shadow-md">
          <h3 className="text-sm font-bold text-slate-200 uppercase tracking-wider mb-3">
            Demand by Issue Category
          </h3>
          <div className="space-y-2.5">
            {category_breakdown.slice(0, 5).map((c, i) => {
              const pct = Math.round((c.count / (overview.total_cases || 1)) * 100);
              return (
                <div key={i} className="space-y-1">
                  <div className="flex justify-between text-xs text-slate-300">
                    <span className="font-medium">{c.category}</span>
                    <span className="font-mono text-slate-400">{c.count} cases ({pct}%)</span>
                  </div>
                  <div className="w-full h-2 bg-slate-900 rounded-full overflow-hidden">
                    <div
                      className="h-full bg-gradient-to-r from-purple-500 to-pink-500 rounded-full"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Section 13 Codex Management Question Modal */}
      {showCodexModal && codexSummary && (
        <div className="fixed inset-0 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4 z-[60]">
          <div className="bg-slate-800 border border-blue-500/40 rounded-2xl p-6 max-w-xl w-full shadow-2xl space-y-4">
            <div className="flex items-start justify-between border-b border-slate-700/60 pb-3">
              <div>
                <span className="text-[10px] font-mono px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-400 border border-blue-500/30">
                  Section 13 Compliance Answer
                </span>
                <h3 className="text-base font-bold text-white mt-1">
                  Codex Monthly Pipeline & Resolution Intelligence
                </h3>
              </div>
              <button
                onClick={() => setShowCodexModal(false)}
                className="text-slate-400 hover:text-white text-sm"
              >
                ✕
              </button>
            </div>

            {/* Grounded Question */}
            <div className="bg-slate-900/80 border border-slate-700 rounded-xl p-3 text-xs text-slate-300 italic">
              "{codexSummary.question}"
            </div>

            {/* Answer Metrics */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
              <div className="bg-slate-900 p-3 rounded-lg border border-slate-700">
                <div className="text-[11px] text-slate-400">Total Codex Cases</div>
                <div className="text-xl font-extrabold text-white mt-0.5">{codexSummary.summary.total_cases_this_month}</div>
              </div>
              <div className="bg-emerald-950/40 p-3 rounded-lg border border-emerald-500/30">
                <div className="text-[11px] text-emerald-300">Resolved by AI</div>
                <div className="text-xl font-extrabold text-emerald-400 mt-0.5">{codexSummary.summary.resolved_by_ai}</div>
              </div>
              <div className="bg-amber-950/40 p-3 rounded-lg border border-amber-500/30">
                <div className="text-[11px] text-amber-300">Escalated to Human</div>
                <div className="text-xl font-extrabold text-amber-400 mt-0.5">{codexSummary.summary.escalated_to_human}</div>
              </div>
              <div className="bg-purple-950/40 p-3 rounded-lg border border-purple-500/30">
                <div className="text-[11px] text-purple-300">Still Open</div>
                <div className="text-xl font-extrabold text-purple-400 mt-0.5">{codexSummary.summary.still_open}</div>
              </div>
            </div>

            {/* Category Breakdown for Codex */}
            <div>
              <div className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-2">Category Breakdown:</div>
              <div className="bg-slate-900/90 rounded-lg p-3 border border-slate-700 text-xs space-y-1.5">
                {codexSummary.summary.categories_breakdown.map((cat, i) => (
                  <div key={i} className="flex justify-between text-slate-300">
                    <span>• {cat.category}</span>
                    <span className="font-mono text-slate-400 font-semibold">{cat.count} requests</span>
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-end pt-2">
              <button
                onClick={() => setShowCodexModal(false)}
                className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold"
              >
                Close View
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
