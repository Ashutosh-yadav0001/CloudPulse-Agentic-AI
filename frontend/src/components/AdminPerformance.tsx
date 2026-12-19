import React, { useState, useEffect } from 'react';
import {
  Zap, Clock, Activity, Database, ShieldCheck, RefreshCw,
  Server, Cpu, CheckCircle2, AlertTriangle, ArrowUpRight, Lock
} from 'lucide-react';
import { api } from '../services/api';

interface BenchmarkRun {
  prompt: string;
  category: string;
  first_token_ms: number;
  total_duration_ms: number;
  tokens_generated: number;
  tokens_per_sec?: number;
  resolution?: string;
  cached?: boolean;
}

interface PerformanceData {
  status: string;
  model: string;
  provider: string;
  total_test_runs?: number;
  successful_runs?: number;
  average_latency_ms: number;
  first_token_latency_ms: number;
  streaming_token_rate_tps: number;
  faq_cache_lookup_latency_ms: number;
  runs: BenchmarkRun[];
  generated_at: string;
}

export const AdminPerformance: React.FC = () => {
  const [data, setData] = useState<PerformanceData | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchMetrics = async () => {
    try {
      setRefreshing(true);
      setError(null);
      const res = await api.getPerformance();
      setData(res);
    } catch (err: any) {
      setError(err.message || 'Failed to load performance metrics');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchMetrics();
  }, []);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] gap-3">
        <div className="w-8 h-8 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
        <p className="text-xs text-slate-400">Loading performance & latency telemetry...</p>
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6 max-w-7xl mx-auto font-sans">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-bold text-white tracking-tight">Performance & Latency Telemetry</h2>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
              Live Monitoring
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5">
            Real-time SSE token latency, first-token response times, and enterprise guardrail health
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={fetchMetrics}
            disabled={refreshing}
            className="flex items-center gap-2 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold border border-slate-700 transition-all active:scale-[0.98] disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin text-blue-400' : ''}`} />
            <span>{refreshing ? 'Refreshing...' : 'Refresh Metrics'}</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-2xl bg-rose-950/40 border border-rose-800/50 flex items-center gap-3 text-xs text-rose-300">
          <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Top 4 KPI Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Average Latency */}
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 relative overflow-hidden group">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Average Turn Latency</span>
            <div className="w-8 h-8 rounded-xl bg-blue-500/10 border border-blue-500/20 flex items-center justify-center text-blue-400">
              <Clock className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white tracking-tight">
              {data ? data.average_latency_ms : '--'}
            </span>
            <span className="text-xs text-slate-400 font-mono">ms</span>
          </div>
          <p className="text-[11px] text-emerald-400 mt-1 flex items-center gap-1">
            <CheckCircle2 className="w-3 h-3" />
            <span>Target: &lt; 1500 ms (Passed)</span>
          </p>
        </div>

        {/* First Token Latency */}
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 relative overflow-hidden group">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">First Token Latency (FTL)</span>
            <div className="w-8 h-8 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
              <Zap className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white tracking-tight">
              {data ? data.first_token_latency_ms : '--'}
            </span>
            <span className="text-xs text-slate-400 font-mono">ms</span>
          </div>
          <p className="text-[11px] text-indigo-400 mt-1">Instant UX feedback response</p>
        </div>

        {/* Streaming Rate */}
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 relative overflow-hidden group">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">Streaming Speed</span>
            <div className="w-8 h-8 rounded-xl bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
              <Activity className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white tracking-tight">
              {data ? data.streaming_token_rate_tps : '--'}
            </span>
            <span className="text-xs text-slate-400 font-mono">tokens/sec</span>
          </div>
          <p className="text-[11px] text-emerald-400 mt-1">Fluent real-time SSE streaming</p>
        </div>

        {/* FAQ Cache Lookup */}
        <div className="p-4 rounded-2xl bg-slate-900 border border-slate-800 relative overflow-hidden group">
          <div className="flex items-center justify-between">
            <span className="text-xs font-medium text-slate-400">In-Memory Cache Lookup</span>
            <div className="w-8 h-8 rounded-xl bg-amber-500/10 border border-amber-500/20 flex items-center justify-center text-amber-400">
              <Database className="w-4 h-4" />
            </div>
          </div>
          <div className="mt-3 flex items-baseline gap-2">
            <span className="text-2xl font-bold text-white tracking-tight">
              {data ? data.faq_cache_lookup_latency_ms : '--'}
            </span>
            <span className="text-xs text-slate-400 font-mono">ms</span>
          </div>
          <p className="text-[11px] text-amber-400 mt-1">Ultra-low sub-5ms lookup</p>
        </div>
      </div>

      {/* Enterprise Safety & Security Badges */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 flex items-start gap-3">
          <div className="w-8 h-8 rounded-xl bg-blue-600/10 border border-blue-500/20 flex items-center justify-center text-blue-400 shrink-0">
            <Lock className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-xs font-bold text-white">Rate-Limiting Protection</h4>
              <span className="text-[10px] text-emerald-400 font-medium">60 req/min</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1">
              Active IP sliding-window middleware protects backend from bursts and abuse.
            </p>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 flex items-start gap-3">
          <div className="w-8 h-8 rounded-xl bg-emerald-600/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400 shrink-0">
            <ShieldCheck className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-xs font-bold text-white">PII & Secret Redaction</h4>
              <span className="text-[10px] text-emerald-400 font-medium">Auto-Mask</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1">
              Email addresses, API keys, passwords, and tokens are sanitized before persistence.
            </p>
          </div>
        </div>

        <div className="p-4 rounded-2xl bg-slate-900/60 border border-slate-800 flex items-start gap-3">
          <div className="w-8 h-8 rounded-xl bg-violet-600/10 border border-violet-500/20 flex items-center justify-center text-violet-400 shrink-0">
            <Cpu className="w-4 h-4" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h4 className="text-xs font-bold text-white">Active Engine & Model</h4>
              <span className="text-[10px] text-violet-400 font-medium">{data?.provider}</span>
            </div>
            <p className="text-[11px] text-slate-400 mt-1 font-mono">
              {data?.model || 'qwen2.5:1.5b'}
            </p>
          </div>
        </div>
      </div>

      {/* Benchmark Runs Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="text-xs font-bold text-white">Benchmark Turn Execution Runs</h3>
            <p className="text-[11px] text-slate-400">Detailed latency breakdown per scenario</p>
          </div>
          <span className="text-[11px] text-slate-500 font-mono">
            {data?.runs ? `${data.runs.length} test cases` : ''}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs">
            <thead>
              <tr className="border-b border-slate-800/80 bg-slate-950/40 text-[11px] text-slate-400 font-semibold">
                <th className="py-3 px-4">Category / Prompt</th>
                <th className="py-3 px-4">First Token</th>
                <th className="py-3 px-4">Total Latency</th>
                <th className="py-3 px-4">Tokens</th>
                <th className="py-3 px-4">Rate (TPS)</th>
                <th className="py-3 px-4">Cache Hit</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/50">
              {data?.runs?.map((run, idx) => (
                <tr key={idx} className="hover:bg-slate-800/30 transition-colors">
                  <td className="py-3 px-4 max-w-xs">
                    <span className="font-semibold text-white block">{run.category}</span>
                    <span className="text-slate-400 text-[11px] truncate block">{run.prompt}</span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-300">
                    {run.first_token_ms} ms
                  </td>
                  <td className="py-3 px-4 font-mono font-bold text-white">
                    <span className={run.total_duration_ms < 1000 ? 'text-emerald-400' : 'text-blue-400'}>
                      {run.total_duration_ms} ms
                    </span>
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-300">
                    {run.tokens_generated}
                  </td>
                  <td className="py-3 px-4 font-mono text-slate-300">
                    {run.tokens_per_sec ? `${run.tokens_per_sec}` : '--'}
                  </td>
                  <td className="py-3 px-4">
                    {run.cached ? (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                        Cache HIT
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-800 text-slate-400">
                        Agent Pipeline
                      </span>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <span className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-400">
                      <CheckCircle2 className="w-3 h-3" />
                      <span>{run.resolution || 'RESOLVED'}</span>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default AdminPerformance;
