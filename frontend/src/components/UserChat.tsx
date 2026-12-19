import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  Send, Bot, User, UserCheck, Plus, ThumbsUp, ThumbsDown,
  CheckCircle, Phone, ArrowRight, X, Clipboard, ClipboardCheck,
  ExternalLink, AlertCircle, Info, Lightbulb, AlertTriangle, ChevronRight,
  Sparkles
} from 'lucide-react';
import { api } from '../services/api';

// ─── Rich Markdown Renderer ─────────────────────────────────────────────────────

/** Detect GitHub-style callout blockquotes: > [!NOTE], > [!IMPORTANT], etc. */
function parseCallout(text: string): { type: string; content: string } | null {
  const m = text.match(/^\[!(NOTE|IMPORTANT|TIP|WARNING|CAUTION)\]\n?([\s\S]*)$/i);
  if (!m) return null;
  return { type: m[1].toUpperCase(), content: m[2].trim() };
}

const CALLOUT_STYLES: Record<string, { border: string; bg: string; title: string; icon: React.ReactNode }> = {
  NOTE:      { border: 'border-blue-500/60',    bg: 'bg-blue-950/40',   title: 'text-blue-300',   icon: <Info className="w-3.5 h-3.5" /> },
  IMPORTANT: { border: 'border-purple-500/60',  bg: 'bg-purple-950/40', title: 'text-purple-300', icon: <AlertCircle className="w-3.5 h-3.5" /> },
  TIP:       { border: 'border-emerald-500/60', bg: 'bg-emerald-950/40',title: 'text-emerald-300',icon: <Lightbulb className="w-3.5 h-3.5" /> },
  WARNING:   { border: 'border-amber-500/60',   bg: 'bg-amber-950/40',  title: 'text-amber-300',  icon: <AlertTriangle className="w-3.5 h-3.5" /> },
  CAUTION:   { border: 'border-rose-500/60',    bg: 'bg-rose-950/40',   title: 'text-rose-300',   icon: <AlertTriangle className="w-3.5 h-3.5" /> },
};

const InPreContext = React.createContext(false);

function extractNodeText(node: React.ReactNode): string {
  if (typeof node === 'string' || typeof node === 'number') return String(node);
  if (Array.isArray(node)) return node.map(extractNodeText).join('');
  if (React.isValidElement<{ children?: React.ReactNode }>(node)) {
    return extractNodeText(node.props.children);
  }
  return '';
}

const PreBlock: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  const [codeCopied, setCodeCopied] = useState(false);
  const codeText = extractNodeText(children).replace(/\n$/, '');

  return (
    <InPreContext.Provider value={true}>
      <div className="relative group my-3 rounded-xl overflow-hidden border border-slate-800 bg-[#070d18] shadow-lg shadow-black/40">
        <div className="flex items-center justify-between px-3.5 py-1.5 bg-slate-900/90 border-b border-slate-800/80 text-[11px] text-slate-400">
          <div className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-full bg-rose-500/70 inline-block" />
            <span className="w-2.5 h-2.5 rounded-full bg-amber-500/70 inline-block" />
            <span className="w-2.5 h-2.5 rounded-full bg-emerald-500/70 inline-block" />
            <span className="ml-1 text-[10px] font-mono text-slate-500 uppercase tracking-wider">Terminal / Script</span>
          </div>
          <button
            type="button"
            onClick={() => {
              navigator.clipboard.writeText(codeText);
              setCodeCopied(true);
              setTimeout(() => setCodeCopied(false), 2000);
            }}
            className="flex items-center gap-1 px-2 py-0.5 rounded-md hover:bg-slate-800 text-slate-400 hover:text-slate-200 transition-colors text-[10px]"
          >
            {codeCopied ? (
              <>
                <ClipboardCheck className="w-3 h-3 text-emerald-400" />
                <span className="text-emerald-400 font-semibold">Copied!</span>
              </>
            ) : (
              <>
                <Clipboard className="w-3 h-3" />
                <span>Copy</span>
              </>
            )}
          </button>
        </div>
        <pre className="p-3.5 text-xs text-emerald-300 font-mono overflow-x-auto leading-relaxed scrollbar-thin">
          {children}
        </pre>
      </div>
    </InPreContext.Provider>
  );
};

const InlineOrBlockCode: React.FC<{ className?: string; children?: React.ReactNode }> = ({ className, children }) => {
  const isInPre = React.useContext(InPreContext);
  if (isInPre) {
    return <code className={className}>{children}</code>;
  }
  return (
    <code className="bg-slate-800/80 text-cyan-300 text-[11px] font-mono px-1.5 py-0.5 rounded-md border border-cyan-500/20">
      {children}
    </code>
  );
};

const EmmaMarkdown: React.FC<{ text: string }> = ({ text }) => (
  <ReactMarkdown
    remarkPlugins={[remarkGfm]}
    components={{
      // ── Headings ─────────────────────────────────────────────────────────
      h1: ({ children }) => (
        <h1 className="text-base font-bold text-white mt-3 mb-1.5 flex items-center gap-1.5">
          {children}
        </h1>
      ),
      h2: ({ children }) => (
        <h2 className="text-sm font-bold text-slate-100 mt-3 mb-1 border-b border-slate-700/60 pb-1">
          {children}
        </h2>
      ),
      h3: ({ children }) => (
        <h3 className="text-xs font-semibold text-blue-300 uppercase tracking-wide mt-2.5 mb-1 flex items-center gap-1">
          <ChevronRight className="w-3 h-3 shrink-0" />
          {children}
        </h3>
      ),
      h4: ({ children }) => (
        <h4 className="text-xs font-semibold text-slate-200 mt-2.5 mb-1.5 flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-blue-400 shrink-0" />
          {children}
        </h4>
      ),

      // ── Blockquote → GitHub-style callout ────────────────────────────────
      blockquote: ({ children }) => {
        // Collect raw text from children to detect [!NOTE] etc.
        const raw = React.Children.toArray(children)
          .map((c: any) => {
            if (typeof c === 'string') return c;
            if (c?.props?.children) {
              const inner = React.Children.toArray(c.props.children);
              return inner.map((x: any) => (typeof x === 'string' ? x : x?.props?.children ?? '')).join('');
            }
            return '';
          })
          .join('\n')
          .trim();

        const callout = parseCallout(raw);
        if (callout) {
          const style = CALLOUT_STYLES[callout.type] ?? CALLOUT_STYLES.NOTE;
          return (
            <div className={`flex gap-2.5 rounded-lg border ${style.border} ${style.bg} px-3 py-2.5 my-2`}>
              <span className={`${style.title} shrink-0 mt-0.5`}>{style.icon}</span>
              <div className="flex-1 min-w-0">
                <span className={`text-[10px] font-bold uppercase tracking-widest ${style.title} block mb-0.5`}>
                  {callout.type}
                </span>
                <div className="text-xs text-slate-200 leading-relaxed">
                  <ReactMarkdown
                    components={{
                      p: ({ children }) => <span className="inline">{children}</span>,
                      strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
                      a: ({ href, children }) => (
                        <a href={href} target="_blank" rel="noopener noreferrer" className="text-blue-400 hover:underline">
                          {children}
                        </a>
                      )
                    }}
                  >
                    {callout.content}
                  </ReactMarkdown>
                </div>
              </div>
            </div>
          );
        }
        // Generic blockquote
        return (
          <blockquote className="border-l-2 border-slate-600 pl-3 italic text-slate-400 my-1.5 text-xs">
            {children}
          </blockquote>
        );
      },

      // ── Paragraphs ────────────────────────────────────────────────────────
      p: ({ children }) => (
        <p className="text-sm text-slate-200 leading-relaxed mb-1.5">{children}</p>
      ),

      // ── Ordered list ─────────────────────────────────────────────────────
      ol: ({ children, start = 1 }: any) => (
        <ol className="list-decimal list-outside ml-5 space-y-1 my-2 text-sm text-slate-200" start={start}>
          {children}
        </ol>
      ),

      // ── Unordered list ────────────────────────────────────────────────────
      ul: ({ children }) => (
        <ul className="list-disc list-outside ml-5 space-y-1 my-2 text-sm text-slate-200">
          {children}
        </ul>
      ),

      li: ({ children }) => (
        <li className="text-sm text-slate-200 leading-relaxed pl-0.5">
          {children}
        </li>
      ),

      // ── Links → open in new tab, styled as inline button ─────────────────
      a: ({ href, children }) => (
        <a
          href={href}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 text-blue-400 hover:text-blue-300 underline underline-offset-2 font-medium transition-colors"
        >
          {children}
          <ExternalLink className="w-2.5 h-2.5 shrink-0" />
        </a>
      ),

      // ── Code ─────────────────────────────────────────────────────────────
      pre: ({ children }) => <PreBlock>{children}</PreBlock>,
      code: ({ className, children }) => (
        <InlineOrBlockCode className={className}>{children}</InlineOrBlockCode>
      ),

      // ── Horizontal rule ───────────────────────────────────────────────────
      hr: () => <hr className="border-slate-700/60 my-2" />,

      // ── Table (for diagnostic check results) ─────────────────────────────
      table: ({ children }) => (
        <div className="overflow-x-auto my-2 rounded-lg border border-slate-700/60">
          <table className="w-full text-xs border-collapse">{children}</table>
        </div>
      ),
      thead: ({ children }) => <thead className="bg-slate-800/80">{children}</thead>,
      th: ({ children }) => <th className="text-left text-slate-300 font-semibold px-3 py-2 border-b border-slate-700/60">{children}</th>,
      td: ({ children }) => <td className="text-slate-200 px-3 py-2 border-b border-slate-700/30 last:border-b-0">{children}</td>,
      tr: ({ children }) => <tr className="hover:bg-slate-800/30 transition-colors">{children}</tr>,

      // ── Strong / bold ─────────────────────────────────────────────────────
      strong: ({ children }) => <strong className="font-semibold text-white">{children}</strong>,
      em: ({ children }) => <em className="italic text-slate-300">{children}</em>,
    }}
  >
    {text}
  </ReactMarkdown>
);

// ─── Types ─────────────────────────────────────────────────────────────────────

type FeedbackState = 'pending' | 'positive' | 'negative_prompt' | 'escalated' | 'continue';

interface Message {
  id: string;
  sender: 'user' | 'emma' | 'system';
  text: string;
  timestamp: string;
  isStreaming?: boolean;
  feedbackState?: FeedbackState;
  needsClarification?: boolean;
  clarificationChips?: string[];
}

interface UserChatProps {
  currentUser: {
    userId: string;
    name: string;
    email: string;
    role: string;
    hasChatGPTSeat: boolean;
  };
}

// ─── Static help categories ────────────────────────────────────────────────────

const HELP_CATEGORIES = [
  { icon: '☸️', label: 'Pod / K8s Issue', query: 'My Kubernetes pod is stuck in CrashLoopBackOff or OOMKilled. How do I diagnose and fix it?' },
  { icon: '🐳', label: 'Docker Problem', query: 'I am getting "permission denied" on /var/run/docker.sock. How do I fix Docker socket access?' },
  { icon: '🔐', label: 'AWS / Azure IAM', query: 'My AWS STS AssumeRole token is expired or I have an IAM cross-account policy error. How do I resolve it?' },
  { icon: '⚙️', label: 'CI/CD / GitHub Actions', query: 'My GitHub Actions self-hosted runner is offline or my CI/CD pipeline is failing. How do I troubleshoot it?' },
];

// ─── Helper: generate reference ID ─────────────────────────────────────────────

function generateReferenceId(): string {
  const chars = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
  let ref = 'REF-';
  for (let i = 0; i < 8; i++) {
    ref += chars[Math.floor(Math.random() * chars.length)];
  }
  return ref;
}

const CHAT_SESSION_KEY = 'emma_chat_session';

// ─── Main Component ─────────────────────────────────────────────────────────────

export const UserChat: React.FC<UserChatProps> = ({ currentUser }) => {
  const [messages, setMessages] = useState<Message[]>(() => {
    try {
      const saved = sessionStorage.getItem(CHAT_SESSION_KEY);
      return saved ? JSON.parse(saved).messages || [] : [];
    } catch { return []; }
  });
  const [inputText, setInputText] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [referenceId, setReferenceId] = useState<string | null>(() => {
    try {
      const saved = sessionStorage.getItem(CHAT_SESSION_KEY);
      return saved ? JSON.parse(saved).referenceId || null : null;
    } catch { return null; }
  });
  const [activeCaseId, setActiveCaseId] = useState<string | null>(() => {
    try {
      const saved = sessionStorage.getItem(CHAT_SESSION_KEY);
      return saved ? JSON.parse(saved).activeCaseId || null : null;
    } catch { return null; }
  });
  const [isEscalated, setIsEscalated] = useState(false);
  const [isOnline] = useState(true);
  const [copiedId, setCopiedId] = useState<string | null>(null); // which msg id was just copied
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // Persist chat state to sessionStorage on every change
  useEffect(() => {
    try {
      sessionStorage.setItem(CHAT_SESSION_KEY, JSON.stringify({ messages, referenceId, activeCaseId }));
    } catch { /* quota exceeded – ignore */ }
  }, [messages, referenceId, activeCaseId]);

  // Auto-scroll to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);


  // ─── New conversation ───────────────────────────────────────────────────────

  const startNewConversation = () => {
    try {
      sessionStorage.removeItem(CHAT_SESSION_KEY);
    } catch { /* ignore */ }
    setMessages([]);
    setReferenceId(null);
    setActiveCaseId(null);
    setIsEscalated(false);
    setInputText('');
    setTimeout(() => inputRef.current?.focus(), 100);
  };

  const handleCopy = (id: string, text: string) => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  // ─── Feedback handlers ──────────────────────────────────────────────────────

  const handlePositiveFeedback = useCallback(async (msgId: string) => {
    const targetCaseId = activeCaseId || referenceId;
    if (targetCaseId) {
      try {
        await api.submitFeedback(targetCaseId, 5, true);
        setMessages(prev =>
          prev.map(m => m.id === msgId ? { ...m, feedbackState: 'positive' } : m)
        );
      } catch (e) {
        console.error('Feedback submission failed:', e);
      }
    } else {
      setMessages(prev =>
        prev.map(m => m.id === msgId ? { ...m, feedbackState: 'positive' } : m)
      );
    }
  }, [activeCaseId, referenceId]);

  const handleNegativeFeedback = useCallback((msgId: string) => {
    setMessages(prev =>
      prev.map(m => m.id === msgId ? { ...m, feedbackState: 'negative_prompt' } : m)
    );
  }, []);

  const handleEscalateToHuman = useCallback(async (msgId: string) => {
    const caseIdToHandoff = activeCaseId || referenceId || generateReferenceId();
    if (!referenceId) setReferenceId(caseIdToHandoff);

    // Update UI immediately so the user experience is smooth and never stuck
    setIsEscalated(true);
    setMessages(prev =>
      prev.map(m => m.id === msgId ? { ...m, feedbackState: 'escalated' } : m)
    );
    setMessages(prev => [...prev, {
      id: `sys-${Date.now()}`,
      sender: 'system',
      text: 'Your conversation has been transferred to a Human Support specialist. They will review the full context of this conversation and reach out to you directly. You do **not** need to explain the issue again.',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    }]);

    try {
      await api.triggerHandoff(caseIdToHandoff, 'CloudPulse SRE Engineer',
        'User indicated Emma\'s response was not helpful and requested human support.'
      );
    } catch (e) {
      console.warn('Handoff backend notice:', e);
    }
  }, [activeCaseId, referenceId]);

  const handleContinueWithAI = useCallback((msgId: string) => {
    setMessages(prev =>
      prev.map(m => m.id === msgId ? { ...m, feedbackState: 'continue' } : m)
    );
    setTimeout(() => inputRef.current?.focus(), 100);
  }, []);

  // ─── Send message ────────────────────────────────────────────────────────────

  const handleSend = useCallback(async (textToSend?: string) => {
    const text = (textToSend || inputText).trim();
    if (!text || isStreaming) return;

    const userMsg: Message = {
      id: `u-${Date.now()}`,
      sender: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    const emmaId = `emma-${Date.now()}`;
    const emmaMsg: Message = {
      id: emmaId,
      sender: 'emma',
      text: '',
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      isStreaming: true,
      feedbackState: 'pending',
    };

    setMessages(prev => [...prev, userMsg, emmaMsg]);
    setInputText('');
    setIsStreaming(true);

    let accumulated = '';

    await api.streamMessage(
      text,
      activeCaseId || undefined,
      currentUser.userId,
      currentUser.email,
      currentUser.hasChatGPTSeat,
      {
        onCaseInit: (id) => {
          setActiveCaseId(id);
          setReferenceId(id);
        },
        onToken: (token) => {
          accumulated += token;
          setMessages(prev => prev.map(m =>
            m.id === emmaId ? { ...m, text: accumulated } : m
          ));
        },
        onDone: (meta?: any) => {
          setIsStreaming(false);
          if (meta?.case_id) {
            setActiveCaseId(meta.case_id);
            setReferenceId(meta.case_id);
          }
          const finalReply = accumulated || meta?.reply || '';
          const isClarification = meta?.needs_clarification === true;
          const chips: string[] = isClarification
            ? (meta?.suggested_actions || [
                '☸️ Kubernetes / Pod issue',
                '🐳 Docker / Container issue',
                '🔐 AWS / Azure IAM / credentials',
                '⚙️ GitHub Actions / CI-CD pipeline',
                '🌐 SSL / Proxy / Network issue',
              ])
            : [];
          setMessages(prev => prev.map(m =>
            m.id === emmaId
              ? {
                  ...m,
                  text: finalReply,
                  isStreaming: false,
                  feedbackState: 'pending',
                  needsClarification: isClarification,
                  clarificationChips: chips,
                }
              : m
          ));
        },
        onError: () => {
          setIsStreaming(false);
          setMessages(prev => prev.map(m =>
            m.id === emmaId
              ? { ...m, text: accumulated || 'I\'m sorry, I ran into a connection issue. Please try again in a moment.', isStreaming: false, feedbackState: 'pending' }
              : m
          ));
        },
      }
    );
  }, [inputText, isStreaming, activeCaseId, currentUser]);

  // ─── Key handler ────────────────────────────────────────────────────────────

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // ─── Render ──────────────────────────────────────────────────────────────────

  return (
    <div className="flex flex-col h-full bg-[#030712] text-slate-100 relative overflow-hidden">
      {/* Background ambient lighting */}
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[700px] h-[350px] bg-gradient-to-b from-blue-600/10 via-cyan-500/5 to-transparent blur-3xl pointer-events-none" />

      {/* ── HEADER ─────────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between px-6 py-3.5 bg-slate-950/70 backdrop-blur-xl border-b border-white/[0.08] shrink-0 z-10">
        <div className="flex items-center gap-3">
          {/* Avatar */}
          <div className="relative">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-blue-600 via-indigo-600 to-cyan-400 flex items-center justify-center shadow-lg shadow-blue-500/20 ring-1 ring-cyan-400/30">
              <Bot className="w-5 h-5 text-white" />
            </div>
            {/* Online indicator */}
            <span className={`absolute -bottom-0.5 -right-0.5 w-3 h-3 rounded-full border-2 border-slate-950 ${
              isEscalated ? 'bg-amber-400' : 'bg-emerald-400 ring-2 ring-emerald-500/20'
            }`} />
          </div>

          {/* Name + status */}
          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-bold text-white tracking-tight">Emma AI</span>
              <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${
                isEscalated
                  ? 'bg-amber-950/60 text-amber-300 border-amber-600/30'
                  : 'bg-emerald-950/60 text-emerald-400 border-emerald-500/30 shadow-xs'
              }`}>
                {isEscalated ? 'Transferred to Human' : isOnline ? '● Online SRE' : '● Away'}
              </span>
            </div>
            <p className="text-[11px] text-slate-400 mt-0.5">CloudPulse SRE Engine · Groq LPU Accelerated</p>
          </div>
        </div>

        {/* Right side: Reference ID + New */}
        <div className="flex items-center gap-3">
          {referenceId && (
            <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-xl bg-slate-900/80 border border-white/[0.08] shadow-sm" title="Database Case Identifier">
              <span className="text-[10px] text-slate-400 font-medium">Case:</span>
              <span className="text-xs text-cyan-300 font-mono font-semibold select-all">{referenceId}</span>
            </div>
          )}
          <button
            onClick={startNewConversation}
            className="flex items-center gap-1.5 text-xs font-medium px-3.5 py-1.5 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-200 border border-white/[0.08] hover:border-white/[0.18] transition-all shadow-sm active:scale-95"
          >
            <Plus className="w-3.5 h-3.5 text-cyan-400" />
            <span>New Chat</span>
          </button>
        </div>
      </div>

      {/* ── MOBILE CASE ID ─────────────────────────────────────────────────── */}
      {referenceId && (
        <div className="sm:hidden px-5 py-2 bg-slate-950/80 border-b border-white/[0.08] flex items-center justify-between">
          <span className="text-[10px] text-slate-400">Database Case ID</span>
          <span className="text-xs text-cyan-300 font-mono font-semibold select-all">{referenceId}</span>
        </div>
      )}

      {/* ── MESSAGES ───────────────────────────────────────────────────────── */}
      <div className="flex-1 overflow-y-auto z-10">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 py-6 space-y-6">

          {messages.length === 0 ? (
            /* ── WELCOME STATE ── */
            <div className="flex flex-col items-center text-center py-12 px-4">
              {/* Large Avatar */}
              <div className="relative mb-6">
                <div className="w-20 h-20 rounded-2xl bg-gradient-to-tr from-blue-600 via-indigo-600 to-cyan-400 flex items-center justify-center shadow-2xl shadow-blue-500/30 ring-1 ring-white/20">
                  <Bot className="w-10 h-10 text-white" />
                </div>
                <div className="absolute -inset-1 rounded-2xl bg-gradient-to-tr from-blue-600 to-cyan-400 opacity-20 blur-lg -z-10" />
              </div>

              <h2 className="text-2xl font-bold text-white mb-2 tracking-tight">How can I assist your engineering stack today?</h2>
              <p className="text-sm text-slate-400 max-w-md mb-8 leading-relaxed">
                I'm your autonomous CloudPulse SRE Copilot. I can troubleshoot Kubernetes workloads, debug Docker networking, resolve cloud IAM permissions, and diagnose CI/CD build failures.
              </p>

              {/* Suggested categories */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full max-w-xl text-left">
                {HELP_CATEGORIES.map((cat, i) => (
                  <button
                    key={i}
                    onClick={() => handleSend(cat.query)}
                    className="group flex items-center gap-3.5 p-4 rounded-2xl bg-slate-900/60 hover:bg-slate-800/80 border border-white/[0.06] hover:border-blue-500/40 backdrop-blur-md transition-all text-left shadow-md hover:shadow-blue-500/10 hover:-translate-y-0.5"
                  >
                    <span className="text-2xl p-2 rounded-xl bg-slate-800/80 border border-white/[0.05] shrink-0 group-hover:scale-105 transition-transform">{cat.icon}</span>
                    <div className="min-w-0">
                      <span className="text-sm font-semibold text-slate-200 group-hover:text-white transition-colors block">
                        {cat.label}
                      </span>
                      <span className="text-[11px] text-slate-400 truncate block mt-0.5">Instant automated diagnosis</span>
                    </div>
                    <ArrowRight className="w-4 h-4 text-slate-500 group-hover:text-cyan-400 opacity-0 group-hover:opacity-100 ml-auto shrink-0 transition-all group-hover:translate-x-0.5" />
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-2 text-xs text-slate-500 mt-8 px-4 py-2 rounded-full bg-slate-900/40 border border-white/[0.04]">
                <Sparkles className="w-3.5 h-3.5 text-blue-400" />
                <span>Powered by LangGraph Agentic Brain & Neon pgvector RAG</span>
              </div>
            </div>

          ) : (
            /* ── CHAT MESSAGES ── */
            <>
              {messages.map((msg) => (
                <div key={msg.id} className={`flex items-start gap-3 ${msg.sender === 'user' ? 'flex-row-reverse' : ''}`}>

                  {/* Avatar */}
                  {msg.sender !== 'user' && (
                    <div className={`w-8 h-8 rounded-xl flex items-center justify-center shrink-0 ${
                      msg.sender === 'system'
                        ? 'bg-amber-600'
                        : 'bg-gradient-to-tr from-blue-600 to-cyan-500'
                    }`}>
                      {msg.sender === 'system'
                        ? <UserCheck className="w-4 h-4 text-white" />
                        : <Bot className="w-4 h-4 text-white" />
                      }
                    </div>
                  )}

                  {msg.sender === 'user' && (
                    <div className="w-8 h-8 rounded-xl bg-blue-600 flex items-center justify-center shrink-0">
                      <User className="w-4 h-4 text-white" />
                    </div>
                  )}

                  {/* Bubble + feedback */}
                  <div className="flex flex-col gap-2 max-w-[85%]">
                    <div className={`rounded-2xl px-5 py-3.5 text-sm leading-relaxed shadow-sm transition-all ${
                      msg.sender === 'user'
                        ? 'bg-gradient-to-r from-blue-600 to-indigo-600 text-white rounded-tr-xs shadow-blue-500/10'
                        : msg.sender === 'system'
                        ? 'bg-amber-950/40 border border-amber-500/30 text-amber-200 rounded-tl-xs backdrop-blur-md'
                        : 'bg-slate-900/80 border border-white/[0.08] text-slate-100 rounded-tl-xs backdrop-blur-md shadow-md shadow-black/20'
                    }`}>
                      {msg.isStreaming && !msg.text ? (
                        /* Modern, polished AI thinking animation */
                        <div className="flex items-center gap-3 py-1.5 px-0.5">
                          <div className="relative flex items-center justify-center">
                            <span className="w-2.5 h-2.5 rounded-full bg-blue-500 animate-ping absolute opacity-75" />
                            <span className="w-2.5 h-2.5 rounded-full bg-gradient-to-r from-blue-500 to-cyan-400 relative" />
                          </div>
                          <div className="flex items-center gap-1">
                            <span className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce [animation-delay:-0.3s]" />
                            <span className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce [animation-delay:-0.15s]" />
                            <span className="w-1.5 h-1.5 rounded-full bg-slate-400 animate-bounce" />
                          </div>
                          <span className="text-xs text-slate-400 font-medium">Emma is thinking…</span>
                        </div>
                      ) : (
                        <div className="min-w-0">
                          <EmmaMarkdown text={msg.text} />
                          {msg.isStreaming && (
                            <span className="inline-block w-1.5 h-4 bg-blue-400 animate-pulse ml-1 align-middle rounded-sm shadow-sm shadow-blue-400" />
                          )}
                        </div>
                      )}
                    </div>


                    {/* Timestamp & Copy Action */}
                    <div className={`flex items-center gap-2 text-[10px] text-slate-600 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                      {msg.sender === 'emma' && <span>Emma</span>}
                      {msg.sender === 'user' && <span>You</span>}
                      {msg.sender === 'system' && <span>System</span>}
                      <span>·</span>
                      <span>{msg.timestamp}</span>

                      {/* Copy button */}
                      {msg.sender === 'emma' && !msg.isStreaming && msg.text && (
                        <>
                          <span>·</span>
                          <button
                            onClick={() => handleCopy(msg.id, msg.text)}
                            className="flex items-center gap-1 text-[10px] text-slate-500 hover:text-slate-300 transition-colors"
                            title="Copy response to clipboard"
                          >
                            {copiedId === msg.id ? (
                              <>
                                <ClipboardCheck className="w-3 h-3 text-emerald-400" />
                                <span className="text-emerald-400 font-medium">Copied!</span>
                              </>
                            ) : (
                              <>
                                <Clipboard className="w-3 h-3" />
                                <span>Copy</span>
                              </>
                            )}
                          </button>
                        </>
                      )}
                    </div>

                    {/* ── CLARIFICATION CHIPS (shown when bot needs more info) ── */}
                    {msg.sender === 'emma' && !msg.isStreaming && msg.needsClarification && msg.clarificationChips && msg.clarificationChips.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 mt-1 pl-0.5">
                        {msg.clarificationChips.map((chip, i) => (
                          <button
                            key={i}
                            onClick={() => {
                              // Collapse chips after click
                              setMessages(prev => prev.map(m =>
                                m.id === msg.id ? { ...m, needsClarification: false, clarificationChips: [] } : m
                              ));
                              handleSend(chip);
                            }}
                            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-blue-600/20 border border-slate-700 hover:border-blue-500/60 text-[11px] text-slate-300 hover:text-blue-300 font-medium transition-all duration-150"
                          >
                            <ChevronRight className="w-3 h-3 shrink-0 text-blue-400" />
                            {chip}
                          </button>
                        ))}
                      </div>
                    )}

                    {/* ── FEEDBACK ROW (Emma messages only) ── */}
                    {msg.sender === 'emma' && !msg.isStreaming && msg.text && (
                      <>
                        {/* Pending feedback */}
                        {msg.feedbackState === 'pending' && (
                          <div className="flex items-center gap-2.5 pl-1">
                            <span className="text-[11px] text-slate-500">Was this helpful?</span>
                            <button
                              onClick={() => handlePositiveFeedback(msg.id)}
                              className="flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] text-slate-400 hover:text-emerald-400 hover:bg-slate-800 border border-transparent hover:border-slate-700 transition-all"
                            >
                              <ThumbsUp className="w-3.5 h-3.5" />
                              <span>Yes</span>
                            </button>
                            <button
                              onClick={() => handleNegativeFeedback(msg.id)}
                              className="flex items-center gap-1 px-2 py-1 rounded-lg text-[11px] text-slate-400 hover:text-rose-400 hover:bg-slate-800 border border-transparent hover:border-slate-700 transition-all"
                            >
                              <ThumbsDown className="w-3.5 h-3.5" />
                              <span>No</span>
                            </button>
                          </div>
                        )}

                        {/* Positive feedback */}
                        {msg.feedbackState === 'positive' && (
                          <div className="flex items-center gap-1.5 pl-1 text-[11px] text-emerald-500">
                            <CheckCircle className="w-3.5 h-3.5" />
                            <span>Thanks for your feedback!</span>
                          </div>
                        )}

                        {/* Negative — show escalation prompt */}
                        {msg.feedbackState === 'negative_prompt' && (
                          <div className="bg-slate-900 border border-slate-700/80 rounded-xl p-3.5 space-y-2.5">
                            <p className="text-[12px] text-slate-300 leading-relaxed">
                              Sorry that didn't help. Would you like me to connect you with a Human Support specialist?
                            </p>
                            <div className="flex items-center gap-2">
                              <button
                                onClick={() => handleEscalateToHuman(msg.id)}
                                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold transition-colors"
                              >
                                <Phone className="w-3 h-3" />
                                Connect to Human Support
                              </button>
                              <button
                                onClick={() => handleContinueWithAI(msg.id)}
                                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-medium transition-colors border border-slate-700"
                              >
                                Continue with Emma
                              </button>
                            </div>
                          </div>
                        )}

                        {/* Escalated confirmation */}
                        {msg.feedbackState === 'escalated' && (
                          <div className="flex items-center gap-1.5 pl-1 text-[11px] text-amber-400">
                            <UserCheck className="w-3.5 h-3.5" />
                            <span>Connecting you to Human Support…</span>
                          </div>
                        )}

                        {/* Continue confirmation */}
                        {msg.feedbackState === 'continue' && (
                          <div className="flex items-center gap-1.5 pl-1 text-[11px] text-slate-500">
                            <span>Thanks — please type your follow-up question below.</span>
                          </div>
                        )}
                      </>
                    )}
                  </div>
                </div>
              ))}

              <div ref={messagesEndRef} />
            </>
          )}
        </div>
      </div>

      {/* ── INPUT AREA ─────────────────────────────────────────────────────── */}
      {!isEscalated ? (
        <div className="shrink-0 border-t border-white/[0.08] bg-slate-950/70 backdrop-blur-xl px-4 pb-5 pt-3.5 z-10">
          <div className="max-w-3xl mx-auto">
            <div className="flex items-end gap-2.5 bg-slate-900/90 border border-white/[0.1] focus-within:border-cyan-500/50 focus-within:ring-2 focus-within:ring-cyan-500/20 rounded-2xl px-4 py-3 transition-all shadow-xl shadow-black/30">
              <textarea
                ref={inputRef}
                value={inputText}
                onChange={e => setInputText(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about Kubernetes errors, Docker issues, IAM tokens, CI/CD runners…"
                disabled={isStreaming}
                className="flex-1 bg-transparent text-sm text-white placeholder-slate-500 focus:outline-none resize-none max-h-36 py-1 leading-relaxed disabled:opacity-50 font-sans"
                rows={1}
              />
              <button
                onClick={() => handleSend()}
                disabled={!inputText.trim() || isStreaming}
                className={`p-2.5 rounded-xl transition-all shrink-0 ${
                  inputText.trim() && !isStreaming
                    ? 'bg-gradient-to-tr from-blue-600 via-indigo-600 to-cyan-500 text-white shadow-lg shadow-blue-500/25 hover:shadow-cyan-500/35 hover:scale-105 active:scale-95'
                    : 'bg-slate-800 text-slate-600 cursor-not-allowed'
                }`}
                title="Send query to Emma"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
            <div className="flex items-center justify-between text-[11px] text-slate-500 mt-2 px-1">
              <span>Emma CloudPulse Copilot v2.4</span>
              <span>Deterministic SRE Runbooks & Guardrails Enforced</span>
            </div>
          </div>
        </div>
      ) : (
        /* ── ESCALATED STATE INPUT ── */
        <div className="shrink-0 border-t border-amber-800/40 bg-amber-950/20 px-4 pb-4 pt-3">
          <div className="max-w-2xl mx-auto text-center space-y-2">
            <div className="flex items-center justify-center gap-2 text-sm font-medium text-amber-300">
              <UserCheck className="w-4 h-4" />
              <span>Transferred to Human Support</span>
            </div>
            <p className="text-[11px] text-slate-500">
              A support specialist has your full conversation context and will reach out shortly. Reference: <span className="font-mono text-blue-400">{referenceId}</span>
            </p>
            <button
              onClick={startNewConversation}
              className="text-xs text-blue-400 hover:text-blue-300 underline underline-offset-2 transition-colors"
            >
              Start a new conversation
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
