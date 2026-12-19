import React, { useState } from 'react';
import { useMsal } from '@azure/msal-react';
import { loginRequest } from '../auth/msalConfig';
import { Bot, Shield, ArrowRight, UserCheck } from 'lucide-react';

interface LoginPageProps {
  onQuickLogin?: (email: string, name: string) => void;
}

export const LoginPage: React.FC<LoginPageProps> = ({ onQuickLogin }) => {
  const { instance } = useMsal();
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Microsoft Full-Page Redirect Flow
  const handleLoginRedirect = async () => {
    setIsLoading(true);
    setError(null);
    try {
      await instance.loginRedirect(loginRequest);
    } catch (e: any) {
      setError('Single Sign-On encountered an issue. You can continue using Employee Login below.');
      setIsLoading(false);
    }
  };

  const isPort5174 = window.location.port === '5174';

  return (
    <div className="min-h-screen bg-[#030712] flex flex-col items-center justify-center px-4 font-sans selection:bg-blue-600 selection:text-white relative overflow-hidden">
      {/* Dynamic ambient blur lighting */}
      <div className={`fixed inset-0 pointer-events-none ${
        isPort5174
          ? 'bg-[radial-gradient(circle_at_50%_20%,rgba(245,158,11,0.18),transparent_50%),radial-gradient(circle_at_80%_80%,rgba(239,68,68,0.12),transparent_50%)]'
          : 'bg-[radial-gradient(circle_at_50%_20%,rgba(59,130,246,0.22),transparent_50%),radial-gradient(circle_at_20%_80%,rgba(6,182,212,0.15),transparent_50%)]'
      }`} />

      {/* Decorative background grid pattern */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#1f293708_1px,transparent_1px),linear-gradient(to_bottom,#1f293708_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_50%,#000_70%,transparent_100%)] pointer-events-none" />

      <div className="relative w-full max-w-md z-10">
        {/* Main Card */}
        <div className="bg-slate-950/70 backdrop-blur-2xl border border-white/[0.1] rounded-3xl shadow-2xl shadow-black/80 p-8 sm:p-9 space-y-6">
          
          {/* Header */}
          <div className="flex flex-col items-center text-center space-y-3">
            <div className={`w-16 h-16 rounded-2xl flex items-center justify-center shadow-xl ring-1 ${
              isPort5174
                ? 'bg-gradient-to-tr from-amber-500 via-orange-500 to-rose-600 shadow-orange-500/30 ring-orange-400/40'
                : 'bg-gradient-to-tr from-blue-600 via-indigo-600 to-cyan-400 shadow-blue-500/30 ring-cyan-400/40'
            }`}>
              {isPort5174 ? <Shield className="w-8 h-8 text-white" /> : <Bot className="w-8 h-8 text-white" />}
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white tracking-tight">
                {isPort5174 ? 'CloudPulse · SRE Portal' : 'Emma Support Hub'}
              </h1>
              <p className="text-xs text-slate-400 mt-1.5 max-w-xs leading-relaxed">
                {isPort5174
                  ? 'Autonomous Technical Support & Incident Reliability Engineering'
                  : 'AI-guided troubleshooting for Kubernetes, Docker, Cloud IAM, and Developer Pipelines.'}
              </p>
            </div>
          </div>

          {/* Port 5174: Pure Admin Login */}
          {isPort5174 ? (
            <div className="space-y-3 pt-1">
              <button
                onClick={handleLoginRedirect}
                disabled={isLoading}
                className="w-full flex items-center justify-center gap-3 px-4 py-3.5 rounded-2xl bg-white hover:bg-slate-100 text-slate-900 font-semibold text-sm transition-all shadow-md shadow-white/5 active:scale-[0.99] disabled:opacity-60 disabled:cursor-not-allowed group"
              >
                {isLoading ? (
                  <div className="w-4 h-4 border-2 border-slate-400 border-t-slate-800 rounded-full animate-spin" />
                ) : (
                  <svg width="18" height="18" viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg">
                    <rect x="1" y="1" width="9" height="9" fill="#F25022"/>
                    <rect x="11" y="1" width="9" height="9" fill="#7FBA00"/>
                    <rect x="1" y="11" width="9" height="9" fill="#00A4EF"/>
                    <rect x="11" y="11" width="9" height="9" fill="#FFB900"/>
                  </svg>
                )}
                <span>Sign in with Microsoft (Admin)</span>
              </button>

              {onQuickLogin && (
                <button
                  onClick={() => onQuickLogin('admin@techashu.tech', 'System Administrator')}
                  className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-2xl bg-gradient-to-r from-amber-600 to-orange-600 hover:from-amber-500 hover:to-orange-500 text-white font-medium text-sm transition-all shadow-md shadow-amber-600/20 active:scale-[0.99]"
                >
                  <Shield className="w-4 h-4" />
                  <span>Access Admin Console</span>
                  <ArrowRight className="w-4 h-4 ml-1 opacity-75" />
                </button>
              )}

              <div className="pt-2 text-center border-t border-slate-800/60 mt-4">
                <a
                  href="http://localhost:5173"
                  className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-blue-400 transition-colors"
                >
                  <Bot className="w-3.5 h-3.5 text-blue-400" />
                  <span>Switch to Employee Support Chat &rarr;</span>
                </a>
              </div>
            </div>
          ) : (
            /* Port 5173: Pure End-User Login */
            <div className="space-y-3 pt-1">
              <button
                onClick={handleLoginRedirect}
                disabled={isLoading}
                className="w-full flex items-center justify-center gap-3 px-4 py-3.5 rounded-2xl bg-white hover:bg-slate-100 text-slate-900 font-semibold text-sm transition-all shadow-md shadow-white/5 active:scale-[0.99] disabled:opacity-60 disabled:cursor-not-allowed group"
              >
                {isLoading ? (
                  <div className="w-4 h-4 border-2 border-slate-400 border-t-slate-800 rounded-full animate-spin" />
                ) : (
                  <svg width="18" height="18" viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg">
                    <rect x="1" y="1" width="9" height="9" fill="#F25022"/>
                    <rect x="11" y="1" width="9" height="9" fill="#7FBA00"/>
                    <rect x="1" y="11" width="9" height="9" fill="#00A4EF"/>
                    <rect x="11" y="11" width="9" height="9" fill="#FFB900"/>
                  </svg>
                )}
                <span>Sign in with Microsoft (SSO)</span>
              </button>

              {onQuickLogin && (
                <button
                  onClick={() => onQuickLogin('ashutosh@techashu.tech', 'Ashutosh Yadav')}
                  className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-2xl bg-blue-600 hover:bg-blue-500 text-white font-medium text-sm transition-all shadow-md shadow-blue-600/20 active:scale-[0.99]"
                >
                  <UserCheck className="w-4 h-4" />
                  <span>Start Chatting with Emma</span>
                  <ArrowRight className="w-4 h-4 ml-1 opacity-75" />
                </button>
              )}

              <div className="pt-2 text-center border-t border-slate-800/60 mt-4">
                <a
                  href="http://localhost:5174"
                  className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-amber-400 transition-colors"
                >
                  <Shield className="w-3.5 h-3.5 text-amber-500" />
                  <span>Admin Login Portal &rarr;</span>
                </a>
              </div>
            </div>
          )}

          {/* Error notice if SSO issue */}
          {error && (
            <div className="p-3 rounded-xl bg-slate-800/80 border border-slate-700 text-xs text-slate-300 text-center">
              {error}
            </div>
          )}
        </div>

        {/* Clean, Non-Technical Footer */}
        <p className="text-center text-[11px] text-slate-500 mt-4">
          CloudPulse — Enterprise SRE Support Platform
        </p>
      </div>
    </div>
  );
};

export default LoginPage;
