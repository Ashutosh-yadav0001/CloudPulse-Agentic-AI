import { Configuration, PopupRequest } from '@azure/msal-browser';

export const TENANT_ID = 'a08bec94-3764-4f0b-ae13-ca92b5c0146f';
export const CLIENT_ID = '039c8b86-9d48-40a5-8123-bf3a2054cab5';

// Redirect URI: defaults to window.location.origin, but can be overridden via VITE_AZURE_REDIRECT_URI
const resolvedRedirectUri = (typeof window !== 'undefined' && (import.meta as any).env?.VITE_AZURE_REDIRECT_URI) 
  ? (import.meta as any).env.VITE_AZURE_REDIRECT_URI 
  : (typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5173');

export const msalConfig: Configuration = {
  auth: {
    clientId: CLIENT_ID,
    authority: `https://login.microsoftonline.com/${TENANT_ID}`,
    redirectUri: resolvedRedirectUri,
    postLogoutRedirectUri: resolvedRedirectUri,
  },
  cache: {
    cacheLocation: 'localStorage',
  },
};

// Scopes for reading user profile from Microsoft Graph
export const loginRequest: PopupRequest = {
  scopes: ['openid', 'profile', 'email', 'User.Read'],
};

// ============================================
// RBAC — Role-Based Access Control
// ============================================
// Admin emails — these users see the Admin Console toggle
// All other authenticated users are treated as end-users (chat only)
export const ADMIN_EMAILS: string[] = [
  'admin@techashu.tech',
];

// End-user emails (explicitly listed for clarity, but ALL authenticated users are end-users by default)
export const ENDUSER_EMAILS: string[] = [
  'ashutosh@techashu.tech',
];

/**
 * Check if an email has admin privileges.
 * Case-insensitive comparison.
 */
export function isAdminEmail(email: string): boolean {
  return ADMIN_EMAILS.some(
    (adminEmail) => adminEmail.toLowerCase() === email.toLowerCase()
  );
}
