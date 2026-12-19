import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../services/api';
import { SupportCase, CaseEvent } from '../types';
import { FileText, X, RefreshCw, ChevronRight, Loader2, AlertCircle } from 'lucide-react';

const STATUS_COLORS: Record<string, string> = {
  OPEN: 'bg-blue-900/40 text-blue-300 border-blue-700/40',
  IN_PROGRESS: 'bg-yellow-900/40 text-yellow-300 border-yellow-700/40',
  RESOLVED: 'bg-green-900/40 text-green-300 border-green-700/40',
  CLOSED: 'bg-slate-700/40 text-slate-400 border-slate-600/40',
  HUMAN_HANDLING: 'bg-rose-900/40 text-rose-300 border-rose-700/40',
};

const SEV_COLORS: Record<string, string> = {
  Sev1: 'text-red-400',
  Sev2: 'text-orange-400',
  Sev3: 'text-yellow-400',
  Sev4: 'text-slate-400',
};

export const CaseHistory: React.FC = () => {
  const [cases, setCases] = useState<SupportCase[]>([]);
  const [filtered, setFiltered] = useState<SupportCase[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [statusFilter, setStatusFilter] = useState('');
  const [productFilter, setProductFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [search, setSearch] = useState('');

  // Drawer
  const [drawerCase, setDrawerCase] = useState<SupportCase | null>(null);
  const [events, setEvents] = useState<CaseEvent[]>([]);
  const [eventsLoading, setEventsLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getCases();
      setCases(data);
    } catch (e: any) {
      setError(e.message || 'Failed to load cases');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  // Apply filters
  useEffect(() => {
    let result = cases;
    if (statusFilter) result = result.filter(c => c.status === statusFilter);
    if (productFilter) result = result.filter(c => c.product === productFilter);
    if (severityFilter) result = result.filter(c => c.severity === severityFilter);
    if (search.trim()) {
      const q = search.toLowerCase();
      result = result.filter(c =>
        c.case_id.toLowerCase().includes(q) ||
        (c.summary || '').toLowerCase().includes(q) ||
        (c.user_email || '').toLowerCase().includes(q) ||
        (c.user_description || '').toLowerCase().includes(q) ||
        (c.resolution_text || '').toLowerCase().includes(q)
      );
    }
    setFiltered(result);
  }, [cases, statusFilter, productFilter, severityFilter, search]);

  const openDrawer = async (c: SupportCase) => {
    setDrawerCase(c);
    setEventsLoading(true);
    try {
      const evts = await api.getCaseEvents(c.case_id);
      setEvents(evts);
    } catch {
      setEvents([]);
    } finally {
      setEventsLoading(false);
    }
  };

  const uniqueStatuses = [...new Set(cases.map(c => c.status).filter(Boolean))];
  const uniqueProducts = [...new Set(cases.map(c => c.product).filter(Boolean))];
  const uniqueSeverities = [...new Set(cases.map(c => c.severity).filter(Boolean))];

  return (
    <div className="flex h-full overflow-hidden">
      {/* Main panel */}
      <div className="flex-1 flex flex-col overflow-hidden p-4 gap-4">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <FileText className="w-5 h-5 text-indigo-400" />
            <h2 className="text-lg font-semibold text-white">Case History</h2>
            <span className="text-xs text-slate-500 bg-slate-800 px-2 py-0.5 rounded-full">{filtered.length} cases</span>
          </div>
          <button onClick={load} className="p-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-400 hover:text-slate-200 transition-colors">
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>

        {/* Filters */}
        <div className="flex flex-wrap gap-2">
          <input
            type="text"
            placeholder="Search cases…"
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-indigo-500 w-48"
          />
          <select value={statusFilter} onChange={e => setStatusFilter(e.target.value)}
            className="px-2 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-sm text-slate-300 focus:outline-none focus:border-indigo-500">
            <option value="">All Statuses</option>
            {uniqueStatuses.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={productFilter} onChange={e => setProductFilter(e.target.value)}
            className="px-2 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-sm text-slate-300 focus:outline-none focus:border-indigo-500">
            <option value="">All Products</option>
            {uniqueProducts.map(p => <option key={p} value={p}>{p}</option>)}
          </select>
          <select value={severityFilter} onChange={e => setSeverityFilter(e.target.value)}
            className="px-2 py-1.5 rounded-lg bg-slate-800 border border-slate-700 text-sm text-slate-300 focus:outline-none focus:border-indigo-500">
            <option value="">All Severities</option>
            {uniqueSeverities.map(s => <option key={s} value={s}>{s}</option>)}
          </select>
          {(statusFilter || productFilter || severityFilter || search) && (
            <button onClick={() => { setStatusFilter(''); setProductFilter(''); setSeverityFilter(''); setSearch(''); }}
              className="px-3 py-1.5 rounded-lg bg-slate-700 text-xs text-slate-300 hover:bg-slate-600 transition-colors">
              Clear Filters
            </button>
          )}
        </div>

        {/* Table */}
        <div className="flex-1 overflow-auto rounded-xl border border-slate-800">
          {loading ? (
            <div className="flex items-center justify-center h-full gap-2 text-slate-500">
              <Loader2 className="w-5 h-5 animate-spin" />
              <span className="text-sm">Loading cases…</span>
            </div>
          ) : error ? (
            <div className="flex items-center justify-center h-full gap-2 text-red-400">
              <AlertCircle className="w-5 h-5" />
              <span className="text-sm">{error}</span>
            </div>
          ) : filtered.length === 0 ? (
            <div className="flex items-center justify-center h-full text-slate-500 text-sm">No cases found.</div>
          ) : (
            <table className="w-full text-sm">
              <thead className="sticky top-0 bg-slate-900 border-b border-slate-800">
                <tr>
                  {['Case ID', 'Status', 'Product', 'Category', 'Severity', 'User', 'Created'].map(h => (
                    <th key={h} className="px-4 py-2.5 text-left text-xs font-semibold text-slate-400 uppercase tracking-wide">{h}</th>
                  ))}
                  <th className="w-8" />
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {filtered.map(c => (
                  <tr key={c.case_id}
                    onClick={() => openDrawer(c)}
                    className="hover:bg-slate-800/50 cursor-pointer transition-colors group">
                    <td className="px-4 py-2.5 font-mono text-xs text-indigo-300">{c.case_id}</td>
                    <td className="px-4 py-2.5">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium border ${STATUS_COLORS[c.status] || 'text-slate-400'}`}>
                        {c.status}
                      </span>
                    </td>
                    <td className="px-4 py-2.5 text-slate-300">{c.product}</td>
                    <td className="px-4 py-2.5 text-slate-400 text-xs">{c.category}</td>
                    <td className={`px-4 py-2.5 text-xs font-semibold ${SEV_COLORS[c.severity] || 'text-slate-400'}`}>{c.severity}</td>
                    <td className="px-4 py-2.5 text-slate-400 text-xs truncate max-w-[140px]">{c.user_email}</td>
                    <td className="px-4 py-2.5 text-slate-500 text-xs">{c.created_at ? new Date(c.created_at).toLocaleDateString() : '—'}</td>
                    <td className="px-2">
                      <ChevronRight className="w-4 h-4 text-slate-600 group-hover:text-slate-300 transition-colors" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Transcript Drawer */}
      {drawerCase && (
        <>
          <div className="fixed inset-0 z-30 bg-black/40" onClick={() => setDrawerCase(null)} />
          <div className="fixed right-0 top-10 bottom-0 z-40 w-[460px] bg-slate-900 border-l border-slate-800 flex flex-col shadow-2xl">
            <div className="flex items-center justify-between px-5 py-3 border-b border-slate-800">
              <div>
                <p className="text-xs font-mono text-indigo-300">{drawerCase.case_id}</p>
                <p className="text-sm font-semibold text-white mt-0.5">{drawerCase.summary || 'No summary'}</p>
              </div>
              <button onClick={() => setDrawerCase(null)} className="p-1.5 rounded-lg hover:bg-slate-800 text-slate-400 transition-colors">
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              {eventsLoading ? (
                <div className="flex items-center gap-2 text-slate-500 text-sm pt-4">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Loading transcript…
                </div>
              ) : events.length === 0 ? (
                drawerCase.user_description || drawerCase.resolution_text ? (
                  <div className="space-y-3">
                    {drawerCase.user_description && (
                      <div className="rounded-xl px-4 py-3 text-sm bg-blue-950/60 text-blue-100 border border-blue-800/40">
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-xs font-semibold text-blue-400 uppercase">👤 User Inquiry</span>
                          <span className="text-[10px] text-slate-500">{drawerCase.created_at ? new Date(drawerCase.created_at).toLocaleTimeString() : ''}</span>
                        </div>
                        <p className="whitespace-pre-wrap leading-relaxed">{drawerCase.user_description}</p>
                      </div>
                    )}
                    {drawerCase.resolution_text && (
                      <div className="rounded-xl px-4 py-3 text-sm bg-slate-800 text-slate-200">
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-xs font-semibold text-emerald-400 uppercase">🤖 Emma Resolution</span>
                          <span className="text-[10px] text-slate-500">{drawerCase.closed_at ? new Date(drawerCase.closed_at).toLocaleTimeString() : ''}</span>
                        </div>
                        <p className="whitespace-pre-wrap leading-relaxed">{drawerCase.resolution_text}</p>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-slate-500 text-sm pt-4">No events found for this case.</p>
                )
              ) : (
                events.map((evt, i) => (
                  <div key={i} className={`rounded-xl px-4 py-3 text-sm ${evt.sender === 'ai' ? 'bg-slate-800 text-slate-200' : 'bg-blue-950/60 text-blue-100 border border-blue-800/40'}`}>
                    <div className="flex items-center justify-between mb-1">
                      <span className="text-xs font-semibold text-slate-400 uppercase">{evt.sender === 'ai' ? '🤖 Emma' : '👤 User'}</span>
                      <span className="text-[10px] text-slate-600">{evt.timestamp ? new Date(evt.timestamp).toLocaleTimeString() : ''}</span>
                    </div>
                    <p className="whitespace-pre-wrap leading-relaxed">{evt.content}</p>
                  </div>
                ))
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default CaseHistory;
