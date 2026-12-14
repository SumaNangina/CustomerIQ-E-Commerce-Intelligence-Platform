import React from 'react';
import { AlertTriangle, CheckCircle2, Database } from 'lucide-react';
import type { DatasetMetadata } from '../../types/analytics';

interface DataBannerProps {
  metadata: DatasetMetadata | null;
  onNavigateData: () => void;
}

export const DataBanner: React.FC<DataBannerProps> = ({ metadata, onNavigateData }) => {
  if (!metadata) return null;

  if (metadata.is_demo) {
    return (
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/25 bg-amber-500/[0.06] px-4 py-2.5 text-xs text-amber-200">
        <div className="flex items-center gap-2.5">
          <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
          <span>
            <strong className="font-semibold text-amber-300">Demo Dataset Active:</strong> Displaying synthetic UCI-schema
            transactions ({metadata.cleaned_rows.toLocaleString()} cleaned rows). All metrics are genuinely computed from this
            dataset. Upload the real UCI Online Retail file to analyze live store records.
          </span>
        </div>
        <button
          onClick={onNavigateData}
          className="rounded-lg border border-amber-400/30 bg-amber-500/15 px-3 py-1 font-medium text-amber-200 transition hover:bg-amber-500/25"
        >
          Upload Real Dataset
        </button>
      </div>
    );
  }

  return (
    <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-500/20 bg-emerald-500/[0.05] px-4 py-2 text-xs text-emerald-200">
      <div className="flex items-center gap-2.5">
        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-400" />
        <span>
          <strong className="font-semibold text-emerald-300">Active Dataset:</strong> {metadata.name} —{' '}
          {metadata.cleaned_rows.toLocaleString()} validated transactions across{' '}
          {metadata.cleaning_summary?.unique_customers?.toLocaleString() ?? '—'} customers.
        </span>
      </div>
      <button
        onClick={onNavigateData}
        className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-700 bg-zinc-800/70 px-2.5 py-1 text-zinc-200 transition hover:bg-zinc-700"
      >
        <Database className="h-3.5 w-3.5" />
        Manage Data
      </button>
    </div>
  );
};
