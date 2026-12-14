import React, { useState } from 'react';
import { Search, Bell, FileDown, User, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '../../api/client';
import type { DatasetMetadata } from '../../types/analytics';
import type { NavKey } from './Sidebar';

interface TopbarProps {
  activePage: NavKey;
  metadata: DatasetMetadata | null;
  globalSearch: string;
  onSearchSubmit: (q: string) => void;
  onNavigate: (page: NavKey) => void;
}

const PAGE_TITLES: Record<NavKey, { title: string; desc: string }> = {
  overview: { title: 'Executive Overview', desc: 'Revenue performance, acquisition dynamics, and segment breakdown' },
  customers: { title: 'Customer Directory', desc: 'Unified RFM, CLV, and churn risk profiles per customer' },
  segmentation: { title: 'RFM Customer Segmentation', desc: 'K-Means clustering on standardized RFM metrics with Elbow & Silhouette validation' },
  cohorts: { title: 'Cohort & Retention Analysis', desc: 'Monthly acquisition cohorts, repeat purchase rates, and drop-off analysis' },
  clv: { title: 'Customer Lifetime Value', desc: 'Historical spend vs Empirical-Bayes 12-month predicted CLV & Pareto concentration' },
  churn: { title: 'Customer Churn Prediction', desc: 'Time-aware ML risk scoring, model comparison, and SHAP feature attributions' },
  stats: { title: 'Statistical Analysis & Hypothesis Testing', desc: 'Formal assumption checks, non-parametric tests, 95% CIs, and OLS trends' },
  ai: { title: 'AI Business Intelligence Assistant', desc: 'Grounded analytics insights derived strictly from computed pipeline metrics' },
  data: { title: 'Data Ingestion & Cleaning Pipeline', desc: 'UCI Online Retail validation, cancellation auditing, and dataset preview' },
};

export const Topbar: React.FC<TopbarProps> = ({
  activePage,
  metadata,
  globalSearch,
  onSearchSubmit,
  onNavigate,
}) => {
  const [searchInput, setSearchInput] = useState(globalSearch);
  const [showNotif, setShowNotif] = useState(false);

  const info = PAGE_TITLES[activePage];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearchSubmit(searchInput);
  };

  return (
    <header className="sticky top-0 z-20 flex h-14 shrink-0 items-center justify-between border-b border-[#232329] bg-[#09090b]/95 px-6 backdrop-blur-sm">
      <div className="min-w-0">
        <h1 className="truncate text-sm font-semibold text-zinc-100">{info.title}</h1>
        <p className="hidden truncate text-[11px] text-zinc-500 sm:block">{info.desc}</p>
      </div>

      <div className="flex items-center gap-2.5">
        <form onSubmit={handleSubmit} className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
          <input
            type="text"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search customer ID or country..."
            className="h-8 w-56 rounded-lg border border-[#232329] bg-[#111114] pl-8 pr-3 text-xs text-zinc-200 placeholder-zinc-500 outline-none transition focus:border-indigo-500/60"
          />
        </form>

        <a
          href={api.exportUrls.executivePdf()}
          target="_blank"
          rel="noreferrer"
          className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-[#2e2e36] bg-[#18181c] px-3 text-xs font-medium text-zinc-200 transition hover:border-indigo-500/40 hover:bg-indigo-500/10"
        >
          <FileDown className="h-3.5 w-3.5 text-indigo-400" />
          <span className="hidden sm:inline">Executive PDF</span>
        </a>

        <div className="relative">
          <button
            onClick={() => setShowNotif((v) => !v)}
            className="relative flex h-8 w-8 items-center justify-center rounded-lg border border-[#232329] bg-[#111114] text-zinc-400 transition hover:border-[#32323b] hover:text-zinc-200"
            title="Pipeline Notifications"
          >
            <Bell className="h-3.5 w-3.5" />
            <span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-indigo-400" />
          </button>

          {showNotif && (
            <div className="absolute right-0 mt-2 w-80 rounded-xl border border-[#2e2e36] bg-[#141418] p-3 shadow-2xl">
              <div className="mb-2 flex items-center justify-between text-xs font-semibold text-zinc-200">
                <span>System & Pipeline Status</span>
                <button onClick={() => setShowNotif(false)} className="text-[11px] text-zinc-500 hover:text-zinc-300">
                  Close
                </button>
              </div>
              <div className="space-y-2 text-xs">
                <div className="flex items-start gap-2 rounded-lg border border-[#232329] bg-[#111114] p-2.5">
                  {metadata?.is_demo ? (
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
                  ) : (
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
                  )}
                  <div>
                    <div className="font-medium text-zinc-200">
                      {metadata?.is_demo ? 'Running on Demo Dataset' : 'Real Dataset Loaded'}
                    </div>
                    <div className="mt-0.5 text-[11px] text-zinc-400">
                      {metadata?.cleaned_rows.toLocaleString() ?? 0} cleaned transactions ready across all ML engines.
                    </div>
                  </div>
                </div>
                <button
                  onClick={() => {
                    setShowNotif(false);
                    onNavigate('churn');
                  }}
                  className="w-full rounded-lg border border-[#232329] bg-[#111114] p-2.5 text-left transition hover:border-indigo-500/40"
                >
                  <div className="font-medium text-zinc-200">Inspect Elevated Churn Risk Pool</div>
                  <div className="mt-0.5 text-[11px] text-zinc-400">
                    Review SHAP drivers and time-aware model evaluation scores.
                  </div>
                </button>
              </div>
            </div>
          )}
        </div>

        <div
          className="flex h-8 items-center gap-2 rounded-lg border border-[#232329] bg-[#111114] px-2.5 text-xs text-zinc-300"
          title="Senior Data Scientist Workspace"
        >
          <User className="h-3.5 w-3.5 text-zinc-400" />
          <span className="hidden lg:inline">Lead DS</span>
        </div>
      </div>
    </header>
  );
};
