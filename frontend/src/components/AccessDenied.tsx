import React from 'react';
import { ShieldAlert, ArrowLeft } from 'lucide-react';

export const AccessDenied: React.FC = () => (
  <div className="flex h-full flex-col items-center justify-center bg-slate-950 text-white gap-4 px-6">
    <div className="w-16 h-16 rounded-2xl bg-red-900/40 border border-red-700/50 flex items-center justify-center">
      <ShieldAlert className="w-8 h-8 text-red-400" />
    </div>
    <div className="text-center">
      <h1 className="text-2xl font-bold text-white mb-2">403 – Access Denied</h1>
      <p className="text-slate-400 text-sm max-w-sm">
        The Admin Portal is restricted to authorised CloudPulse administrators.
        If you believe this is an error, please contact your system administrator.
      </p>
    </div>
    <a
      href="http://localhost:5173"
      className="flex items-center gap-2 mt-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm text-white font-medium transition-colors shadow-md shadow-blue-600/20"
    >
      <ArrowLeft className="w-4 h-4" />
      Go to End-User Support Portal (Port 5173)
    </a>
  </div>
);

export default AccessDenied;
