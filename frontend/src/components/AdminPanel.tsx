import React, { useState, useEffect } from 'react';
import {
  LayoutDashboard, Headphones, BookOpen, Cpu,
  Bot, ShieldCheck, UserCheck, ChevronDown, X,
  AlertTriangle, CheckCircle2, Clock, TrendingUp, Users,
  FileText, Activity, Sliders, Settings, AlertOctagon
} from 'lucide-react';
import { Dashboard } from './Dashboard';
import { KnowledgeHub } from './KnowledgeHub';
import { ResolverWorkbench } from './ResolverWorkbench';
import { TraceInspector } from './TraceInspector';
import { AdminSettings } from './AdminSettings';
import { CaseHistory } from './CaseHistory';
import { AdminPerformance } from './AdminPerformance';
import { IncidentTracker } from './IncidentTracker';
import { api } from '../services/api';
import { AgentTraceStep } from '../types';

const PRESET_USERS = [
  { userId: 'EMP-98214', name: 'Arun Kumar', email: 'arun.kumar@enterprise.com', role: 'DevOps Engineer', hasChatGPTSeat: false },
  { userId: 'EMP-10291', name: 'Vikram Sharma', email: 'vikram.sharma@enterprise.com', role: 'Staff SRE Engineer', hasChatGPTSeat: true },
  { userId: 'EMP-50821', name: 'Amit Deshmukh', email: 'amit.deshmukh@enterprise.com', role: 'Engineering Manager', hasChatGPTSeat: true },
];

interface AdminPanelProps {
  traces: AgentTraceStep[];
  activeCaseId: string | null;
}

export const AdminPanel: React.FC<AdminPanelProps> = ({ traces, activeCaseId }) => {
  const [activeTab, setActiveTab] = useState('dashboard');
  const [currentUser, setCurrentUser] = useState(PRESET_USERS[0]);
  const [escalationsCount, setEscalationsCount] = useState(0);
  const [draftsCount, setDraftsCount] = useState(0);
  const [showUserMenu, setShowUserMenu] = useState(false);

  const refresh = async () => {
    try {
      const cases = await api.getCases();
      setEscalationsCount(cases.filter(c => c.status === 'Human Handling' || c.status === 'Escalated').length);
      const kbs = await api.getKnowledge();
      setDraftsCount(kbs.filter(k => k.status === 'Draft').length);
    } catch (e) { console.error(e); }
  };

  useEffect(() => {
    refresh();
    const t = setInterval(refresh, 15000);
    return () => clearInterval(t);
  }, []);

  const NAV = [
    { id: 'dashboard', label: 'Operations Dashboard', icon: LayoutDashboard, color: 'text-blue-400' },
    { id: 'incidents', label: 'Incident & SLA Tracker', icon: AlertOctagon, color: 'text-rose-400', badge: escalationsCount },
    { id: 'workbench', label: 'Resolver Workbench', icon: Headphones, color: 'text-amber-400' },
    { id: 'knowledge', label: 'Knowledge SOP Hub', icon: BookOpen, color: 'text-emerald-400', badge: draftsCount },
    { id: 'case_history', label: 'Case History', icon: FileText, color: 'text-indigo-400' },
    { id: 'performance', label: 'Performance & Latency', icon: Activity, color: 'text-pink-400' },
    { id: 'traces', label: 'Agent Reasoning Traces', icon: Cpu, color: 'text-cyan-400' },
    { id: 'settings', label: 'LLM & Model Settings', icon: Settings, color: 'text-violet-400' },
  ];

  return (
    <div className="flex h-screen bg-[#030712] text-slate-100 font-sans">
      {/* Left Sidebar Nav */}
      <div className="w-64 shrink-0 bg-slate-950/80 backdrop-blur-xl border-r border-white/[0.08] flex flex-col shadow-2xl shadow-black/40">
        {/* Brand */}
        <div className="p-4 border-b border-white/[0.08]">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-amber-500 via-orange-500 to-rose-500 flex items-center justify-center shadow-lg shadow-orange-500/25 ring-1 ring-orange-400/30">
              <Sliders className="w-4 h-4 text-white" />
            </div>
            <div>
              <p className="text-xs font-bold text-white tracking-tight flex items-center gap-1.5">
                <span>CloudPulse Admin</span>
                <span className="px-1 py-0.2 rounded text-[8px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30">SRE</span>
              </p>
              <p className="text-[10px] text-slate-400">Autonomous Reliability Engine</p>
            </div>
          </div>
        </div>

        {/* System Status Chips */}
        <div className="px-3 py-3 border-b border-white/[0.08] space-y-1.5">
          <p className="text-[9px] font-bold uppercase tracking-wider text-slate-500 px-1 mb-1">Infrastructure Health</p>
          {[
            { label: 'Neon PostgreSQL (pgvector)', ok: true },
            { label: 'In-Memory Session Cache', ok: true },
            { label: 'Groq LPU (gpt-oss-20b)', ok: true },
            { label: 'FastAPI Backend Engine', ok: true },
            { label: 'LangSmith Tracing Bus', ok: true },
          ].map(s => (
            <div key={s.label} className="flex items-center justify-between text-[10px] px-2.5 py-1 rounded-lg bg-slate-900/60 border border-white/[0.04]">
              <span className="text-slate-400 truncate pr-1">{s.label}</span>
              <span className={`flex items-center gap-1 font-semibold shrink-0 ${s.ok ? 'text-emerald-400' : 'text-rose-400'}`}>
                <span className={`w-1.5 h-1.5 rounded-full ${s.ok ? 'bg-emerald-400' : 'bg-rose-400'} animate-pulse`} />
                {s.ok ? 'Live' : 'Down'}
              </span>
            </div>
          ))}
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {NAV.map(item => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-medium transition-all group ${
                  isActive
                    ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white shadow-lg shadow-blue-500/25 ring-1 ring-white/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-slate-900/80 border border-transparent hover:border-white/[0.05]'
                }`}
              >
                <span className="flex items-center gap-2.5 min-w-0">
                  <item.icon className={`w-4 h-4 shrink-0 transition-transform group-hover:scale-110 ${isActive ? 'text-white' : item.color}`} />
                  <span className="truncate">{item.label}</span>
                </span>
                {item.badge && item.badge > 0 ? (
                  <span className="px-1.5 py-0.5 rounded-full text-[9px] font-bold bg-rose-500 text-white shadow-sm shadow-rose-500/30 shrink-0">
                    {item.badge}
                  </span>
                ) : null}
              </button>
            );
          })}
        </nav>

        {/* Persona Switcher at Bottom */}
        <div className="p-3 border-t border-slate-800">
          <div className="relative">
            <button
              onClick={() => setShowUserMenu(!showUserMenu)}
              className="w-full flex items-center gap-2 px-3 py-2 rounded-xl bg-slate-950 border border-slate-800 hover:border-slate-700 transition-colors text-xs"
            >
              <div className="w-6 h-6 rounded-lg bg-blue-600 flex items-center justify-center text-white text-[10px] font-bold shrink-0">
                {currentUser.name[0]}
              </div>
              <div className="flex-1 text-left min-w-0">
                <p className="font-semibold text-slate-200 truncate">{currentUser.name}</p>
                <p className="text-[10px] text-slate-500 truncate">{currentUser.role}</p>
              </div>
              <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform shrink-0 ${showUserMenu ? 'rotate-180' : ''}`} />
            </button>

            {showUserMenu && (
              <div className="absolute bottom-full mb-1 left-0 w-full bg-slate-900 border border-slate-800 rounded-xl shadow-2xl overflow-hidden z-50">
                {PRESET_USERS.map(u => (
                  <button
                    key={u.userId}
                    onClick={() => { setCurrentUser(u); setShowUserMenu(false); }}
                    className={`w-full flex items-center gap-2 px-3 py-2 text-left text-xs transition-colors ${
                      currentUser.userId === u.userId ? 'bg-blue-600 text-white' : 'text-slate-300 hover:bg-slate-800'
                    }`}
                  >
                    <div className="w-6 h-6 rounded-lg bg-slate-700 flex items-center justify-center font-bold text-[10px] shrink-0">
                      {u.name[0]}
                    </div>
                    <div className="min-w-0">
                      <p className="font-medium truncate">{u.name}</p>
                      <p className={`text-[10px] truncate ${currentUser.userId === u.userId ? 'text-blue-200' : 'text-slate-500'}`}>
                        {u.hasChatGPTSeat ? '✓ Licensed' : '○ No Seat'}
                      </p>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex items-center gap-1.5 mt-2 px-2 text-[10px] text-emerald-400">
            <ShieldCheck className="w-3 h-3" />
            <span>Entra ID SSO Verified</span>
          </div>
        </div>
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-hidden flex flex-col">
        {/* Top Bar */}
        <div className="px-6 py-3.5 border-b border-slate-800 bg-slate-900/80 backdrop-blur-md flex items-center justify-between shrink-0">
          <div>
            <h1 className="text-sm font-bold text-white">
              {NAV.find(n => n.id === activeTab)?.label}
            </h1>
            <p className="text-[11px] text-slate-400">CloudPulse — Enterprise Agentic SRE & Cloud Support Hub — Admin Console</p>
          </div>
          <div className="flex items-center gap-2 text-[11px]">
            <span className="px-2.5 py-1 rounded-lg bg-slate-800 border border-slate-700 text-slate-300 font-mono">
              v2.1.0
            </span>
            {activeCaseId && (
              <span className="px-2.5 py-1 rounded-lg bg-blue-950 border border-blue-700/40 text-blue-300 font-mono">
                Active: {activeCaseId}
              </span>
            )}
          </div>
        </div>

        {/* Tab Content */}
        <div className="flex-1 overflow-auto">
          {activeTab === 'dashboard' && <Dashboard />}
          {activeTab === 'incidents' && <IncidentTracker />}
          {activeTab === 'workbench' && <ResolverWorkbench onCaseResolved={refresh} />}
          {activeTab === 'knowledge' && <KnowledgeHub />}
          {activeTab === 'case_history' && <CaseHistory />}
          {activeTab === 'performance' && <AdminPerformance />}
          {activeTab === 'traces' && <TraceInspector traces={traces} activeCaseId={activeCaseId} />}
          {activeTab === 'settings' && (
            <div className="p-6">
              <AdminSettings />
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

