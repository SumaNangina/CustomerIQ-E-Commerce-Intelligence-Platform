import React from 'react';
import { Loader2, AlertCircle } from 'lucide-react';

export const LoadingState: React.FC<{ label?: string }> = ({ label = 'Computing analytics pipeline...' }) => (
  <div className="flex min-h-[280px] flex-col items-center justify-center gap-3 rounded-xl border border-[#232329] bg-[#111114] p-8 text-center">
    <Loader2 className="h-6 w-6 animate-spin text-indigo-400" />
    <p className="text-sm text-zinc-400">{label}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({ message, onRetry }) => (
  <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-rose-500/30 bg-rose-500/[0.06] p-8 text-center">
    <AlertCircle className="h-6 w-6 text-rose-400" />
    <p className="max-w-lg text-sm text-rose-200">{message}</p>
    {onRetry && (
      <button
        onClick={onRetry}
        className="rounded-lg border border-rose-500/30 bg-rose-500/15 px-3 py-1.5 text-xs font-medium text-rose-200 hover:bg-rose-500/25"
      >
        Retry
      </button>
    )}
  </div>
);
