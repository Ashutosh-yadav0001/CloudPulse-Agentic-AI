import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {
  BookOpen, CheckCircle2, AlertCircle, Sparkles,
  Search, ShieldCheck, Tag, Calendar, User
} from 'lucide-react';
import { api } from '../services/api';
import { KnowledgeArticle } from '../types';

export const KnowledgeHub: React.FC = () => {
  const [articles, setArticles] = useState<KnowledgeArticle[]>([]);
  const [selectedArticle, setSelectedArticle] = useState<KnowledgeArticle | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState('All');
  const [isLoading, setIsLoading] = useState(false);

  const loadArticles = async () => {
    setIsLoading(true);
    try {
      const data = await api.getKnowledge(filterStatus);
      setArticles(data);
      if (!selectedArticle && data.length > 0) {
        setSelectedArticle(data[0]);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    loadArticles();
  }, [filterStatus]);

  const handleApprove = async (articleId: string) => {
    try {
      await api.approveKnowledge(articleId);
      await loadArticles();
      if (selectedArticle && selectedArticle.article_id === articleId) {
        setSelectedArticle({ ...selectedArticle, status: 'Approved' });
      }
    } catch (e) {
      console.error(e);
    }
  };

  const filteredArticles = articles.filter(a =>
    a.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
    a.product.toLowerCase().includes(searchQuery.toLowerCase()) ||
    a.category.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const drafts = articles.filter(a => a.status === 'Draft');

  return (
    <div className="max-w-7xl mx-auto p-4 sm:p-6">
      {/* Header */}
      <div className="bg-slate-800/80 border border-slate-700/60 rounded-xl p-5 mb-5 shadow-md flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-white flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-blue-400" />
            <span>Governed Knowledge Base & Continuous-Improvement Flywheel</span>
          </h2>
          <p className="text-xs text-slate-400 mt-1">
            Section 12 Closed Loop: Authoritative CloudPulse SRE runbooks, quality gate validations, and draft-only AI auto-synthesis.
          </p>
        </div>

        {/* Quality Gates Badge */}
        <div className="flex items-center space-x-2 bg-slate-900/80 px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-emerald-400">
          <ShieldCheck className="w-4 h-4 text-emerald-400" />
          <span>Quality Gates Enforced: Human-Signoff Required</span>
        </div>
      </div>

      {/* Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div className="flex items-center space-x-2 flex-1 max-w-md bg-slate-800 px-3 py-2 rounded-lg border border-slate-700">
          <Search className="w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search runbooks by title, product, or category..."
            className="bg-transparent text-xs text-white placeholder-slate-400 focus:outline-none w-full"
          />
        </div>

        <div className="flex items-center space-x-2 text-xs">
          <button
            onClick={() => setFilterStatus('All')}
            className={`px-3 py-1.5 rounded-lg border font-medium ${
              filterStatus === 'All' ? 'bg-blue-600 text-white border-blue-500' : 'bg-slate-800 text-slate-400 border-slate-700'
            }`}
          >
            All Articles ({articles.length})
          </button>
          <button
            onClick={() => setFilterStatus('Approved')}
            className={`px-3 py-1.5 rounded-lg border font-medium ${
              filterStatus === 'Approved' ? 'bg-blue-600 text-white border-blue-500' : 'bg-slate-800 text-slate-400 border-slate-700'
            }`}
          >
            Approved ({articles.filter(a => a.status === 'Approved').length})
          </button>
          <button
            onClick={() => setFilterStatus('Draft')}
            className={`px-3 py-1.5 rounded-lg border font-medium ${
              filterStatus === 'Draft' ? 'bg-amber-600 text-slate-900 border-amber-500 font-bold' : 'bg-slate-800 text-amber-400 border-slate-700'
            }`}
          >
            Pending Approvals ({drafts.length})
          </button>
        </div>
      </div>

      {/* Main Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        {/* Left List */}
        <div className="lg:col-span-4 bg-slate-800/80 border border-slate-700/60 rounded-xl p-3 shadow-md h-[680px] overflow-y-auto custom-scrollbar space-y-2">
          {filteredArticles.map(a => (
            <div
              key={a.article_id}
              onClick={() => setSelectedArticle(a)}
              className={`p-3 rounded-lg border cursor-pointer transition-all ${
                selectedArticle?.article_id === a.article_id
                  ? 'bg-blue-900/30 border-blue-500/60 shadow-sm'
                  : 'bg-slate-900/60 border-slate-700/60 hover:border-slate-600'
              }`}
            >
              <div className="flex items-center justify-between text-[11px] mb-1">
                <span className="font-mono text-blue-400 font-bold">{a.article_id}</span>
                <span className={`px-2 py-0.2 rounded-full text-[10px] font-semibold ${
                  a.status === 'Approved' ? 'bg-emerald-950 text-emerald-300 border border-emerald-500/30' :
                  'bg-amber-950 text-amber-300 border border-amber-500/30 font-bold'
                }`}>
                  {a.status}
                </span>
              </div>
              <div className="text-xs font-semibold text-white line-clamp-1 mb-1">{a.title}</div>
              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>{a.product}</span>
                <span className="text-[10px]">Used {a.usage_count}x</span>
              </div>
            </div>
          ))}
        </div>

        {/* Right Article View */}
        <div className="lg:col-span-8 bg-slate-800/80 border border-slate-700/60 rounded-xl p-6 shadow-md h-[680px] overflow-y-auto custom-scrollbar">
          {selectedArticle ? (
            <div>
              {/* Top Banner */}
              <div className="border-b border-slate-700/60 pb-4 mb-4 flex items-start justify-between">
                <div>
                  <div className="flex items-center space-x-2">
                    <h3 className="text-lg font-bold text-white">{selectedArticle.title}</h3>
                    <span className={`text-xs px-2.5 py-0.5 rounded-full font-semibold border ${
                      selectedArticle.status === 'Approved' ? 'bg-emerald-950 text-emerald-300 border-emerald-500/30' :
                      'bg-amber-950 text-amber-300 border-amber-500/30'
                    }`}>
                      {selectedArticle.status}
                    </span>
                  </div>
                  <div className="flex flex-wrap items-center gap-3 text-xs text-slate-400 mt-2">
                    <span className="font-mono text-blue-400 font-bold">{selectedArticle.article_id}</span>
                    <span>•</span>
                    <span>Product: <strong className="text-slate-200">{selectedArticle.product}</strong></span>
                    <span>•</span>
                    <span>Owner: <strong className="text-slate-200">{selectedArticle.owner}</strong></span>
                    <span>•</span>
                    <span>Version: <strong className="text-slate-200">{selectedArticle.version}</strong></span>
                  </div>
                </div>

                {/* Approve Button for Drafts */}
                {selectedArticle.status === 'Draft' && (
                  <button
                    onClick={() => handleApprove(selectedArticle.article_id)}
                    className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold shadow-lg shadow-emerald-600/20 transition-all flex items-center gap-1.5 flex-shrink-0"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Approve & Publish to Vector Store</span>
                  </button>
                )}
              </div>

              {/* Source & Authority Banner */}
              <div className="bg-slate-900/70 border border-slate-700/60 rounded-lg p-3 text-xs text-slate-300 mb-4 space-y-1">
                <div>📌 <strong>Source Document</strong>: {selectedArticle.source}</div>
                <div>🛡️ <strong>Security Notes</strong>: {selectedArticle.security_notes}</div>
                <div>🚨 <strong>Escalation Criteria</strong>: {selectedArticle.escalation_criteria}</div>
              </div>

              {/* Procedure Content */}
              <div>
                <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Approved Procedure / Runbook:</h4>
                <div className="bg-slate-900/90 border border-slate-700/80 rounded-xl p-5 text-xs text-slate-200 leading-relaxed prose prose-invert prose-sm max-w-none">
                  <ReactMarkdown remarkPlugins={[remarkGfm]}>
                    {selectedArticle.procedure}
                  </ReactMarkdown>
                </div>
              </div>

              {/* Tags */}
              <div className="mt-4 flex flex-wrap items-center gap-1.5">
                <Tag className="w-3.5 h-3.5 text-slate-500 mr-1" />
                {selectedArticle.tags?.map((tag, idx) => (
                  <span key={idx} className="text-[11px] px-2 py-0.5 rounded-md bg-slate-900 text-slate-400 border border-slate-700">
                    #{tag}
                  </span>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-center h-full text-slate-500 text-xs">
              Select an article to view details.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
