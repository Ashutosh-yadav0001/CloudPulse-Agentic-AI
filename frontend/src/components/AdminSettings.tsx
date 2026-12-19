import React, { useState, useEffect } from 'react';
import {
  Settings, Bot, Key, Cpu, CheckCircle2, AlertCircle,
  RefreshCw, Zap, Shield, Globe, Eye, EyeOff, Sparkles, Server,
  ExternalLink, Activity, Flame
} from 'lucide-react';
import { api } from '../services/api';

interface OllamaModelItem {
  name: string;
  size: string;
}

export const AdminSettings: React.FC = () => {
  const [provider, setProvider] = useState<'groq' | 'openai' | 'gemini' | 'ollama'>('groq');
  const [model, setModel] = useState('llama-3.3-70b-versatile');
  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [hasExistingKey, setHasExistingKey] = useState(false);
  const [webhookUrl, setWebhookUrl] = useState('');
  const [ollamaBaseUrl, setOllamaBaseUrl] = useState('http://127.0.0.1:11434');
  const [installedOllamaModels, setInstalledOllamaModels] = useState<OllamaModelItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [testingModel, setTestingModel] = useState(false);
  const [testResult, setTestResult] = useState<{ latencyMs: number; preview: string } | null>(null);

  // LangSmith Tracing State
  const [langsmithEnabled, setLangsmithEnabled] = useState(true);
  const [langsmithProject, setLangsmithProject] = useState('OpenAI-Support-Hub');
  const [langsmithApiKey, setLangsmithApiKey] = useState('');
  const [hasLangsmithKey, setHasLangsmithKey] = useState(false);
  const [showLangsmithKey, setShowLangsmithKey] = useState(false);
  const [langsmithDashboardUrl, setLangsmithDashboardUrl] = useState('https://smith.langchain.com');
  const [isSavingLangsmith, setIsSavingLangsmith] = useState(false);
  const [langsmithSuccess, setLangsmithSuccess] = useState<string | null>(null);

  // Pydantic Logfire State
  const [logfireToken, setLogfireToken] = useState('');
  const [hasLogfireToken, setHasLogfireToken] = useState(false);
  const [showLogfireToken, setShowLogfireToken] = useState(false);
  const [logfireMode, setLogfireMode] = useState<'cloud' | 'local_console'>('local_console');
  const [isSavingLogfire, setIsSavingLogfire] = useState(false);
  const [logfireSuccess, setLogfireSuccess] = useState<string | null>(null);

  // Load current configuration
  const loadConfig = async () => {
    setIsLoading(true);
    let activeProvider = provider;
    let activeOllamaUrl = ollamaBaseUrl;
    try {
      const config = await api.getAdminSettings();
      if (config.provider) {
        setProvider(config.provider as any);
        activeProvider = config.provider;
      }
      if (config.model) setModel(config.model);
      if (config.ollama_base_url) {
        setOllamaBaseUrl(config.ollama_base_url);
        activeOllamaUrl = config.ollama_base_url;
      }
      if (config.escalation_webhook_url) setWebhookUrl(config.escalation_webhook_url);
      setHasExistingKey(!!config.has_api_key);
    } catch (e) {
      console.warn('Could not load current settings:', e);
    }

    // Only probe local Ollama models when Ollama is the configured provider
    if (activeProvider === 'ollama') {
      try {
        const models = await api.getOllamaModels(activeOllamaUrl);
        setInstalledOllamaModels(models);
      } catch (e) {
        console.warn('Could not load Ollama models:', e);
      }
    }

    // Load LangSmith configuration
    try {
      const ls = await api.getLangSmithConfig();
      if (ls) {
        setLangsmithEnabled(ls.enabled ?? true);
        if (ls.project) setLangsmithProject(ls.project);
        setHasLangsmithKey(!!ls.has_api_key);
        if (ls.dashboard_url) setLangsmithDashboardUrl(ls.dashboard_url);
      }
    } catch (e) {
      console.warn('Could not load LangSmith settings:', e);
    }

    // Load Logfire configuration
    try {
      const lf = await api.getLogfireConfig();
      if (lf) {
        setHasLogfireToken(!!lf.has_token);
        if (lf.mode) setLogfireMode(lf.mode);
      }
    } catch (e) {
      console.warn('Could not load Logfire settings:', e);
    }
    setIsLoading(false);
  };

  useEffect(() => {
    loadConfig();
  }, []);

  const handleSave = async () => {
    setIsSaving(true);
    setSaveSuccess(null);
    setSaveError(null);

    try {
      const payload: any = {
        provider,
        model: model.trim(),
        escalation_webhook_url: webhookUrl.trim(),
      };
      if (provider === 'openai' || provider === 'gemini' || provider === 'groq') {
        if (apiKey.trim()) {
          payload.api_key = apiKey.trim();
        }
      } else if (provider === 'ollama') {
        payload.ollama_base_url = ollamaBaseUrl.trim();
      }

      const res = await api.updateAdminSettings(payload);
      setSaveSuccess(`Successfully switched to ${provider.toUpperCase()} with model "${res.model}". Changes are active immediately!`);
      if (res.has_api_key) setHasExistingKey(true);
      setApiKey(''); // Clear raw key from memory after save
    } catch (err: any) {
      setSaveError(err.message || 'Failed to update settings. Please check your inputs.');
    } finally {
      setIsSaving(false);
    }
  };


  const handleTestLatency = async () => {
    setTestingModel(true);
    setTestResult(null);
    const start = performance.now();
    try {
      const res = await api.sendMessage(
        'Hello Emma, this is a speed test. Reply in one sentence.',
        undefined,
        'ADMIN-TEST',
        'admin@techashu.tech',
        true
      );
      const elapsed = Math.round(performance.now() - start);
      setTestResult({
        latencyMs: elapsed,
        preview: res.reply.substring(0, 120) + (res.reply.length > 120 ? '...' : '')
      });
    } catch (err: any) {
      setSaveError('Test failed: ' + (err.message || 'Unknown error'));
    } finally {
      setTestingModel(false);
    }
  };

  const handleSaveLangsmith = async () => {
    setIsSavingLangsmith(true);
    setLangsmithSuccess(null);
    try {
      const payload: any = {
        enabled: langsmithEnabled,
        project: langsmithProject.trim() || 'OpenAI-Support-Hub',
      };
      if (langsmithApiKey.trim()) {
        payload.api_key = langsmithApiKey.trim();
      }
      const res = await api.updateLangSmithConfig(payload);
      setLangsmithSuccess('LangSmith settings applied successfully! Distributed tracing is active.');
      if (res.has_api_key) setHasLangsmithKey(true);
      if (res.dashboard_url) setLangsmithDashboardUrl(res.dashboard_url);
      setLangsmithApiKey('');
    } catch (err: any) {
      alert('Error updating LangSmith: ' + (err.message || 'Unknown error'));
    } finally {
      setIsSavingLangsmith(false);
    }
  };

  const handleSaveLogfire = async () => {
    setIsSavingLogfire(true);
    setLogfireSuccess(null);
    try {
      const payload: any = {};
      if (logfireToken.trim()) {
        payload.token = logfireToken.trim();
      }
      const res = await api.updateLogfireConfig(payload);
      setLogfireSuccess('Pydantic Logfire settings saved! Observability & tracing updated.');
      if (res.has_token) {
        setHasLogfireToken(true);
        setLogfireMode('cloud');
      }
      setLogfireToken('');
    } catch (err: any) {
      alert('Error updating Logfire: ' + (err.message || 'Unknown error'));
    } finally {
      setIsSavingLogfire(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-12">
      {/* Header */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3.5">
            <div className="w-12 h-12 rounded-xl bg-gradient-to-tr from-blue-600 via-indigo-600 to-cyan-400 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <Settings className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-white tracking-tight">LLM Provider & Model Settings</h1>
              <p className="text-xs text-slate-400 mt-0.5">
                Configure the AI engine powering Emma. Switch between fast local Ollama models or enterprise OpenAI ChatGPT.
              </p>
            </div>
          </div>
          <button
            onClick={loadConfig}
            className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Reload</span>
          </button>
        </div>
      </div>

      {/* Notifications */}
      {saveSuccess && (
        <div className="p-4 rounded-xl bg-emerald-950/60 border border-emerald-500/40 text-emerald-300 text-xs flex items-center gap-2.5 animate-fadeIn">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{saveSuccess}</span>
        </div>
      )}
      {saveError && (
        <div className="p-4 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs flex items-center gap-2.5 animate-fadeIn">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{saveError}</span>
        </div>
      )}

      {/* Provider Selector Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        {/* Groq LPU */}
        <button
          type="button"
          onClick={() => {
            setProvider('groq');
            if (!model || model.startsWith('gpt-') || model.startsWith('gemini') || model.includes('qwen')) setModel('llama-3.3-70b-versatile');
          }}
          className={`p-4 rounded-2xl border text-left transition-all relative overflow-hidden ${
            provider === 'groq'
              ? 'bg-amber-950/40 border-amber-500 shadow-lg shadow-amber-500/10'
              : 'bg-slate-900 border-slate-800 hover:border-slate-700'
          }`}
        >
          {provider === 'groq' && (
            <span className="absolute top-2 right-2 flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-amber-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-amber-500"></span>
            </span>
          )}
          <div className="flex items-center gap-2.5 mb-2">
            <Zap className="w-5 h-5 text-amber-400" />
            <h3 className="text-sm font-bold text-white">Groq LPU</h3>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Ultra-fast cloud inference (1000+ tps). Near-instant token generation.
          </p>
          <span className="inline-block mt-2.5 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-950 text-amber-300 border border-amber-800/60">
            ⚡ Ultra-Fast LPU
          </span>
        </button>

        {/* OpenAI */}
        <button
          type="button"
          onClick={() => {
            setProvider('openai');
            if (!model || model.includes('qwen') || model.includes('llama') || model.startsWith('gemini')) setModel('gpt-4o-mini');
          }}
          className={`p-4 rounded-2xl border text-left transition-all relative overflow-hidden ${
            provider === 'openai'
              ? 'bg-emerald-950/40 border-emerald-500 shadow-lg shadow-emerald-500/10'
              : 'bg-slate-900 border-slate-800 hover:border-slate-700'
          }`}
        >
          {provider === 'openai' && (
            <span className="absolute top-2 right-2 flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500"></span>
            </span>
          )}
          <div className="flex items-center gap-2.5 mb-2">
            <Sparkles className="w-5 h-5 text-emerald-400" />
            <h3 className="text-sm font-bold text-white">OpenAI ChatGPT</h3>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            GPT-4o, GPT-4o-mini. Cloud inference with state-of-the-art accuracy.
          </p>
          <span className="inline-block mt-2.5 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-950 text-emerald-300 border border-emerald-800/60">
            Flagship Accuracy
          </span>
        </button>

        {/* Google Gemini */}
        <button
          type="button"
          onClick={() => {
            setProvider('gemini');
            if (!model || model.startsWith('gpt-') || model.includes('qwen') || model.includes('llama')) setModel('gemini-1.5-flash');
          }}
          className={`p-4 rounded-2xl border text-left transition-all relative overflow-hidden ${
            provider === 'gemini'
              ? 'bg-purple-950/40 border-purple-500 shadow-lg shadow-purple-500/10'
              : 'bg-slate-900 border-slate-800 hover:border-slate-700'
          }`}
        >
          {provider === 'gemini' && (
            <span className="absolute top-2 right-2 flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-purple-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-purple-500"></span>
            </span>
          )}
          <div className="flex items-center gap-2.5 mb-2">
            <Globe className="w-5 h-5 text-purple-400" />
            <h3 className="text-sm font-bold text-white">Google Gemini</h3>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Gemini 1.5 Flash / Pro. Fast cloud responses with massive context.
          </p>
          <span className="inline-block mt-2.5 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-purple-950 text-purple-300 border border-purple-800/60">
            High Speed Cloud
          </span>
        </button>

        {/* Ollama */}
        <button
          type="button"
          onClick={() => {
            setProvider('ollama');
            if (!model || model.startsWith('gpt-') || model.startsWith('gemini') || model.includes('llama')) setModel('qwen2.5:1.5b');
            api.getOllamaModels(ollamaBaseUrl).then(setInstalledOllamaModels).catch(() => {});
          }}
          className={`p-4 rounded-2xl border text-left transition-all relative overflow-hidden ${
            provider === 'ollama'
              ? 'bg-blue-950/40 border-blue-500 shadow-lg shadow-blue-500/10'
              : 'bg-slate-900 border-slate-800 hover:border-slate-700'
          }`}
        >
          {provider === 'ollama' && (
            <span className="absolute top-2 right-2 flex h-2 w-2">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500"></span>
            </span>
          )}
          <div className="flex items-center gap-2.5 mb-2">
            <Cpu className="w-5 h-5 text-blue-400" />
            <h3 className="text-sm font-bold text-white">Local Ollama</h3>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Free, offline, privacy-first. Runs directly on your GPU/CPU.
          </p>
          <span className="inline-block mt-2.5 text-[10px] font-semibold px-2 py-0.5 rounded-full bg-blue-950 text-blue-300 border border-blue-800/60">
            Zero API Cost
          </span>
        </button>
      </div>

      {/* Configuration Form */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-6 shadow-xl">
        {/* Model Selection */}
        <div className="space-y-3">
          <label className="block text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center justify-between">
            <span className="flex items-center gap-2">
              <Bot className="w-4 h-4 text-blue-400" />
              Active Model Name
            </span>
            <span className="text-[11px] text-slate-500 font-normal lowercase">Type or select a preset below</span>
          </label>
          <input
            type="text"
            value={model}
            onChange={(e) => setModel(e.target.value)}
            placeholder={
              provider === 'groq'
                ? 'e.g. llama-3.3-70b-versatile'
                : provider === 'openai'
                ? 'e.g. gpt-4o-mini'
                : provider === 'gemini'
                ? 'e.g. gemini-1.5-flash'
                : 'e.g. qwen2.5:1.5b'
            }
            className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white font-mono focus:outline-none focus:border-blue-500 transition-colors"
          />

          {/* Model Presets */}
          <div className="pt-2">
            <p className="text-[11px] text-slate-400 font-medium mb-2">Recommended Models for {provider.toUpperCase()}:</p>
            <div className="flex flex-wrap gap-2">
              {provider === 'groq' && (
                <>
                  <button
                    type="button"
                    onClick={() => setModel('llama-3.3-70b-versatile')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all flex items-center gap-1.5 ${
                      model === 'llama-3.3-70b-versatile'
                        ? 'bg-amber-600 text-white border-amber-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <Zap className="w-3.5 h-3.5 text-amber-300" />
                    <span className="font-semibold">llama-3.3-70b-versatile</span>
                    <span className="text-[10px] opacity-75">(Smart & Fast)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setModel('llama-3.1-8b-instant')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'llama-3.1-8b-instant'
                        ? 'bg-amber-600 text-white border-amber-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>llama-3.1-8b-instant</span>
                    <span className="text-[10px] opacity-60 ml-1">(~0.2s latency)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setModel('mixtral-8x7b-32768')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'mixtral-8x7b-32768'
                        ? 'bg-amber-600 text-white border-amber-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>mixtral-8x7b-32768</span>
                  </button>
                </>
              )}

              {provider === 'ollama' && (
                <>
                  <button
                    type="button"
                    onClick={() => setModel('qwen2.5:1.5b')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all flex items-center gap-1.5 ${
                      model === 'qwen2.5:1.5b'
                        ? 'bg-blue-600 text-white border-blue-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <Zap className="w-3.5 h-3.5 text-amber-400" />
                    <span className="font-semibold">qwen2.5:1.5b</span>
                    <span className="text-[10px] opacity-75">(Fastest ~1s)</span>
                  </button>

                  <button
                    type="button"
                    onClick={() => setModel('qwen2.5-coder:7b')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'qwen2.5-coder:7b'
                        ? 'bg-blue-600 text-white border-blue-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>qwen2.5-coder:7b</span>
                    <span className="text-[10px] opacity-60 ml-1">(4.7 GB)</span>
                  </button>

                  {installedOllamaModels
                    .filter(m => m.name !== 'qwen2.5:1.5b' && m.name !== 'qwen2.5-coder:7b')
                    .map((m) => (
                      <button
                        key={m.name}
                        type="button"
                        onClick={() => setModel(m.name)}
                        className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                          model === m.name
                            ? 'bg-blue-600 text-white border-blue-500 shadow-sm'
                            : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                        }`}
                      >
                        <span>{m.name}</span>
                        <span className="text-[10px] opacity-60 ml-1">({m.size})</span>
                      </button>
                    ))}
                </>
              )}

              {provider === 'openai' && (
                <>
                  <button
                    type="button"
                    onClick={() => setModel('gpt-4o-mini')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all flex items-center gap-1.5 ${
                      model === 'gpt-4o-mini'
                        ? 'bg-emerald-600 text-white border-emerald-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <Zap className="w-3.5 h-3.5 text-amber-400" />
                    <span className="font-semibold">gpt-4o-mini</span>
                    <span className="text-[10px] opacity-75">(Fast & Cost-Effective)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setModel('gpt-4o')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'gpt-4o'
                        ? 'bg-emerald-600 text-white border-emerald-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>gpt-4o</span>
                    <span className="text-[10px] opacity-60 ml-1">(Flagship)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setModel('o3-mini')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'o3-mini'
                        ? 'bg-emerald-600 text-white border-emerald-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>o3-mini</span>
                    <span className="text-[10px] opacity-60 ml-1">(Reasoning)</span>
                  </button>
                </>
              )}

              {provider === 'gemini' && (
                <>
                  <button
                    type="button"
                    onClick={() => setModel('gemini-1.5-flash')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all flex items-center gap-1.5 ${
                      model === 'gemini-1.5-flash'
                        ? 'bg-purple-600 text-white border-purple-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <Zap className="w-3.5 h-3.5 text-amber-400" />
                    <span className="font-semibold">gemini-1.5-flash</span>
                    <span className="text-[10px] opacity-75">(Fast)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setModel('gemini-2.0-flash')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'gemini-2.0-flash'
                        ? 'bg-purple-600 text-white border-purple-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>gemini-2.0-flash</span>
                    <span className="text-[10px] opacity-60 ml-1">(Next-Gen Fast)</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setModel('gemini-1.5-pro')}
                    className={`text-xs px-3 py-1.5 rounded-xl border transition-all ${
                      model === 'gemini-1.5-pro'
                        ? 'bg-purple-600 text-white border-purple-500 shadow-sm'
                        : 'bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700'
                    }`}
                  >
                    <span>gemini-1.5-pro</span>
                    <span className="text-[10px] opacity-60 ml-1">(Deep Reasoning)</span>
                  </button>
                </>
              )}
            </div>
          </div>
        </div>

        {/* API Key Input (Groq / OpenAI / Gemini) */}
        {(provider === 'groq' || provider === 'openai' || provider === 'gemini') && (
          <div className="space-y-2 pt-2 border-t border-slate-800">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-2">
                <Key className="w-4 h-4 text-amber-400" />
                {provider === 'groq'
                  ? 'Groq API Key (gsk_...)'
                  : provider === 'openai'
                  ? 'OpenAI Secret API Key (sk-...)'
                  : 'Google Gemini API Key (AIza...)'}
              </label>
              {hasExistingKey && (
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800/60 font-medium">
                  ✓ Existing Key Configured
                </span>
              )}
            </div>
            <div className="relative">
              <input
                type={showApiKey ? 'text' : 'password'}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder={
                  hasExistingKey
                    ? 'Leave blank to keep current key, or paste new key...'
                    : provider === 'groq'
                    ? 'Paste your Groq API key (gsk_...)'
                    : provider === 'openai'
                    ? 'Paste your OpenAI API key (sk-...)'
                    : 'Paste your Gemini API key (AIza...)'
                }
                className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 pr-10 text-sm text-white font-mono focus:outline-none focus:border-blue-500 transition-colors"
              />
              <button
                type="button"
                onClick={() => setShowApiKey(!showApiKey)}
                className="absolute right-3 top-3.5 text-slate-400 hover:text-white transition-colors"
              >
                {showApiKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
            <p className="text-[11px] text-slate-500 flex items-center gap-1.5">
              <Shield className="w-3.5 h-3.5 text-slate-400" />
              API keys are stored securely in backend process memory and never displayed in browser logs.
            </p>
          </div>
        )}

        {/* Ollama Base URL (Ollama only) */}
        {provider === 'ollama' && (
          <div className="space-y-2 pt-2 border-t border-slate-800">
            <label className="block text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-2">
              <Server className="w-4 h-4 text-blue-400" />
              Ollama Host & Port URL
            </label>
            <input
              type="text"
              value={ollamaBaseUrl}
              onChange={(e) => setOllamaBaseUrl(e.target.value)}
              placeholder="http://127.0.0.1:11434"
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white font-mono focus:outline-none focus:border-blue-500 transition-colors"
            />
          </div>
        )}

        {/* Escalation Webhook URL */}
        <div className="space-y-2 pt-2 border-t border-slate-800">
          <label className="block text-xs font-semibold text-slate-200 uppercase tracking-wider flex items-center gap-2">
            <Globe className="w-4 h-4 text-rose-400" />
            Escalation Webhook URL
          </label>
          <input
            type="url"
            value={webhookUrl}
            onChange={(e) => setWebhookUrl(e.target.value)}
            placeholder="https://your-service.example.com/webhook"
            className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-3 text-sm text-white font-mono focus:outline-none focus:border-blue-500 transition-colors"
          />
          <p className="text-[11px] text-slate-500 flex items-center gap-1.5">
            <Shield className="w-3.5 h-3.5 text-slate-400" />
            When set, a POST request will be sent here on every human handoff with case_id, status, and resolver.
          </p>
        </div>

        {/* Action Buttons */}
        <div className="flex items-center justify-between pt-4 border-t border-slate-800">
          <button
            type="button"
            onClick={handleTestLatency}
            disabled={testingModel || isSaving}
            className="flex items-center gap-2 text-xs px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 font-medium border border-slate-700 transition-colors disabled:opacity-50"
          >
            <Zap className={`w-4 h-4 ${testingModel ? 'animate-spin text-amber-400' : 'text-amber-400'}`} />
            <span>{testingModel ? 'Testing Latency...' : 'Run Speed Test'}</span>
          </button>

          <button
            type="button"
            onClick={handleSave}
            disabled={isSaving}
            className="flex items-center gap-2 text-xs px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold shadow-lg shadow-blue-600/30 transition-all disabled:opacity-50"
          >
            {isSaving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
            <span>{isSaving ? 'Applying Changes...' : 'Save & Apply Configuration'}</span>
          </button>
        </div>

        {/* Speed Test Result */}
        {testResult && (
          <div className="mt-4 p-4 rounded-xl bg-slate-950 border border-slate-800 space-y-1.5 animate-fadeIn">
            <div className="flex items-center justify-between text-xs">
              <span className="font-semibold text-slate-300">Live Response Latency:</span>
              <span className={`font-mono font-bold px-2 py-0.5 rounded ${
                testResult.latencyMs < 2000
                  ? 'bg-emerald-950 text-emerald-400'
                  : testResult.latencyMs < 6000
                  ? 'bg-amber-950 text-amber-400'
                  : 'bg-rose-950 text-rose-400'
              }`}>
                ⚡ {testResult.latencyMs} ms
              </span>
            </div>
            <p className="text-[11px] text-slate-400 italic">
              "{testResult.preview}"
            </p>
          </div>
        )}
      </div>

      {/* LangSmith Observability & Distributed Tracing Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-6">
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-orange-500 to-amber-500 flex items-center justify-center shadow-lg shadow-orange-500/20">
              <Activity className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-base font-bold text-white">LangSmith Observability & Tracing</h3>
                <span className={`text-[10px] font-semibold px-2.5 py-0.5 rounded-full border ${
                  hasLangsmithKey && langsmithEnabled
                    ? 'bg-emerald-950 text-emerald-400 border-emerald-800/60'
                    : 'bg-amber-950 text-amber-400 border-amber-800/60'
                }`}>
                  {hasLangsmithKey && langsmithEnabled ? '● Tracing Active' : '○ API Key Required'}
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Real-time telemetry, tool invocation tracing, LLM token usage, and latency tracking.
              </p>
            </div>
          </div>

          <a
            href={langsmithDashboardUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 text-xs px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-orange-400 hover:text-orange-300 font-medium border border-slate-700 transition-colors"
          >
            <span>LangSmith Dashboard</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>

        {langsmithSuccess && (
          <div className="p-3 rounded-xl bg-emerald-950/60 border border-emerald-800/80 text-emerald-300 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{langsmithSuccess}</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Project Name */}
          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
              LangSmith Project Name
            </label>
            <input
              type="text"
              value={langsmithProject}
              onChange={(e) => setLangsmithProject(e.target.value)}
              placeholder="OpenAI-Support-Hub"
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-white font-mono focus:outline-none focus:border-orange-500 transition-colors"
            />
            <p className="text-[11px] text-slate-500">
              Traces will be tagged under this project in your LangSmith console.
            </p>
          </div>

          {/* Tracing Enabled Toggle */}
          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Tracing State
            </label>
            <div className="flex items-center gap-3 pt-1">
              <button
                type="button"
                onClick={() => setLangsmithEnabled(!langsmithEnabled)}
                className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold border transition-all ${
                  langsmithEnabled
                    ? 'bg-emerald-950/60 border-emerald-600/50 text-emerald-300'
                    : 'bg-slate-800 border-slate-700 text-slate-400'
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${langsmithEnabled ? 'bg-emerald-400' : 'bg-slate-500'}`} />
                {langsmithEnabled ? 'Tracing Enabled' : 'Tracing Paused'}
              </button>
            </div>
          </div>
        </div>

        {/* API Key */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Key className="w-3.5 h-3.5 text-orange-400" />
              LangSmith API Key
            </label>
            {hasLangsmithKey && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800/60 font-medium">
                ✓ Key Configured in Environment
              </span>
            )}
          </div>
          <div className="relative">
            <input
              type={showLangsmithKey ? 'text' : 'password'}
              value={langsmithApiKey}
              onChange={(e) => setLangsmithApiKey(e.target.value)}
              placeholder={hasLangsmithKey ? 'Leave blank to keep current key, or paste new lsv2_pt_...' : 'Paste your LangSmith API key (lsv2_pt_...)'}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 pr-10 text-sm text-white font-mono focus:outline-none focus:border-orange-500 transition-colors"
            />
            <button
              type="button"
              onClick={() => setShowLangsmithKey(!showLangsmithKey)}
              className="absolute right-3 top-3 text-slate-400 hover:text-white transition-colors"
            >
              {showLangsmithKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
          <p className="text-[11px] text-slate-500">
            Get a free API key at <a href="https://smith.langchain.com" target="_blank" rel="noopener noreferrer" className="text-orange-400 hover:underline">smith.langchain.com</a> (Settings ➔ API Keys).
          </p>
        </div>

        {/* Save LangSmith Button */}
        <div className="flex justify-end pt-2 border-t border-slate-800">
          <button
            type="button"
            onClick={handleSaveLangsmith}
            disabled={isSavingLangsmith}
            className="flex items-center gap-2 text-xs px-5 py-2.5 rounded-xl bg-orange-600 hover:bg-orange-500 text-white font-semibold shadow-lg shadow-orange-600/30 transition-all disabled:opacity-50"
          >
            {isSavingLangsmith ? <RefreshCw className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
            <span>{isSavingLangsmith ? 'Saving...' : 'Save LangSmith Settings'}</span>
          </button>
        </div>
      </div>

      {/* Pydantic Logfire Observability Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-amber-600 to-rose-600 flex items-center justify-center shadow-lg shadow-amber-500/20">
              <Flame className="w-5 h-5 text-white" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-bold text-white tracking-tight">Pydantic Logfire Observability</h2>
                <span className="text-[10px] uppercase font-bold px-2 py-0.5 rounded-full bg-amber-950 text-amber-400 border border-amber-800/60">
                  OpenTelemetry
                </span>
              </div>
              <p className="text-xs text-slate-400 mt-0.5">
                Full-stack APM, SQL query profiling & LLM token tracking across FastAPI and Neon PostgreSQL
              </p>
            </div>
          </div>
          <a
            href="https://logfire.pydantic.dev"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 text-xs text-amber-400 hover:text-amber-300 font-medium transition-colors"
          >
            <span>Open Dashboard</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        </div>

        {/* Success Banner */}
        {logfireSuccess && (
          <div className="p-3 rounded-xl bg-emerald-950/60 border border-emerald-800/80 text-emerald-300 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{logfireSuccess}</span>
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Service Name */}
          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Service Name
            </label>
            <input
              type="text"
              value="openai-support-hub"
              disabled
              className="w-full bg-slate-950/60 border border-slate-800 rounded-xl px-4 py-2.5 text-sm text-slate-400 font-mono cursor-not-allowed"
            />
            <p className="text-[11px] text-slate-500">
              Traces are tagged under this service name in Logfire.
            </p>
          </div>

          {/* Tracing Mode */}
          <div className="space-y-1.5">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider">
              Active Tracing Mode
            </label>
            <div className="flex items-center gap-3 pt-1">
              <div
                className={`flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold border ${
                  hasLogfireToken
                    ? 'bg-emerald-950/60 border-emerald-600/50 text-emerald-300'
                    : 'bg-amber-950/40 border-amber-700/50 text-amber-300'
                }`}
              >
                <span className={`w-2 h-2 rounded-full ${hasLogfireToken ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
                {hasLogfireToken ? 'Cloud Tracing Active' : 'Local Console Tracing (Safe Fallback)'}
              </div>
            </div>
            <p className="text-[11px] text-slate-500">
              {hasLogfireToken ? 'Spans are actively streaming to your Logfire web console.' : 'Zero-cost local console spans active until a token is entered.'}
            </p>
          </div>
        </div>

        {/* Write Token */}
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label className="block text-xs font-semibold text-slate-300 uppercase tracking-wider flex items-center gap-2">
              <Key className="w-3.5 h-3.5 text-amber-400" />
              Logfire Write Token
            </label>
            {hasLogfireToken && (
              <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-950 text-emerald-400 border border-emerald-800/60 font-medium">
                ✓ Token Configured
              </span>
            )}
          </div>
          <div className="relative">
            <input
              type={showLogfireToken ? 'text' : 'password'}
              value={logfireToken}
              onChange={(e) => setLogfireToken(e.target.value)}
              placeholder={hasLogfireToken ? 'Leave blank to keep current token, or paste new token' : 'Paste your Logfire Write Token'}
              className="w-full bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 pr-10 text-sm text-white font-mono focus:outline-none focus:border-amber-500 transition-colors"
            />
            <button
              type="button"
              onClick={() => setShowLogfireToken(!showLogfireToken)}
              className="absolute right-3 top-3 text-slate-400 hover:text-white transition-colors"
            >
              {showLogfireToken ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>
          <p className="text-[11px] text-slate-500">
            Get your token at <a href="https://logfire.pydantic.dev" target="_blank" rel="noopener noreferrer" className="text-amber-400 hover:underline">logfire.pydantic.dev</a> (Project ➔ Settings ➔ Write Tokens).
          </p>
        </div>

        {/* Save Logfire Button */}
        <div className="flex justify-end pt-2 border-t border-slate-800">
          <button
            type="button"
            onClick={handleSaveLogfire}
            disabled={isSavingLogfire}
            className="flex items-center gap-2 text-xs px-5 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-500 text-white font-semibold shadow-lg shadow-amber-600/30 transition-all disabled:opacity-50"
          >
            {isSavingLogfire ? <RefreshCw className="w-4 h-4 animate-spin" /> : <CheckCircle2 className="w-4 h-4" />}
            <span>{isSavingLogfire ? 'Saving...' : 'Save Logfire Settings'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};
