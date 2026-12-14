import React, { useEffect, useState, useRef } from 'react';
import { Upload, Database, Globe, CheckCircle2, AlertTriangle, RefreshCw } from 'lucide-react';
import { api } from '../api/client';
import type { DataStatusResponse } from '../types/analytics';
import { Card } from '../components/ui/Card';
import { Badge } from '../components/ui/Badge';
import { LoadingState } from '../components/ui/LoadingState';

interface DataPipelinePageProps {
  dataStatus: DataStatusResponse | null;
  onDatasetChanged: () => Promise<void>;
}

export const DataPipelinePage: React.FC<DataPipelinePageProps> = ({ dataStatus, onDatasetChanged }) => {
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [previewRows, setPreviewRows] = useState<Record<string, any>[]>([]);
  const [totalPreview, setTotalPreview] = useState(0);
  const [offset, setOffset] = useState(0);
  const [busy, setBusy] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<{ type: 'ok' | 'err'; text: string } | null>(null);
  const [loadingPreview, setLoadingPreview] = useState(true);

  const loadPreview = async (nextOffset = 0) => {
    setLoadingPreview(true);
    try {
      const res = await api.getDataPreview(25, nextOffset);
      setPreviewRows(res.rows);
      setTotalPreview(res.total_rows);
      setOffset(res.offset);
    } catch {
      // handled silently
    } finally {
      setLoadingPreview(false);
    }
  };

  useEffect(() => {
    loadPreview(0);
  }, [dataStatus?.metadata?.id]);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy('Uploading, validating schema, and cleaning transactions...');
    setStatusMsg(null);
    try {
      const res = await api.uploadDataset(file);
      await onDatasetChanged();
      await loadPreview(0);
      setStatusMsg({
        type: 'ok',
        text: `Loaded '${res.metadata.name}' (${res.metadata.cleaned_rows.toLocaleString()} cleaned rows).`,
      });
    } catch (err: any) {
      setStatusMsg({ type: 'err', text: err.message || 'Upload failed.' });
    } finally {
      setBusy(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleLoadDemo = async () => {
    setBusy('Generating labeled UCI-schema demo dataset...');
    setStatusMsg(null);
    try {
      await api.loadDemoDataset();
      await onDatasetChanged();
      await loadPreview(0);
      setStatusMsg({ type: 'ok', text: 'Reloaded clearly-labeled Demo Dataset.' });
    } catch (err: any) {
      setStatusMsg({ type: 'err', text: err.message || 'Failed to load demo dataset.' });
    } finally {
      setBusy(null);
    }
  };

  const handleFetchUci = async () => {
    setBusy('Fetching official UCI Online Retail (#352) dataset...');
    setStatusMsg(null);
    try {
      const res = await api.fetchUciDataset();
      await onDatasetChanged();
      await loadPreview(0);
      setStatusMsg({
        type: 'ok',
        text: `Ingested official UCI Online Retail dataset (${res.metadata.cleaned_rows.toLocaleString()} cleaned rows).`,
      });
    } catch (err: any) {
      setStatusMsg({ type: 'err', text: err.message || 'Could not fetch UCI archive directly.' });
    } finally {
      setBusy(null);
    }
  };

  const cs = dataStatus?.metadata?.cleaning_summary;

  return (
    <div className="space-y-5">
      {/* Ingestion Controls */}
      <Card
        title="Dataset Ingestion & UCI Online Retail Validation"
        subtitle="Upload CSV/XLSX files matching the UCI Online Retail schema (InvoiceNo, StockCode, Description, Quantity, InvoiceDate, UnitPrice, CustomerID, Country)"
      >
        <div className="flex flex-wrap items-center gap-3">
          <input
            ref={fileInputRef}
            type="file"
            accept=".csv,.xlsx,.xls"
            onChange={handleUpload}
            className="hidden"
          />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={!!busy}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white transition hover:bg-indigo-500 disabled:opacity-50"
          >
            <Upload className="h-3.5 w-3.5" />
            Upload CSV / XLSX
          </button>

          <button
            onClick={handleFetchUci}
            disabled={!!busy}
            className="inline-flex items-center gap-2 rounded-lg border border-[#2e2e36] bg-[#18181c] px-4 py-2 text-xs font-medium text-zinc-200 transition hover:border-indigo-500/40 hover:bg-indigo-500/10 disabled:opacity-50"
          >
            <Globe className="h-3.5 w-3.5 text-cyan-400" />
            Fetch Official UCI Dataset (#352)
          </button>

          <button
            onClick={handleLoadDemo}
            disabled={!!busy}
            className="inline-flex items-center gap-2 rounded-lg border border-[#2e2e36] bg-[#18181c] px-4 py-2 text-xs font-medium text-zinc-300 transition hover:bg-zinc-800 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5 text-amber-400" />
            Load Labeled Demo Dataset
          </button>
        </div>

        {busy && <div className="mt-3 text-xs text-indigo-300">{busy}</div>}

        {statusMsg && (
          <div
            className={`mt-3 flex items-start gap-2 rounded-lg border p-3 text-xs ${
              statusMsg.type === 'ok'
                ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200'
                : 'border-rose-500/30 bg-rose-500/10 text-rose-200'
            }`}
          >
            {statusMsg.type === 'ok' ? (
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
            ) : (
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            )}
            <span>{statusMsg.text}</span>
          </div>
        )}
      </Card>

      {/* Cleaning Audit */}
      {cs && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <Card
            className="lg:col-span-7"
            title="Data Cleaning & Quality Audit"
            subtitle="Automated checks applied before modeling and metric aggregation"
            action={
              <Badge variant={dataStatus?.metadata?.is_demo ? 'amber' : 'emerald'}>
                {dataStatus?.metadata?.is_demo ? 'DEMO DATASET' : 'VALIDATED DATASET'}
              </Badge>
            }
          >
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
              {[
                { label: 'Raw Rows Ingested', value: cs.raw_rows.toLocaleString() },
                { label: 'Valid Cleaned Rows', value: cs.cleaned_rows.toLocaleString() },
                { label: 'Missing CustomerID Dropped', value: cs.missing_customer_id_removed.toLocaleString() },
                { label: 'Duplicates Removed', value: cs.duplicate_rows_removed.toLocaleString() },
                { label: 'Cancellations (C / Qty<=0)', value: cs.cancellation_rows_removed.toLocaleString() },
                { label: 'Zero/Neg Price Removed', value: cs.zero_or_negative_price_removed.toLocaleString() },
                { label: 'Missing Descriptions Filled', value: cs.missing_description_filled.toLocaleString() },
                { label: 'Invalid Dates Dropped', value: cs.invalid_dates_removed.toLocaleString() },
                { label: 'Unique Invoices', value: cs.unique_invoices.toLocaleString() },
              ].map((item) => (
                <div key={item.label} className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
                  <div className="text-[11px] text-zinc-500">{item.label}</div>
                  <div className="mt-1 font-mono text-base font-semibold text-zinc-100 tabular-nums">
                    {item.value}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card
            className="lg:col-span-5"
            title="Cancellation & Outlier Diagnostics"
            subtitle="Audit of excluded returns and 3×IQR extreme wholesale line items"
          >
            <div className="space-y-3 text-xs">
              <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3.5">
                <div className="text-zinc-400">Cancelled / Negative Quantity Gross Value</div>
                <div className="mt-1 font-mono text-xl font-semibold text-rose-400 tabular-nums">
                  ${cs.cancellation_gross_value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                </div>
                <div className="mt-1 text-[11px] text-zinc-500">
                  Excluded from completed revenue, RFM, and CLV to avoid credit-note distortion.
                </div>
              </div>

              <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3.5">
                <div className="text-zinc-400">Extreme Line-Item Outliers (&gt; 3×IQR)</div>
                <div className="mt-1 flex items-baseline justify-between">
                  <span className="font-mono text-xl font-semibold text-amber-400 tabular-nums">
                    {cs.extreme_outliers_detected.toLocaleString()} rows
                  </span>
                  <span className="font-mono text-[11px] text-zinc-400">
                    Upper fence: ${cs.outlier_upper_fence.toLocaleString()}
                  </span>
                </div>
                <div className="mt-1 text-[11px] text-zinc-500">
                  Retained in transaction ledger with log1p transformation applied prior to K-Means clustering.
                </div>
              </div>

              <div className="rounded-lg border border-[#232329] bg-[#0c0c0f] p-3">
                <div className="flex items-center justify-between text-zinc-400">
                  <span>Observed Date Span</span>
                  <Database className="h-3.5 w-3.5 text-zinc-500" />
                </div>
                <div className="mt-1 font-mono text-xs text-zinc-200">
                  {cs.date_range.start?.slice(0, 10)} → {cs.date_range.end?.slice(0, 10)}
                </div>
              </div>
            </div>
          </Card>
        </div>
      )}

      {/* Cleaned Dataset Preview */}
      <Card
        title="Cleaned Dataset Preview"
        subtitle={`Showing ${previewRows.length} of ${totalPreview.toLocaleString()} engineered transaction records (TotalPrice = Quantity × UnitPrice)`}
        action={
          <div className="flex items-center gap-2 text-xs">
            <button
              disabled={offset === 0}
              onClick={() => loadPreview(Math.max(0, offset - 25))}
              className="rounded-md border border-[#2e2e36] bg-[#18181c] px-2.5 py-1 text-zinc-300 disabled:opacity-40"
            >
              Prev
            </button>
            <button
              disabled={offset + 25 >= totalPreview}
              onClick={() => loadPreview(offset + 25)}
              className="rounded-md border border-[#2e2e36] bg-[#18181c] px-2.5 py-1 text-zinc-300 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        }
      >
        {loadingPreview ? (
          <LoadingState label="Loading cleaned transaction preview..." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-[#232329] text-[11px] uppercase tracking-wider text-zinc-500">
                  <th className="pb-2">Invoice</th>
                  <th className="pb-2">StockCode</th>
                  <th className="pb-2">Description</th>
                  <th className="pb-2">Date</th>
                  <th className="pb-2">Customer</th>
                  <th className="pb-2">Country</th>
                  <th className="pb-2 text-right">Qty</th>
                  <th className="pb-2 text-right">UnitPrice</th>
                  <th className="pb-2 text-right">TotalPrice</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1e1e24]">
                {previewRows.map((r, i) => (
                  <tr key={i} className="hover:bg-white/[0.02]">
                    <td className="py-2 font-mono text-zinc-300">{r.InvoiceNo}</td>
                    <td className="py-2 font-mono text-zinc-400">{r.StockCode}</td>
                    <td className="max-w-[220px] truncate py-2 pr-3 text-zinc-200">{r.Description}</td>
                    <td className="py-2 font-mono text-zinc-400">{r.InvoiceDate}</td>
                    <td className="py-2 font-mono text-indigo-300">{r.CustomerID}</td>
                    <td className="py-2 text-zinc-300">{r.Country}</td>
                    <td className="py-2 text-right font-mono text-zinc-300 tabular-nums">{r.Quantity}</td>
                    <td className="py-2 text-right font-mono text-zinc-300 tabular-nums">${r.UnitPrice.toFixed(2)}</td>
                    <td className="py-2 text-right font-mono font-medium text-emerald-300 tabular-nums">
                      ${r.TotalPrice.toFixed(2)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};
