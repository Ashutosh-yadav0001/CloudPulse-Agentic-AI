import React, { useState, useEffect } from 'react';
import { useIsAuthenticated, useMsal } from '@azure/msal-react';
import { InteractionStatus } from '@azure/msal-browser';
import { LoginPage } from './components/LoginPage';
import { UserChat } from './components/UserChat';
import { AdminPanel } from './components/AdminPanel';
import { AccessDenied } from './components/AccessDenied';
import { AgentTraceStep } from './types';
import { Bot, Sliders, LogOut, ChevronDown, Loader2, ShieldAlert } from 'lucide-react';
import { isAdminEmail } from './auth/msalConfig';

interface AppUser {
  userId: string;
  name: string;
  email: string;
  role: 'Admin' | 'End User';
  hasChatGPTSeat: boolean;
  provider: 'Microsoft Entra ID' | 'Local Dev';
}

const CUSTOM_USER_KEY = 'cloudpulse_support_user_session';

export function App() {
  const { instance, accounts, inProgress } = useMsal();
  const isAuthenticated = useIsAuthenticated();
  // Hash-based routing: #/admin or #/ (default)
  const [hash, setHash] = useState(() => window.location.hash || '#/');
  const [traces] = useState<AgentTraceStep[]>([]);
  const [activeCaseId] = useState<string | null>(null);
  const [showUserMenu, setShowUserMenu] = useState(false);
  const [authTimeoutReached, setAuthTimeoutReached] = useState(false);

  // Listen for hash changes (browser back/forward + programmatic)
  useEffect(() => {
    const onHashChange = () => setHash(window.location.hash || '#/');
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  // Dismiss user dropdown cleanly on Escape
  useEffect(() => {
    if (!showUserMenu) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setShowUserMenu(false);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [showUserMenu]);


  // Check if a quick-test user is saved in localStorage
  const [customUser, setCustomUser] = useState<AppUser | null>(() => {
    try {
      const saved = localStorage.getItem(CUSTOM_USER_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });

  // Timeout guard: If MSAL gets stuck in Startup/HandleRedirect for >2.5s, don't freeze UI
  useEffect(() => {
    const timer = setTimeout(() => {
      setAuthTimeoutReached(true);
    }, 2500);
    return () => clearTimeout(timer);
  }, []);

  // Determine current active user
  let currentUser: AppUser | null = customUser;

  // If no custom user, check Microsoft account
  const msalAccount = instance.getActiveAccount() || (accounts && accounts.length > 0 ? accounts[0] : null);
  const isMsalLoggedIn = (isAuthenticated || !!msalAccount) && !!msalAccount;

  if (!currentUser && isMsalLoggedIn && msalAccount) {
    const claims = (msalAccount.idTokenClaims || {}) as Record<string, any>;
    const email: string = msalAccount.username || claims.email || claims.preferred_username || '';
    const name: string = msalAccount.name || claims.name || (email ? email.split('@')[0] : 'Enterprise Employee');
    const isAdmin = isAdminEmail(email);

    currentUser = {
      userId: msalAccount.localAccountId || 'MS-' + (email ? email.split('@')[0] : 'user'),
      name: name,
      email: email,
      role: isAdmin ? 'Admin' : 'End User',
      hasChatGPTSeat: true,
      provider: 'Microsoft Entra ID',
    };
  }

  // Handle Quick Test Login (Admin or End User)
  const handleQuickLogin = (email: string, name: string) => {
    const isAdmin = isAdminEmail(email);
    const user: AppUser = {
      userId: 'EMP-' + Math.abs(email.split('').reduce((acc, c) => acc + c.charCodeAt(0), 0) % 100000),
      name: name,
      email: email,
      role: isAdmin ? 'Admin' : 'End User',
      hasChatGPTSeat: true,
      provider: 'Local Dev',
    };
    localStorage.setItem(CUSTOM_USER_KEY, JSON.stringify(user));
    setCustomUser(user);
    if (!isAdmin) {
      window.location.hash = '#/';
    }
  };

  // Handle Logout
  const handleLogout = () => {
    localStorage.removeItem(CUSTOM_USER_KEY);
    setCustomUser(null);
    if (isMsalLoggedIn) {
      instance.logoutRedirect({
        postLogoutRedirectUri: window.location.origin,
      });
    }
  };

  // Show loading spinner ONLY if MSAL is actively processing and timeout not reached
  const isInitializing =
    !authTimeoutReached &&
    (inProgress === InteractionStatus.Startup || inProgress === InteractionStatus.HandleRedirect);

  if (isInitializing && !currentUser) {
    return (
      <div className="min-h-screen bg-slate-950 flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-8 h-8 text-blue-500 animate-spin" />
          <p className="text-slate-400 text-sm">Loading CloudPulse SRE Hub…</p>
        </div>
      </div>
    );
  }

  // If not logged in, show the revamped LoginPage
  if (!currentUser) {
    return <LoginPage onQuickLogin={handleQuickLogin} />;
  }

  const userIsAdmin = currentUser.role === 'Admin';
  const initials = currentUser.name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const isPort5174 = window.location.port === '5174';

  return (
    <div className="min-h-screen bg-[#030712] text-slate-100 font-sans selection:bg-blue-600 selection:text-white">
      {/* Top Bar Header */}
      <div className="fixed top-0 left-0 right-0 z-50 flex items-center justify-between px-5 h-12 bg-slate-950/80 backdrop-blur-xl border-b border-white/[0.08] shadow-lg shadow-black/40">
        
        {/* Left: Brand Identity */}
        <div className="flex items-center gap-3">
          <div className={`w-7 h-7 rounded-lg flex items-center justify-center shadow-md ${
            isPort5174 
              ? 'bg-gradient-to-tr from-amber-500 to-orange-600 shadow-amber-500/25 ring-1 ring-amber-400/30' 
              : 'bg-gradient-to-tr from-blue-600 via-indigo-600 to-cyan-400 shadow-blue-500/25 ring-1 ring-cyan-400/30'
          }`}>
            {isPort5174 ? <Sliders className="w-3.5 h-3.5 text-white" /> : <Bot className="w-3.5 h-3.5 text-white" />}
          </div>
          <div className="flex items-center gap-2">
            <span className="text-sm font-bold text-white tracking-tight">Emma</span>
            <span className="text-slate-600 text-xs">/</span>
            <span className="text-xs font-medium text-slate-300">
              {isPort5174 ? 'SRE & IT Operations Hub' : 'Enterprise Support Assistant'}
            </span>
          </div>
        </div>

        {/* Center: Status Badge */}
        <div className="hidden sm:flex items-center gap-2 px-2.5 py-1 rounded-full bg-slate-900/80 border border-white/[0.06] text-[11px] font-medium">
          <span className="relative flex h-2 w-2">
            <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${isPort5174 ? 'bg-amber-400' : 'bg-emerald-400'}`} />
            <span className={`relative inline-flex rounded-full h-2 w-2 ${isPort5174 ? 'bg-amber-500' : 'bg-emerald-500'}`} />
          </span>
          <span className="text-slate-400">
            {isPort5174 ? 'Port :5174 Admin SRE Active' : 'Port :5173 Live LPU Engine'}
          </span>
        </div>

        {/* Right: Authenticated User Dropdown */}
        <div className="relative">
          <button
            onClick={() => setShowUserMenu(!showUserMenu)}
            className="flex items-center gap-2.5 px-2.5 py-1.5 rounded-xl bg-slate-900/90 border border-white/[0.08] hover:border-white/[0.18] hover:bg-slate-800/80 transition-all text-xs text-slate-200 shadow-sm"
          >
            <div className={`w-6 h-6 rounded-lg flex items-center justify-center text-white text-[10px] font-bold shrink-0 shadow-sm ${
              isPort5174 ? 'bg-gradient-to-br from-amber-500 to-orange-600' : 'bg-gradient-to-br from-blue-600 to-cyan-500'
            }`}>
              {initials}
            </div>
            <span className="hidden sm:inline max-w-[130px] truncate font-semibold">{currentUser.name}</span>
            <ChevronDown className={`w-3.5 h-3.5 text-slate-400 transition-transform duration-200 shrink-0 ${showUserMenu ? 'rotate-180' : ''}`} />
          </button>

          {showUserMenu && (
            <>
              {/* Click-outside backdrop */}
              <div className="fixed inset-0 z-40" onClick={() => setShowUserMenu(false)} />

              <div className="absolute right-0 mt-1 w-64 bg-slate-900 border border-slate-800 rounded-xl shadow-2xl overflow-hidden z-50">
                {/* Account Details */}
                <div className="px-4 py-3 border-b border-slate-800">
                  <div className="flex items-center gap-2.5">
                    <div className={`w-9 h-9 rounded-xl flex items-center justify-center text-white text-sm font-bold shrink-0 ${
                      isPort5174 ? 'bg-amber-600' : 'bg-blue-600'
                    }`}>
                      {initials}
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-white truncate">{currentUser.name}</p>
                      <p className="text-[11px] text-slate-400 truncate">{currentUser.email}</p>
                      <div className="flex items-center gap-1 mt-0.5">
                        <svg width="10" height="10" viewBox="0 0 21 21" xmlns="http://www.w3.org/2000/svg">
                          <rect x="1" y="1" width="9" height="9" fill="#F25022"/>
                          <rect x="11" y="1" width="9" height="9" fill="#7FBA00"/>
                          <rect x="1" y="11" width="9" height="9" fill="#00A4EF"/>
                          <rect x="11" y="11" width="9" height="9" fill="#FFB900"/>
                        </svg>
                        <span className="text-[10px] text-slate-500">{currentUser.provider}</span>
                      </div>
                    </div>
                  </div>
                </div>

                {/* Role Badge */}
                <div className="px-4 py-2 border-b border-slate-800">
                  <div className={`flex items-center gap-1.5 text-[11px] font-semibold ${
                    isPort5174 ? 'text-amber-400' : 'text-blue-400'
                  }`}>
                    {isPort5174 ? <ShieldAlert className="w-3 h-3" /> : <Bot className="w-3 h-3" />}
                    <span>Role: {currentUser.role}</span>
                  </div>
                </div>

                {/* Sign out */}
                <button
                  onClick={handleLogout}
                  className="w-full flex items-center gap-2 px-4 py-2.5 text-xs text-rose-400 hover:bg-rose-950/40 transition-colors"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  Sign out
                </button>
              </div>
            </>
          )}
        </div>
      </div>

      {/* Main View Area: 100% Port Dedicated */}
      <div className="pt-12 h-screen overflow-hidden">
        {isPort5174 ? (
          userIsAdmin ? (
            <AdminPanel traces={traces} activeCaseId={activeCaseId} />
          ) : (
            <AccessDenied />
          )
        ) : (
          <UserChat currentUser={currentUser} />
        )}
      </div>


    </div>
  );
}

export default App;
