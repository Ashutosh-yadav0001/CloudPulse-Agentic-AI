import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { PublicClientApplication, EventType, AuthenticationResult } from '@azure/msal-browser';
import { MsalProvider } from '@azure/msal-react';
import { msalConfig } from './auth/msalConfig';
import './index.css';
import App from './App.tsx';

const msalInstance = new PublicClientApplication(msalConfig);

async function startApp() {
  // If running inside an MSAL popup window, only let MSAL process the hash and exit.
  // Do NOT render the React application inside the popup.
  if (window.opener && window.name && window.name.startsWith('msal.')) {
    await msalInstance.initialize();
    await msalInstance.handleRedirectPromise();
    return;
  }

  // Step 1: Initialize MSAL
  await msalInstance.initialize();

  // Step 2: Handle redirect responses (from loginRedirect)
  try {
    const response = await msalInstance.handleRedirectPromise();
    if (response && response.account) {
      msalInstance.setActiveAccount(response.account);
    }
  } catch (err) {
    console.error('MSAL redirect handling error:', err);
  }

  // Step 3: Check existing accounts
  const accounts = msalInstance.getAllAccounts();
  if (accounts.length > 0 && !msalInstance.getActiveAccount()) {
    msalInstance.setActiveAccount(accounts[0]);
  }

  // Step 4: Event callback for login success
  msalInstance.addEventCallback((event) => {
    if (event.eventType === EventType.LOGIN_SUCCESS && event.payload) {
      const payload = event.payload as AuthenticationResult;
      if (payload && payload.account) {
        msalInstance.setActiveAccount(payload.account);
      }
    }
  });

  // Step 5: Mount application
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <MsalProvider instance={msalInstance}>
        <App />
      </MsalProvider>
    </StrictMode>,
  );
}

startApp().catch((err) => {
  console.error('Failed to start application:', err);
  // Fallback mount even if MSAL init had an issue
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <MsalProvider instance={msalInstance}>
        <App />
      </MsalProvider>
    </StrictMode>,
  );
});
